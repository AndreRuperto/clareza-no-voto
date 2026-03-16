import asyncio
import logging
from datetime import date, timedelta

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)

# Câmara event type codes for plenary sessions
# 500 = Sessão Deliberativa, 501 = Sessão Não Deliberativa
PLENARY_EVENT_TYPES = [500, 501]


async def fetch_eventos_plenario(data_inicio: str, data_fim: str) -> list[dict]:
    """Fetch plenary session events from Câmara API."""
    url = f"{settings.CAMARA_API_BASE_URL}/eventos"
    all_eventos = []

    for tipo in PLENARY_EVENT_TYPES:
        params = {
            "codTipoEvento": tipo,
            "dataInicio": data_inicio,
            "dataFim": data_fim,
            "itens": 100,
            "pagina": 1,
            "ordem": "DESC",
            "ordenarPor": "dataHoraInicio",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            while True:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                all_eventos.extend(data.get("dados", []))

                links = {link["rel"]: link["href"] for link in data.get("links", [])}
                if "next" not in links:
                    break
                params["pagina"] += 1

    return all_eventos


async def fetch_evento_deputados(evento_id: int) -> list[dict]:
    """Fetch deputies who attended a specific event."""
    url = f"{settings.CAMARA_API_BASE_URL}/eventos/{evento_id}/deputados"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get("dados", [])


async def _sync_presenca_camara(
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> int:
    """Sync plenary attendance for all deputados."""
    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.presenca import Presenca

    end = date.fromisoformat(data_fim) if data_fim else date.today()
    start = date.fromisoformat(data_inicio) if data_inicio else end - timedelta(days=90)

    logger.info("Syncing presença from %s to %s", start, end)

    try:
        eventos = await fetch_eventos_plenario(start.isoformat(), end.isoformat())
    except httpx.HTTPError as e:
        logger.error("Failed to fetch eventos: %s", e)
        return 0

    logger.info("Fetched %d plenary events", len(eventos))

    async with async_session() as db:
        # Build id_externo -> politico_id map
        result = await db.execute(
            select(Politico.id, Politico.id_externo_camara).where(
                Politico.id_externo_camara.isnot(None)
            )
        )
        politico_map = {row.id_externo_camara: row.id for row in result.all()}
        all_politico_ids = set(politico_map.values())

        # Load existing presença records to avoid duplicates
        existing_result = await db.execute(
            select(Presenca.sessao_id, Presenca.politico_id).where(
                Presenca.data >= start,
                Presenca.data <= end,
            )
        )
        existing_keys = {(row.sessao_id, row.politico_id) for row in existing_result.all()}

        count = 0
        for evento in eventos:
            evento_id = evento.get("id")
            data_str = evento.get("dataHoraInicio", "")
            if not evento_id or not data_str:
                continue

            try:
                evento_date = date.fromisoformat(data_str.split("T")[0])
            except ValueError:
                continue

            sessao_id = str(evento_id)

            # Fetch who attended this event
            try:
                deputados_presentes = await fetch_evento_deputados(evento_id)
            except httpx.HTTPError as e:
                logger.warning("Failed to fetch attendees for event %d: %s", evento_id, e)
                continue

            # Set of deputy IDs who were present
            presentes_ext_ids = set()
            for dep in deputados_presentes:
                ext_id = str(dep.get("id", ""))
                if ext_id:
                    presentes_ext_ids.add(ext_id)

            # Record presence for all known deputados
            for ext_id, politico_id in politico_map.items():
                key = (sessao_id, politico_id)
                if key in existing_keys:
                    continue

                presente = ext_id in presentes_ext_ids
                db.add(Presenca(
                    politico_id=politico_id,
                    sessao_id=sessao_id,
                    data=evento_date,
                    presente=presente,
                    justificativa=None,
                ))
                existing_keys.add(key)
                count += 1

        await db.commit()

    logger.info("Presença sync complete: %d records added", count)
    return count


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_presenca_camara(self):
            """Sync plenary attendance for all deputados."""
            try:
                asyncio.run(_sync_presenca_camara())
            except Exception as exc:
                logger.error("Failed to sync presenca: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
