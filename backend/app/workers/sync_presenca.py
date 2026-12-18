import asyncio
import logging
from datetime import date, timedelta

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)

# Câmara event type codes for plenary sessions
# 110 = Sessão Deliberativa, 112 = Reunião Deliberativa
PLENARY_EVENT_TYPES = [110, 112]
# Só conta o Plenário: reuniões de comissão contavam como falta para todos os não membros
SIGLA_PLENARIO = "PLEN"
# Presenças do Senado ("senado-<código>"): quem tem id da Câmara e do Senado não pode perdê-las nas limpezas da Câmara
SESSAO_SENADO = "senado-%"


def _eh_sessao_do_plenario(evento: dict) -> bool:
    """Sessão do Plenário já realizada. Convocada ou em andamento ainda não tem lista de presença."""
    orgaos = {o.get("sigla") for o in evento.get("orgaos") or []}
    return SIGLA_PLENARIO in orgaos and (evento.get("situacao") or "").strip().lower().startswith("encerrada")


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
                all_eventos.extend(e for e in data.get("dados", []) if _eh_sessao_do_plenario(e))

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


async def fetch_deputados_em_exercicio(dia: date) -> set[str]:
    """Ids (Câmara) dos deputados em exercício nesse dia. Licenciados e suplentes fora não entram."""
    url = f"{settings.CAMARA_API_BASE_URL}/deputados"
    params = {"dataInicio": dia.isoformat(), "dataFim": dia.isoformat(), "itens": 1000, "pagina": 1}
    ids: set[str] = set()
    async with httpx.AsyncClient(timeout=30.0, headers={"Accept": "application/json"}) as client:
        while True:
            for tentativa in range(3):
                try:
                    response = await client.get(url, params=params)
                    if response.status_code >= 500 and tentativa < 2:
                        await asyncio.sleep(2 * (tentativa + 1))
                        continue
                    response.raise_for_status()
                    break
                except (httpx.TimeoutException, httpx.TransportError):
                    if tentativa == 2:
                        raise
                    await asyncio.sleep(2 * (tentativa + 1))
            data = response.json()
            ids.update(str(d["id"]) for d in data.get("dados", []) if d.get("id"))
            links = {link["rel"]: link["href"] for link in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1
    if not ids:
        raise RuntimeError(f"A Câmara não listou deputados em exercício em {dia}")
    return ids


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
        raise  # sem a lista não há o que gravar; o passo precisa aparecer com erro, não "0 novos"

    logger.info("Fetched %d plenary events", len(eventos))

    async with async_session() as db:
        # Build id_externo -> politico_id map
        result = await db.execute(
            select(Politico.id, Politico.id_externo_camara).where(
                Politico.id_externo_camara.isnot(None)
            )
        )
        politico_map = {row.id_externo_camara: row.id for row in result.all()}

        # Load existing presença records to avoid duplicates
        existing_result = await db.execute(
            select(Presenca.sessao_id, Presenca.politico_id).where(
                Presenca.data >= start,
                Presenca.data <= end,
            )
        )
        existing_keys = {(row.sessao_id, row.politico_id) for row in existing_result.all()}

        count = 0
        em_exercicio: dict[date, set[str]] = {}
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

            # Só conta falta de quem estava em exercício no dia (fora licenciados e ex-deputados)
            if evento_date not in em_exercicio:
                try:
                    em_exercicio[evento_date] = await fetch_deputados_em_exercicio(evento_date)
                except (httpx.HTTPError, RuntimeError) as e:
                    logger.warning("Sem lista de exercício em %s, sessão %s pulada: %s", evento_date, evento_id, e)
                    continue
            esperados = em_exercicio[evento_date] | presentes_ext_ids

            for ext_id, politico_id in politico_map.items():
                if ext_id not in esperados:
                    continue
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


async def _limpar_faltas_fora_exercicio(data_inicio: str, data_fim: str) -> int:
    """Apaga faltas da Câmara gravadas para quem não estava em exercício no dia. Devolve quantas."""
    from sqlalchemy import delete, distinct

    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.presenca import Presenca

    inicio, fim = date.fromisoformat(data_inicio), date.fromisoformat(data_fim)
    async with async_session() as db:
        deputados = {
            row.id_externo_camara: row.id for row in (await db.execute(
                select(Politico.id, Politico.id_externo_camara)
                .where(Politico.id_externo_camara.isnot(None))
            )).all()
        }
        dias = [d for (d,) in (await db.execute(
            select(distinct(Presenca.data))
            .where(Presenca.data >= inicio, Presenca.data <= fim,
                   Presenca.politico_id.in_(list(deputados.values())),
                   Presenca.sessao_id.notlike(SESSAO_SENADO))
            .order_by(Presenca.data)
        )).all()]

    apagadas = 0
    for dia in dias:
        exercicio = await fetch_deputados_em_exercicio(dia)
        fora = [pid for ext, pid in deputados.items() if ext not in exercicio]
        async with async_session() as db:
            for i in range(0, len(fora), 500):
                r = await db.execute(
                    delete(Presenca).where(
                        Presenca.data == dia,
                        Presenca.presente.is_(False),
                        Presenca.politico_id.in_(fora[i:i + 500]),
                        Presenca.sessao_id.notlike(SESSAO_SENADO),
                    )
                )
                apagadas += r.rowcount or 0
            await db.commit()
    logger.info("Faltas fora do exercício apagadas (%s a %s): %d", data_inicio, data_fim, apagadas)
    return apagadas


async def _limpar_sessoes_fora_plenario(data_inicio: str, data_fim: str) -> int:
    """Apaga presenças e faltas da Câmara gravadas em reuniões de comissão ou sessões canceladas."""
    from sqlalchemy import delete

    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.presenca import Presenca

    plenario = {str(e["id"]) for e in await fetch_eventos_plenario(data_inicio, data_fim) if e.get("id")}
    if not plenario:
        # Recesso ou resposta vazia: sem a lista do Plenário não dá para saber o que apagar
        logger.info("Sem sessões do Plenário entre %s e %s; nada apagado", data_inicio, data_fim)
        return 0

    async with async_session() as db:
        deputados = select(Politico.id).where(Politico.id_externo_camara.isnot(None))
        r = await db.execute(
            delete(Presenca).where(
                Presenca.data >= date.fromisoformat(data_inicio),
                Presenca.data <= date.fromisoformat(data_fim),
                Presenca.politico_id.in_(deputados),
                Presenca.sessao_id.not_in(plenario),
                Presenca.sessao_id.notlike(SESSAO_SENADO),
            )
        )
        await db.commit()
    apagadas = r.rowcount or 0
    logger.info("Registros fora do Plenário apagados (%s a %s): %d", data_inicio, data_fim, apagadas)
    return apagadas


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
