"""Sync campaign finance data for vereadores from TSE bulk CSV files.

Data sources:
- bem_candidato_2024.zip  -> declared assets (bens declarados)
- prestacao_contas_eleitorais_candidatos_2024.zip -> receipts & expenses

Matches candidates via SQ_CANDIDATO <-> politicos.id_externo_tse and inserts
into the financiamentos_campanha table.
"""

import csv
import io
import logging
import zipfile

import httpx
from sqlalchemy import select

logger = logging.getLogger(__name__)

BEM_CANDIDATO_URL = (
    "https://cdn.tse.jus.br/estatistica/sead/odsele/bem_candidato/bem_candidato_2024.zip"
)
PRESTACAO_CONTAS_URL = (
    "https://cdn.tse.jus.br/estatistica/sead/odsele/prestacao_contas/"
    "prestacao_de_contas_eleitorais_candidatos_2024.zip"
)


def _parse_float(value: str) -> float:
    """Parse Brazilian-format float: '1.234,56' -> 1234.56."""
    if not value or value.strip() in ("#NULO", "#NE", "-1", ""):
        return 0.0
    cleaned = value.strip().replace(".", "").replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def _parse_bens_csv(z: zipfile.ZipFile) -> dict[str, float]:
    """Parse bem_candidato CSVs and return {SQ_CANDIDATO: total_bens}."""
    csv_files = [n for n in z.namelist() if n.endswith(".csv")]
    bens: dict[str, float] = {}

    for csv_name in csv_files:
        logger.info("Parsing bens from %s...", csv_name)
        with z.open(csv_name) as f:
            content = f.read().decode("latin-1")

        reader = csv.DictReader(io.StringIO(content), delimiter=";", quotechar='"')
        for row in reader:
            sq = row.get("SQ_CANDIDATO", "").strip()
            if not sq:
                continue
            valor = _parse_float(row.get("VR_BEM_CANDIDATO", "0"))
            bens[sq] = bens.get(sq, 0.0) + valor

    logger.info("Parsed bens for %d candidates", len(bens))
    return bens


def _parse_prestacao_contas_csv(
    z: zipfile.ZipFile,
) -> dict[str, dict[str, float]]:
    """Parse prestacao de contas CSVs.

    Returns {SQ_CANDIDATO: {total_receitas, total_despesas}}.
    The CSV may have columns like:
      VR_TOTAL_RECEITAS, VR_TOTAL_DESPESAS (or similar naming).
    We handle multiple known column-name variants.
    """
    csv_files = [n for n in z.namelist() if n.endswith(".csv")]
    data: dict[str, dict[str, float]] = {}

    # Possible column names for receipts
    receita_cols = [
        "VR_TOTAL_RECEITAS",
        "VR_RECEITA_TOTAL",
        "VR_TOTAL_RECEITA",
        "totalReceitaCandidato",
    ]
    despesa_cols = [
        "VR_TOTAL_DESPESAS",
        "VR_DESPESA_TOTAL",
        "VR_TOTAL_DESPESA",
        "totalDespesaCandidato",
    ]

    for csv_name in csv_files:
        logger.info("Parsing prestacao de contas from %s...", csv_name)
        with z.open(csv_name) as f:
            content = f.read().decode("latin-1")

        reader = csv.DictReader(io.StringIO(content), delimiter=";", quotechar='"')
        if not reader.fieldnames:
            continue

        # Find actual column names
        rcol = next((c for c in receita_cols if c in reader.fieldnames), None)
        dcol = next((c for c in despesa_cols if c in reader.fieldnames), None)
        logger.info(
            "  receita col=%s, despesa col=%s (fields sample: %s)",
            rcol, dcol, reader.fieldnames[:10],
        )

        for row in reader:
            sq = row.get("SQ_CANDIDATO", "").strip()
            if not sq:
                continue
            receitas = _parse_float(row.get(rcol, "0")) if rcol else 0.0
            despesas = _parse_float(row.get(dcol, "0")) if dcol else 0.0

            if sq in data:
                # Sum if multiple rows per candidate
                data[sq]["total_receitas"] += receitas
                data[sq]["total_despesas"] += despesas
            else:
                data[sq] = {
                    "total_receitas": receitas,
                    "total_despesas": despesas,
                }

    logger.info("Parsed prestacao de contas for %d candidates", len(data))
    return data


