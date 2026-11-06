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

    # A API atual responde "ListaVotacoes"; versões antigas usavam "ListaVotacoesPlenario"
    lista = data.get("ListaVotacoes") or data.get("ListaVotacoesPlenario") or {}
    votacoes = (lista.get("Votacoes") or {}).get("Votacao", [])

    # API returns a single dict if only one result, normalize to list
    if isinstance(votacoes, dict):
        votacoes = [votacoes]

    return votacoes


# Códigos do Senado que indicam que o senador estava no plenário (votou ou registrou presença)
CODIGOS_PRESENTE = {"sim", "não", "nao", "abstenção", "abstencao", "votou", "p-nrv", "obstrução", "obstrucao"}
# Ausências com motivo oficial, guardado como justificativa
JUSTIFICATIVAS = {
    "AP": "Atividade parlamentar",
    "MIS": "Missão oficial",
    "LS": "Licença saúde",
    "LP": "Licença particular",
    "LG": "Licença gestante",
    "LAP": "Licença paternidade",
    "REP": "Representação da Casa",
}


def _presente(codigo_voto: str) -> bool:
    c = (codigo_voto or "").strip().lower()
    return c in CODIGOS_PRESENTE or c.startswith("presidente")


def _data_sessao(votacao: dict) -> date | None:
    sessao = votacao.get("SessaoPlenaria") or votacao
    data_str = sessao.get("DataSessao") or ""
    try:
        if "-" in data_str:
            return date.fromisoformat(data_str.split("T")[0])
        if "/" in data_str:
            dia, mes, ano = data_str.split("/")
            return date(int(ano), int(mes), int(dia))
    except ValueError:
        return None
    return None


def _extract_senadores_from_votacao(votacao: dict) -> tuple[str, list[dict]]:
    """Extract session info and senator votes from a Senado votacao record.

    Returns (session_code, list of {codigo, nome, voto}). Aceita o formato atual da API
    (campos no topo, voto em "Voto") e o antigo (SessaoPlenaria/IdentificacaoParlamentar/SiglaVoto).
    """
    sessao = votacao.get("SessaoPlenaria") or votacao
    codigo_sessao = str(sessao.get("CodigoSessao", ""))

    votos_wrapper = (votacao.get("Votos") or {}).get("VotoParlamentar", [])
    if isinstance(votos_wrapper, dict):
        votos_wrapper = [votos_wrapper]

    senadores = []
    for voto in votos_wrapper:
        identificacao = voto.get("IdentificacaoParlamentar") or voto
        codigo = str(identificacao.get("CodigoParlamentar", ""))
        if codigo:
            senadores.append({
                "codigo": codigo,
                "nome": identificacao.get("NomeParlamentar", ""),
                "voto": voto.get("Voto") or voto.get("SiglaVoto") or "",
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
            )
        )
        politico_map = {row.id_externo_senado: row.id for row in result.all()}

        # Load existing presença to avoid duplicates
        existing_result = await db.execute(
            select(Presenca.sessao_id, Presenca.politico_id).where(
                Presenca.data >= start,
                Presenca.data <= end,
            )
        )
        existing_keys = {(row.sessao_id, row.politico_id) for row in existing_result.all()}

        # Uma sessão pode ter várias votações: o senador está presente se aparece presente em
        # qualquer uma delas. Só entra quem consta na lista da votação (quem estava no exercício).
        sessoes: dict[str, dict] = {}
        for votacao in all_votacoes:
            sessao_date = _data_sessao(votacao)
            if not sessao_date:
                continue
            codigo_sessao, senadores = _extract_senadores_from_votacao(votacao)
            if not codigo_sessao:
                continue
            s = sessoes.setdefault(codigo_sessao, {"data": sessao_date, "status": {}})
            for sen in senadores:
                anterior = s["status"].get(sen["codigo"])
                if anterior is None or (not anterior[0] and _presente(sen["voto"])):
                    s["status"][sen["codigo"]] = (_presente(sen["voto"]), sen["voto"].strip())

        count = 0
        for codigo_sessao, s in sessoes.items():
            sessao_id = f"senado-{codigo_sessao}"
            for ext_id, (presente, codigo_voto) in s["status"].items():
                politico_id = politico_map.get(ext_id)
                key = (sessao_id, politico_id)
                if not politico_id or key in existing_keys:
                    continue
                db.add(Presenca(
                    politico_id=politico_id,
                    sessao_id=sessao_id,
                    data=s["data"],
                    presente=presente,
                    justificativa=None if presente else JUSTIFICATIVAS.get(codigo_voto.upper()),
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
