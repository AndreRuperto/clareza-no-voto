import asyncio
import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


def parse_deputado(raw: dict) -> dict:
    return {
        "nome": raw["nome"],
        "partido": raw.get("siglaPartido"),
        "estado": raw.get("siglaUf"),
        "foto_url": raw.get("urlFoto"),
        "cargo_atual": "deputado",
        "id_externo_camara": str(raw["id"]),
        "legislatura": raw.get("idLegislatura"),
    }


async def fetch_deputados(legislatura: int | None = None) -> list[dict]:
    all_deputados = []
    params: dict = {"itens": 100, "pagina": 1, "ordem": "ASC", "ordenarPor": "nome"}
    if legislatura:
        params["idLegislatura"] = legislatura

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            response = await client.get(
                f"{settings.CAMARA_API_BASE_URL}/deputados", params=params
            )
            response.raise_for_status()
            data = response.json()
            all_deputados.extend(parse_deputado(d) for d in data["dados"])

            links = {link["rel"]: link["href"] for link in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1

    return all_deputados


async def _sync_deputados():
    """Sync deputies from current and recent legislatures (57, 56, 55).

    Current legislature (57) deputies get cargo_atual='deputado'.
    Older legislature deputies are only inserted if they don't already exist
    (to add historical deputies without overwriting current ones).
    """
    from sqlalchemy import select

    from app.core.database import async_session
    from app.models.politico import Politico

    CURRENT_LEG = 57
    HISTORICAL_LEGS = [56, 55]

    # Sync current legislature first (these are the active deputies)
    current_deps = await fetch_deputados(CURRENT_LEG)
    logger.info("Fetched %d deputados from legislature %d", len(current_deps), CURRENT_LEG)

    async with async_session() as db:
        # Upsert current deputies
        current_ids = set()
        for dep in current_deps:
            current_ids.add(dep["id_externo_camara"])
            result = await db.execute(
                select(Politico).where(
                    Politico.id_externo_camara == dep["id_externo_camara"]
                )
            )
            existing = result.scalar_one_or_none()
            if existing:
                for key, value in dep.items():
                    setattr(existing, key, value)
            else:
                db.add(Politico(**dep))
        await db.commit()

    logger.info("Synced %d current deputados", len(current_deps))

    # Sync historical legislatures (insert-only, don't overwrite current deputies)
    for leg in HISTORICAL_LEGS:
        try:
            hist_deps = await fetch_deputados(leg)
        except httpx.HTTPError as e:
            logger.warning("Failed to fetch legislature %d: %s", leg, e)
            continue

        # Deduplicate: API returns multiple entries per deputy (party changes)
        seen: dict[str, dict] = {}
        for dep in hist_deps:
            ext_id = dep["id_externo_camara"]
            if ext_id not in seen:
                seen[ext_id] = dep

        new_count = 0
        async with async_session() as db:
            for ext_id, dep in seen.items():
                if ext_id in current_ids:
                    continue  # Already synced as current deputy
                result = await db.execute(
                    select(Politico).where(
                        Politico.id_externo_camara == ext_id
                    )
                )
                if result.scalar_one_or_none():
                    continue  # Already in DB from a previous sync
                dep["cargo_atual"] = "ex-deputado"
                db.add(Politico(**dep))
                new_count += 1
            await db.commit()

        logger.info("Legislature %d: added %d historical deputados", leg, new_count)


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_deputados(self):
            """Sync all deputados from Camara API into database."""
            try:
                asyncio.run(_sync_deputados())
            except Exception as exc:
                logger.error("Failed to sync deputados: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
