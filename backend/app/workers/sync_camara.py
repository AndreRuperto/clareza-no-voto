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


async def fetch_deputados() -> list[dict]:
    all_deputados = []
    params = {"itens": 100, "pagina": 1, "ordem": "ASC", "ordenarPor": "nome"}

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
    from sqlalchemy import select

    from app.core.database import async_session
    from app.models.politico import Politico

    deputados = await fetch_deputados()
    logger.info("Fetched %d deputados from Camara API", len(deputados))

    async with async_session() as db:
        for dep in deputados:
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

    logger.info("Synced %d deputados to database", len(deputados))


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
