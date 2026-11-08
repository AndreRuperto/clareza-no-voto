"""Importa bens e receitas/despesas de vereadores no TSE 2024.

Não soma arquivos de UF e BRASIL ao mesmo tempo, nem despesas pagas com
contratadas. Dados indisponíveis permanecem nulos, não são convertidos em zero.
"""
import csv
import io
import logging
import tempfile
import zipfile

import httpx
from sqlalchemy import select

logger = logging.getLogger(__name__)
BASE = "https://cdn.tse.jus.br/estatistica/sead/odsele"
BENS_URL = f"{BASE}/bem_candidato/bem_candidato_2024.zip"
CONTAS_URL = f"{BASE}/prestacao_contas/prestacao_de_contas_eleitorais_candidatos_2024.zip"


def _valor(v: str | None) -> float | None:
    if v is None or v.strip() in ("", "#NULO", "#NE", "-1"):
        return None
    try:
        return float(v.replace(".", "").replace(",", "."))
    except ValueError:
        return None


def _csvs(z: zipfile.ZipFile, prefix: str) -> list[str]:
    matches = [f for f in z.namelist()
               if f.rsplit("/", 1)[-1].lower().startswith(prefix.lower()) and f.lower().endswith(".csv")]
    brasil = [f for f in matches if "BRASIL" in f.upper()]
    return brasil or matches


def _aggregate(z: zipfile.ZipFile, prefix: str, amount_cols: tuple[str, ...],
               targets: set[str]) -> dict[str, float] | None:
    files = _csvs(z, prefix)
    if not files:
        logger.warning("CSV %s não encontrado", prefix)
        return None
    totals: dict[str, float] = {}
    for filename in files:
        with z.open(filename) as f, io.TextIOWrapper(f, encoding="latin-1", newline="") as stream:
            reader = csv.DictReader(stream, delimiter=";")
            cols = reader.fieldnames or []
            amount = next((col for col in amount_cols if col in cols), None)
            if amount is None or "SQ_CANDIDATO" not in cols:
                logger.warning("Colunas inesperadas em %s: %s", filename, cols[:12])
                return None
            for row in reader:
                sq = (row.get("SQ_CANDIDATO") or "").strip()
                if sq not in targets:
                    continue
                value = _valor(row.get(amount))
                if value is not None:
                    totals[sq] = totals.get(sq, 0) + value
    return totals


async def _fetch_zip(client: httpx.AsyncClient, url: str):
    temp = tempfile.TemporaryFile()
    try:
        async with client.stream("GET", url) as response:
            response.raise_for_status()
            async for chunk in response.aiter_bytes(chunk_size=1024 * 1024):
                temp.write(chunk)
        temp.seek(0)
        return temp, zipfile.ZipFile(temp)
    except Exception:
        temp.close()
        raise


async def _sync_financiamento_vereadores_tse(limit: int | None = None) -> int:
    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.financiamento import FinanciamentoCampanha

    async with async_session() as db:
        data = (await db.execute(select(Politico.id, Politico.id_externo_tse).where(
            Politico.cargo_atual == "vereador", Politico.id_externo_tse.is_not(None)
        ))).all()
        id_map = {sq: pid for pid, sq in data}
        existentes = (await db.execute(select(FinanciamentoCampanha).where(
            FinanciamentoCampanha.ano_eleicao == 2024
        ))).scalars().all()
        existing = {row.politico_id: row for row in existentes}

    if not id_map:
        return 0
    targets = set(id_map)
    bens: dict[str, float] | None = None
    receitas: dict[str, float] | None = None
    despesas: dict[str, float] | None = None
    async with httpx.AsyncClient(follow_redirects=True, timeout=300) as client:
        for url, prefix, cols, name in (
            (BENS_URL, "bem_candidato_", ("VR_BEM_CANDIDATO",), "bens"),
            (CONTAS_URL, "receitas_candidatos_", ("VR_RECEITA",), "receitas"),
            (CONTAS_URL, "despesas_contratadas_candidatos_", ("VR_DESPESA_CONTRATADA",), "despesas"),
        ):
            # O ZIP de contas é grande, mas não carregamos todo na memória.
            # Fazer o download uma vez para receitas e despesas é essencial.
            if name == "despesas":
                continue
            try:
                temp, z = await _fetch_zip(client, url)
                try:
                    if name == "bens":
                        bens = _aggregate(z, prefix, cols, targets)
                    else:
                        receitas = _aggregate(z, prefix, cols, targets)
                        despesas = _aggregate(z, "despesas_contratadas_candidatos_",
                                               ("VR_DESPESA_CONTRATADA",), targets)
                finally:
                    z.close()
                    temp.close()
            except (httpx.HTTPError, zipfile.BadZipFile) as exc:
                logger.warning("%s indisponível: %s", name, type(exc).__name__)

    if bens is None and receitas is None and despesas is None:
        raise RuntimeError("Falha na leitura dos três conjuntos do TSE")

    changed = 0
    async with async_session() as db:
        for sq, pid in id_map.items():
            valores = {
                "total_receitas": receitas.get(sq) if receitas is not None else None,
                "total_despesas": despesas.get(sq) if despesas is not None else None,
                "bens_declarados": bens.get(sq) if bens is not None else None,
            }
            if not any(value is not None for value in valores.values()):
                continue
            record = existing.get(pid)
            if record is None:
                record = FinanciamentoCampanha(
                    politico_id=pid, ano_eleicao=2024, cargo_disputado="vereador",
                    fonte_url=f"https://divulgacandcontas.tse.jus.br/divulga/#/candidato/2024/{sq}",
                )
                db.add(record)
                changed += 1
            else:
                touched = False
                for key, value in valores.items():
                    if value is not None and getattr(record, key) != value:
                        setattr(record, key, value)
                        touched = True
                if touched:
                    db.add(record)
                    changed += 1
            if record.id is None:
                for key, value in valores.items():
                    setattr(record, key, value)
            if limit is not None and changed >= limit:
                break
            if changed and changed % 500 == 0:
                await db.commit()
        await db.commit()

    logger.info("Financiamento vereadores: %d registros inseridos/atualizados", changed)
    return changed
