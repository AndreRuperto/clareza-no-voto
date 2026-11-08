import asyncio
import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


def parse_senador(raw: dict) -> dict:
    identificacao = raw.get("IdentificacaoParlamentar", {})
    mandato = raw.get("Mandatos", {}).get("Mandato", {})
    # Handle case where Mandato might be a list
    if isinstance(mandato, list):
        mandato = mandato[0] if mandato else {}

    return {
        "nome": identificacao.get("NomeParlamentar", identificacao.get("NomeCompletoParlamentar", "")),
        "partido": identificacao.get("SiglaPartidoParlamentar"),
        "estado": identificacao.get("UfParlamentar"),
        "foto_url": identificacao.get("UrlFotoParlamentar"),
        "cargo_atual": "senador",
        "id_externo_senado": str(identificacao.get("CodigoParlamentar") or ""),
    }


async def fetch_senadores() -> list[dict]:
    url = f"{settings.SENADO_API_BASE_URL}/senador/lista/atual.json"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()

    parlamentares = (
        data.get("ListaParlamentarEmExercicio", {})
        .get("Parlamentares", {})
        .get("Parlamentar", [])
    )

    return [parse_senador(p) for p in parlamentares]


async def _sync_senadores():
    from sqlalchemy import select, update

    from app.core.database import async_session
    from app.models.politico import Politico

    senadores = await fetch_senadores()
    logger.info("Fetched %d senadores from Senado API", len(senadores))

    async with async_session() as db:
        atuais = {sen["id_externo_senado"] for sen in senadores if sen["id_externo_senado"]}
        for sen in senadores:
            if not sen["id_externo_senado"]:
                continue
            result = await db.execute(
                select(Politico).where(
                    Politico.id_externo_senado == sen["id_externo_senado"]
                )
            )
            existing = result.scalar_one_or_none()
            if existing:
                for key, value in sen.items():
                    setattr(existing, key, value)
            else:
                db.add(Politico(**sen))
        if atuais:
            await db.execute(
                update(Politico)
                .where(Politico.cargo_atual == "senador")
                .where(Politico.id_externo_senado.is_not(None))
                .where(Politico.id_externo_senado.not_in(atuais))
                .values(cargo_atual="ex-senador")
            )
        await db.commit()

    logger.info("Synced %d senadores to database", len(senadores))


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_senadores(self):
            """Sync all senadores from Senado API into database."""
            try:
                asyncio.run(_sync_senadores())
            except Exception as exc:
                logger.error("Failed to sync senadores: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
