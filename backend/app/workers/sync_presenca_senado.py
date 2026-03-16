import asyncio
import logging
from datetime import date, timedelta

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)


async def fetch_votacoes_senado(data_inicio: str, data_fim: str) -> list[dict]:
    """Fetch plenary votes from Senado API for a date range (max 2 months).

    Senado date format: YYYYMMDD (no separators).
    """
    start_fmt = data_inicio.replace("-", "")
    end_fmt = data_fim.replace("-", "")
    url = f"{settings.SENADO_API_BASE_URL}/plenario/lista/votacao/{start_fmt}/{end_fmt}.json"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()

    # Navigate the deeply nested Senado XML-like JSON structure
    lista = data.get("ListaVotacoesPlenario", {})
    votacoes = lista.get("Votacoes", {}).get("Votacao", [])

    # API returns a single dict if only one result, normalize to list
    if isinstance(votacoes, dict):
        votacoes = [votacoes]

    return votacoes


def _extract_senadores_from_votacao(votacao: dict) -> tuple[str, list[dict]]:
    """Extract session info and senator votes from a Senado votacao record.

    Returns (session_code, list of {codigo, nome, voto}).
    """
    sessao = votacao.get("SessaoPlenaria", {})
    codigo_sessao = sessao.get("CodigoSessao", "")

    votos_wrapper = votacao.get("Votos", {}).get("VotoParlamentar", [])
    if isinstance(votos_wrapper, dict):
        votos_wrapper = [votos_wrapper]

    senadores = []
    for voto in votos_wrapper:
        identificacao = voto.get("IdentificacaoParlamentar", {})
        codigo = str(identificacao.get("CodigoParlamentar", ""))
        nome = identificacao.get("NomeParlamentar", "")
        tipo_voto = voto.get("SiglaVoto", "")  # Sim, Não, Abstenção, NCom, etc.
        if codigo:
            senadores.append({
                "codigo": codigo,
                "nome": nome,
                "voto": tipo_voto,
            })

    return codigo_sessao, senadores


async def _sync_presenca_senado(
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> int:
    """Sync plenary attendance for senators derived from voting records.

    If a senator voted in a session, they were present.
    If they didn't vote, they were absent.
    """
    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.presenca import Presenca

    end = date.fromisoformat(data_fim) if data_fim else date.today()
    start = date.fromisoformat(data_inicio) if data_inicio else end - timedelta(days=60)

    logger.info("Syncing presença senado from %s to %s", start, end)

    # Senado API max range is 2 months, split into chunks
    chunk_days = 55  # Stay safely under 2 months
    all_votacoes = []
    current = start
    while current < end:
        chunk_end = min(current + timedelta(days=chunk_days), end)
        try:
            votacoes = await fetch_votacoes_senado(current.isoformat(), chunk_end.isoformat())
            all_votacoes.extend(votacoes)
        except httpx.HTTPError as e:
            logger.warning("Failed to fetch senado votacoes for %s to %s: %s", current, chunk_end, e)
        current = chunk_end + timedelta(days=1)

    logger.info("Fetched %d senado votacoes", len(all_votacoes))

    if not all_votacoes:
        return 0

    async with async_session() as db:
        # Build id_externo_senado -> politico_id map
        result = await db.execute(
            select(Politico.id, Politico.id_externo_senado).where(
                Politico.id_externo_senado.isnot(None),
                Politico.cargo_atual == "senador",
            )
        )
        politico_map = {row.id_externo_senado: row.id for row in result.all()}
        all_senador_ids = set(politico_map.values())

        # Load existing presença to avoid duplicates
        existing_result = await db.execute(
            select(Presenca.sessao_id, Presenca.politico_id).where(
                Presenca.data >= start,
                Presenca.data <= end,
            )
        )
        existing_keys = {(row.sessao_id, row.politico_id) for row in existing_result.all()}

        count = 0
        for votacao in all_votacoes:
            sessao = votacao.get("SessaoPlenaria", {})
            data_str = sessao.get("DataSessao", "")
            if not data_str:
                continue

            try:
                # Senado dates can be YYYY-MM-DD or DD/MM/YYYY
                if "-" in data_str:
                    sessao_date = date.fromisoformat(data_str.split("T")[0])
                elif "/" in data_str:
                    parts = data_str.split("/")
                    sessao_date = date(int(parts[2]), int(parts[1]), int(parts[0]))
                else:
                    continue
            except (ValueError, IndexError):
                continue

            codigo_sessao, senadores_votaram = _extract_senadores_from_votacao(votacao)
            sessao_id = f"senado-{codigo_sessao}"

            # Set of senator codes who voted (= were present)
            presentes_codigos = {s["codigo"] for s in senadores_votaram}

            for ext_id, politico_id in politico_map.items():
                key = (sessao_id, politico_id)
                if key in existing_keys:
                    continue

                presente = ext_id in presentes_codigos
                db.add(Presenca(
                    politico_id=politico_id,
                    sessao_id=sessao_id,
                    data=sessao_date,
                    presente=presente,
                    justificativa=None,
                ))
                existing_keys.add(key)
                count += 1

        await db.commit()

    logger.info("Presença senado sync complete: %d records added", count)
    return count


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_presenca_senado(self):
            """Sync plenary attendance for senators."""
            try:
                asyncio.run(_sync_presenca_senado())
            except Exception as exc:
                logger.error("Failed to sync presenca senado: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