async def _download_zip(url: str, client: httpx.AsyncClient) -> zipfile.ZipFile | None:
    """Download a ZIP file, return ZipFile or None on failure."""
    try:
        logger.info("Downloading %s ...", url)
        response = await client.get(url)
        response.raise_for_status()
        logger.info("Downloaded %d bytes", len(response.content))
        return zipfile.ZipFile(io.BytesIO(response.content))
    except (httpx.HTTPStatusError, httpx.RequestError) as e:
        logger.warning("Failed to download %s: %s", url, e)
        return None


async def _sync_financiamento_vereadores_tse(limit: int | None = None) -> int:
    """Import campaign finance for vereadores from TSE bulk CSV data.

    Args:
        limit: If set, only process this many candidates (for testing).

    Returns:
        Number of new financiamento records inserted.
    """
    from app.core.database import async_session
    from app.models.financiamento import FinanciamentoCampanha
    from app.models.politico import Politico

    # 1) Load vereadores with TSE IDs
    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.id_externo_tse).where(
                Politico.cargo_atual == "vereador",
                Politico.id_externo_tse.isnot(None),
            )
        )
        tse_to_politico = {row[1]: row[0] for row in result.all()}

    if not tse_to_politico:
        logger.warning("No vereadores with id_externo_tse found in DB")
        return 0

    logger.info("Vereadores with TSE ID in DB: %d", len(tse_to_politico))

    # 2) Load existing financiamento records to skip duplicates
    async with async_session() as db:
        result = await db.execute(
            select(
                FinanciamentoCampanha.politico_id,
                FinanciamentoCampanha.ano_eleicao,
            )
        )
        existing = {(r[0], r[1]) for r in result.all()}

    logger.info("Existing financiamento records: %d", len(existing))

    # 3) Download data sources
    async with httpx.AsyncClient(follow_redirects=True, timeout=300) as client:
        bens_zip = await _download_zip(BEM_CANDIDATO_URL, client)
        contas_zip = await _download_zip(PRESTACAO_CONTAS_URL, client)

    if bens_zip is None and contas_zip is None:
        logger.error("Could not download any TSE finance data")
        return 0

    # 4) Parse CSVs
    bens_data: dict[str, float] = {}
    contas_data: dict[str, dict[str, float]] = {}

    if bens_zip is not None:
        bens_data = _parse_bens_csv(bens_zip)

    if contas_zip is not None:
        contas_data = _parse_prestacao_contas_csv(contas_zip)

    # 5) Merge and insert
    # Collect all SQ_CANDIDATO that we have data for AND exist in our DB
    all_sq = set()
    if bens_data:
        all_sq.update(bens_data.keys())
    if contas_data:
        all_sq.update(contas_data.keys())

    # Intersect with known vereadores
    matched_sq = all_sq & set(tse_to_politico.keys())
    logger.info(
        "Candidates with finance data: %d total, %d matched to vereadores in DB",
        len(all_sq),
        len(matched_sq),
    )

    count = 0
    batch: list[FinanciamentoCampanha] = []
    processed = 0

    for sq in matched_sq:
        politico_id = tse_to_politico[sq]

        if (politico_id, 2024) in existing:
            continue

        bens = bens_data.get(sq, 0.0) or None
        contas = contas_data.get(sq, {})
        total_receitas = contas.get("total_receitas", 0.0)
        total_despesas = contas.get("total_despesas", 0.0)

        # Skip if we have no meaningful data
        if not bens and total_receitas == 0.0 and total_despesas == 0.0:
            continue

        batch.append(
            FinanciamentoCampanha(
                politico_id=politico_id,
                ano_eleicao=2024,
                cargo_disputado="vereador",
                numero_candidato=None,
                total_receitas=total_receitas,
                total_despesas=total_despesas,
                doacoes_pf=0,
                doacoes_pj=0,
                fundo_partidario=0,
                fundo_eleitoral=0,
                limite_gastos=None,
                divida_campanha=0,
                bens_declarados=bens if bens else None,
                situacao_candidatura=None,
                fonte_url=f"https://divulgacandcontas.tse.jus.br/divulga/#/candidato/2024/{sq}",
            )
        )
        existing.add((politico_id, 2024))
        count += 1
        processed += 1

        if limit and processed >= limit:
            break

        if len(batch) >= 500:
            async with async_session() as db:
                db.add_all(batch)
                await db.commit()
            batch = []
            logger.info("Inserted %d financiamento records so far...", count)

    if batch:
        async with async_session() as db:
            db.add_all(batch)
            await db.commit()

    logger.info(
        "Financiamento vereadores sync complete: %d new records "
        "(bens: %d candidates, contas: %d candidates)",
        count,
        len(bens_data),
        len(contas_data),
    )
    return count
