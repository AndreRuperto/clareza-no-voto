import asyncio
import logging
from datetime import date

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)


def parse_gasto(raw: dict, politico_id: int) -> dict:
    return {
        "politico_id": politico_id,
        "data": date.fromisoformat(raw["dataDocumento"].split("T")[0]) if raw.get("dataDocumento") else None,
        "valor": float(raw.get("valorLiquido", 0)),
        "categoria": raw.get("tipoDespesa"),
        "fornecedor": raw.get("nomeFornecedor"),
        "cnpj_fornecedor": raw.get("cnpjCpfFornecedor"),
        "documento_url": raw.get("urlDocumento"),
    }


async def fetch_gastos_deputado(id_externo: str, ano: int) -> list[dict]:
    url = f"{settings.CAMARA_API_BASE_URL}/deputados/{id_externo}/despesas"
    params = {"ano": ano, "itens": 100, "pagina": 1, "ordem": "DESC", "ordenarPor": "dataDocumento"}
    all_gastos = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            all_gastos.extend(data["dados"])

            links = {link["rel"]: link["href"] for link in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1

    return all_gastos


async def _sync_gastos_batch(offset: int = 0, limit: int = 50) -> int:
    """Sync gastos for a batch of deputados. Returns count of deputados processed."""
    from app.core.database import async_session
    from app.models.gasto import Gasto
    from app.models.politico import Politico

    current_year = date.today().year

    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.id_externo_camara).where(
                Politico.cargo_atual == "deputado",
                Politico.id_externo_camara.isnot(None),
            ).order_by(Politico.id).offset(offset).limit(limit)
        )
        deputados = result.all()

    logger.info("Syncing gastos for %d deputados (offset=%d)", len(deputados), offset)

    # Load existing keys to avoid duplicates
    async with async_session() as db:
        from sqlalchemy import text
        rows = (await db.execute(
            text("SELECT politico_id, data, valor, cnpj_fornecedor FROM gastos WHERE EXTRACT(YEAR FROM data) = :yr"),
            {"yr": current_year},
        )).all()
        existing_keys = {(r[0], r[1], float(r[2]), r[3]) for r in rows}

    async with async_session() as db:
        for politico_id, id_externo in deputados:
            try:
                raw_gastos = await fetch_gastos_deputado(id_externo, current_year)
                for raw in raw_gastos:
                    parsed = parse_gasto(raw, politico_id)
                    if parsed["data"] and parsed["valor"]:
                        key = (politico_id, parsed["data"], parsed["valor"], parsed["cnpj_fornecedor"])
                        if key in existing_keys:
                            continue
                        db.add(Gasto(**parsed))
                        existing_keys.add(key)
            except httpx.HTTPError as e:
                logger.warning("Failed to fetch gastos for %s: %s", id_externo, e)
                continue
        await db.commit()

    return len(deputados)


async def _sync_gastos_camara():
    from app.core.database import async_session
    from app.models.gasto import Gasto
    from app.models.politico import Politico

    current_year = date.today().year

    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.id_externo_camara).where(
                Politico.cargo_atual == "deputado",
                Politico.id_externo_camara.isnot(None),
            )
        )
        deputados = result.all()

    logger.info("Syncing gastos for %d deputados", len(deputados))

    # Load existing keys to avoid duplicates
    async with async_session() as db:
        from sqlalchemy import text
        rows = (await db.execute(
            text("SELECT politico_id, data, valor, cnpj_fornecedor FROM gastos WHERE EXTRACT(YEAR FROM data) = :yr"),
            {"yr": current_year},
        )).all()
        existing_keys = {(r[0], r[1], float(r[2]), r[3]) for r in rows}

    async with async_session() as db:
        count = 0
        for politico_id, id_externo in deputados:
            try:
                raw_gastos = await fetch_gastos_deputado(id_externo, current_year)
                for raw in raw_gastos:
                    parsed = parse_gasto(raw, politico_id)
                    if parsed["data"] and parsed["valor"]:
                        key = (politico_id, parsed["data"], parsed["valor"], parsed["cnpj_fornecedor"])
                        if key in existing_keys:
                            continue
                        db.add(Gasto(**parsed))
                        existing_keys.add(key)
                        count += 1
            except httpx.HTTPError as e:
                logger.warning("Failed to fetch gastos for %s: %s", id_externo, e)
                continue

        await db.commit()

    logger.info("Gastos sync complete: %d new records", count)


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_gastos_camara(self):
            """Sync CEAP expenses for all deputados."""
            try:
                asyncio.run(_sync_gastos_camara())
            except Exception as exc:
                logger.error("Failed to sync gastos: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
