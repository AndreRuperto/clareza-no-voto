# Importação de Vereadores via TSE Bulk Data

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Import all ~58,000 elected vereadores from the 2024 municipal elections into the platform using TSE bulk CSV data.

**Architecture:** Download TSE ZIP files containing per-state CSVs, filter for elected vereadores (cargo=13), parse and upsert into the `politicos` table with `cargo_atual='vereador'`. Add `municipio` column to Politico model. Also import social media links and campaign finance from companion datasets.

**Tech Stack:** Python, httpx, zipfile, csv, SQLAlchemy async, Alembic migrations

**Data Sources:**
- `https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/consulta_cand_2024.zip` — candidate data (27 per-state CSVs, ~60MB)
- `https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/rede_social_candidato_2024.zip` — social media
- `https://cdn.tse.jus.br/estatistica/sead/odsele/bem_candidato/bem_candidato_2024.zip` — declared assets

**CSV Structure (`;`-delimited, latin-1 encoding):**
Key columns: `SQ_CANDIDATO` (unique TSE ID), `NM_URNA_CANDIDATO`, `NM_CANDIDATO`, `SG_PARTIDO`, `SG_UF`, `NM_UE` (municipality name), `CD_CARGO` (13=vereador), `DS_SIT_TOT_TURNO` or `descricaoTotalizacao` (contains "ELEITO"), `NR_CPF_CANDIDATO`, `DT_NASCIMENTO`, `DS_GENERO`, `DS_GRAU_INSTRUCAO`, `DS_COR_RACA`, `DS_OCUPACAO`

**Filtering:** Only import candidates where `CD_CARGO == 13` AND totalization status contains "ELEITO" (covers "ELEITO POR QP" and "ELEITO POR MÉDIA").

---

### Task 1: Add `municipio` Column to Politico Model

**Files:**
- Modify: `backend/app/models/politico.py`
- Create: new Alembic migration

**Step 1: Add column to model**

In `backend/app/models/politico.py`, add after the `estado` column:

```python
municipio = Column(String(255), nullable=True)
```

**Step 2: Generate migration**

Run: `cd backend && python -m alembic revision --autogenerate -m "add municipio to politicos"`

**Step 3: Apply migration**

Run: `cd backend && python -m alembic upgrade head`

**Step 4: Commit**

```bash
git add backend/app/models/politico.py backend/alembic/versions/
git commit -m "feat: add municipio column to politicos model"
```

---

### Task 2: Create TSE Vereadores Sync Worker

**Files:**
- Create: `backend/app/workers/sync_vereadores_tse.py`

**Step 1: Create the worker**

The worker should:
1. Download `consulta_cand_2024.zip` (60MB)
2. Extract and parse the `_BRASIL.csv` file (contains all states)
3. Filter for `CD_CARGO == "13"` (vereador) and totalization containing "ELEITO"
4. For each elected vereador, upsert into `politicos` table using `SQ_CANDIDATO` as `id_externo_tse`
5. Map fields:
   - `NM_URNA_CANDIDATO` → `nome`
   - `NM_CANDIDATO` → `nome_social` (full legal name)
   - `SG_PARTIDO` → `partido`
   - `SG_UF` → `estado`
   - `NM_UE` → `municipio`
   - `cargo_atual` = `"vereador"`
   - `SQ_CANDIDATO` → `id_externo_tse`
   - `DT_NASCIMENTO` → `data_nascimento` (parse DD/MM/YYYY)
   - `NR_CPF_CANDIDATO` → `cpf` (skip if "-4" or "#NULO")
6. Batch insert/update in groups of 500
7. Log progress per state

```python
import asyncio
import csv
import io
import logging
import zipfile
from datetime import datetime

import httpx
from sqlalchemy import select

logger = logging.getLogger(__name__)

CANDIDATOS_URL = "https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/consulta_cand_2024.zip"


def _parse_date_tse(date_str: str) -> "date | None":
    from datetime import date
    if not date_str or date_str in ("#NULO", "#NE", "-1"):
        return None
    try:
        return datetime.strptime(date_str.strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def _clean_cpf(cpf: str) -> str | None:
    if not cpf or cpf.startswith("-") or cpf.startswith("#"):
        return None
    cleaned = cpf.strip().replace(".", "").replace("-", "")
    if len(cleaned) < 11:
        return None
    return cleaned


async def _sync_vereadores_tse() -> int:
    from app.core.database import async_session
    from app.models.politico import Politico

    logger.info("Downloading TSE candidatos 2024 ZIP...")
    async with httpx.AsyncClient(follow_redirects=True, timeout=120) as client:
        response = await client.get(CANDIDATOS_URL)
        response.raise_for_status()

    logger.info("Downloaded %d bytes, extracting...", len(response.content))
    z = zipfile.ZipFile(io.BytesIO(response.content))

    # Use BRASIL file (all states combined)
    brasil_file = [n for n in z.namelist() if "BRASIL" in n]
    if not brasil_file:
        # Fall back to processing all state files
        csv_files = [n for n in z.namelist() if n.endswith(".csv")]
    else:
        csv_files = brasil_file

    # Load existing id_externo_tse for dedup
    async with async_session() as db:
        existing_result = await db.execute(
            select(Politico.id_externo_tse).where(
                Politico.id_externo_tse.isnot(None)
            )
        )
        existing_tse_ids = {r[0] for r in existing_result.all()}

    logger.info("Existing TSE IDs in DB: %d", len(existing_tse_ids))
    count = 0

    for csv_name in csv_files:
        logger.info("Processing %s...", csv_name)
        with z.open(csv_name) as f:
            content = f.read().decode("latin-1")

        reader = csv.DictReader(io.StringIO(content), delimiter=";", quotechar='"')

        batch = []
        for row in reader:
            # Filter: vereador + eleito
            cd_cargo = row.get("CD_CARGO", "").strip()
            if cd_cargo != "13":
                continue

            totalizacao = (row.get("DS_SIT_TOT_TURNO", "") or "").upper()
            if "ELEITO" not in totalizacao:
                continue

            sq_candidato = row.get("SQ_CANDIDATO", "").strip()
            if not sq_candidato or sq_candidato in existing_tse_ids:
                continue

            cpf = _clean_cpf(row.get("NR_CPF_CANDIDATO", ""))

            batch.append(Politico(
                nome=row.get("NM_URNA_CANDIDATO", "").strip().title(),
                nome_social=row.get("NM_CANDIDATO", "").strip().title(),
                partido=row.get("SG_PARTIDO", "").strip(),
                estado=row.get("SG_UF", "").strip(),
                municipio=row.get("NM_UE", "").strip().title(),
                cargo_atual="vereador",
                id_externo_tse=sq_candidato,
                cpf=cpf,
                data_nascimento=_parse_date_tse(row.get("DT_NASCIMENTO", "")),
            ))
            existing_tse_ids.add(sq_candidato)
            count += 1

            if len(batch) >= 500:
                async with async_session() as db:
                    db.add_all(batch)
                    await db.commit()
                batch = []
                logger.info("Inserted %d vereadores so far...", count)

        if batch:
            async with async_session() as db:
                db.add_all(batch)
                await db.commit()

    logger.info("TSE vereadores sync complete: %d new records", count)
    return count
```

