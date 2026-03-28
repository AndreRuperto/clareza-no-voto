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

            totalizacao = (row.get("DS_SIT_TOT_TURNO", "") or "").upper().strip()
            # Only accept "ELEITO POR QP", "ELEITO POR MÉDIA", "ELEITO" — reject "NÃO ELEITO", "SUPLENTE", etc.
            if not totalizacao.startswith("ELEITO"):
                continue

            sq_candidato = row.get("SQ_CANDIDATO", "").strip()
            if not sq_candidato or sq_candidato in existing_tse_ids:
                continue

            cpf = _clean_cpf(row.get("NR_CPF_CANDIDATO", ""))
            sg_ue = row.get("SG_UE", "").strip()
            foto_url = f"https://divulgacandcontas.tse.jus.br/divulga/rest/arquivo/img/2045202024/{sq_candidato}/{sg_ue}" if sg_ue else None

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
                foto_url=foto_url,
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