**Step 2: Run manually to test**

```bash
cd backend && python -c "
import asyncio, logging
logging.basicConfig(level=logging.INFO)
from app.workers.sync_vereadores_tse import _sync_vereadores_tse
count = asyncio.run(_sync_vereadores_tse())
print(f'Done: {count} vereadores')
"
```

Expected: ~58,000 vereadores inserted.

**Step 3: Commit**

```bash
git add backend/app/workers/sync_vereadores_tse.py
git commit -m "feat: add TSE bulk import worker for elected vereadores 2024"
```

---

### Task 3: Add Sync Endpoint for Vereadores

**Files:**
- Modify: `backend/app/api/routes/sync.py`

**Step 1: Add admin endpoint**

Add to `sync.py`:

```python
@router.post("/vereadores-tse")
async def sync_vereadores_tse_now(admin: Usuario = Depends(get_admin_user)):
    from app.workers.sync_vereadores_tse import _sync_vereadores_tse
    try:
        count = await _sync_vereadores_tse()
        return {"message": f"Vereadores TSE sincronizados: {count} novos registros"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

**Step 2: Commit**

```bash
git add backend/app/api/routes/sync.py
git commit -m "feat: add admin endpoint for TSE vereadores sync"
```

---

### Task 4: Import Social Media Links for Vereadores

**Files:**
- Create: `backend/app/workers/sync_redes_vereadores_tse.py`

**Step 1: Create worker**

Download `rede_social_candidato_2024.zip`, parse CSV, match `SQ_CANDIDATO` to existing vereadores, insert into `redes_sociais` table.

CSV columns: `SQ_CANDIDATO`, `DS_URL` (the social media URL)

Parse URL to detect platform: instagram.com → instagram, twitter.com/x.com → twitter, youtube.com → youtube, tiktok.com → tiktok, facebook.com → facebook.

**Step 2: Run and commit**

---

### Task 5: Import Campaign Finance for Vereadores

**Files:**
- Modify: `backend/app/workers/sync_financiamento.py`

**Step 1: Extend financiamento sync**

Add `2024` election codes and `vereador` cargo mapping to the existing `sync_financiamento.py`. Use the DivulgaCandContas API to fetch per-candidate finance data, matched by `SQ_CANDIDATO` (which maps to `id_externo_tse`).

Note: This will be slow (~58k candidates × 2s rate limit). Consider batching by municipality or running only for priority cities.

Alternative: Download the TSE bulk prestação de contas CSV for faster import.

**Step 2: Commit**

---

### Task 6: Update Frontend to Show Vereadores

**Files:**
- Modify: `frontend/src/app/busca/page.tsx` — show municipio in search results
- Modify: `frontend/src/components/perfil-header.tsx` — show municipio badge
- Modify: `frontend/src/components/filters.tsx` — add municipio filter (optional)

**Step 1: Add municipio to search card**

In the result card, after the estado badge, add:
```tsx
{p.municipio && (
  <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-civic-warm-100 text-foreground/70">
    {p.municipio}
  </span>
)}
```

**Step 2: Add municipio to perfil header badges**

Same pattern — show municipio badge after estado for vereadores.

**Step 3: Commit**

---

### Task 7: Update Schemas and API

**Files:**
- Modify: `backend/app/schemas/politico.py` — add `municipio` field
- Verify: `backend/app/api/routes/politicos.py` — ensure municipio is returned

**Step 1: Add to schema**

```python
municipio: str | None = None
```

**Step 2: Test endpoint**

```bash
curl http://localhost:8000/politicos?limit=3&cargo=vereador
```

**Step 3: Commit**

---

## Priority Order

Tasks 1-3 are critical (migration + import + endpoint). Run these first.
Tasks 4-5 are enrichment (social media + finance). Run after initial import.
Tasks 6-7 are frontend (show vereadores in UI). Can run in parallel with 4-5.

## Estimated Data

- ~58,000 vereadores elected in 2024
- ~5,570 municipalities
- ZIP download: ~60MB
- Import time: ~2-3 minutes (CSV parsing + batch insert)
