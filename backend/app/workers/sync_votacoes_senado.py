import asyncio
import logging
from datetime import date, timedelta

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)


async def fetch_votacoes_senado(data_inicio: str, data_fim: str) -> list[dict]:
    """Fetch plenary votes from Senado API for a date range (max 2 months).

    Senado date format in URL: YYYYMMDD (no separators).
    """
    start_fmt = data_inicio.replace("-", "")
    end_fmt = data_fim.replace("-", "")
    url = f"{settings.SENADO_API_BASE_URL}/plenario/lista/votacao/{start_fmt}/{end_fmt}.json"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()

    # Navigate the deeply nested Senado XML-like JSON structure
    # Try both known response shapes
    lista = data.get("ListaVotacoes", data.get("ListaVotacoesPlenario", {}))
    votacoes = lista.get("Votacoes", {}).get("Votacao", [])

    # API returns a single dict if only one result, normalize to list
    if isinstance(votacoes, dict):
        votacoes = [votacoes]

    return votacoes


def _normalize_voto(sigla_voto: str) -> str:
    """Normalize Senado vote codes to standard format.

    Senado uses: Sim, Não, Abstenção, NCom (Não Compareceu),
                 Obstrução, P-NRV (Presente - Não Registrou Voto),
                 MIS (Missão), AP (Atividade Parlamentar), etc.
    """
    sigla = sigla_voto.strip().lower()
    mapping = {
        "sim": "sim",
        "não": "nao",
        "nao": "nao",
        "abstenção": "abstencao",
        "abstencao": "abstencao",
        "obstrução": "obstrucao",
        "obstrucao": "obstrucao",
        "ncom": "ausente",
        "p-nrv": "presente_nao_votou",
        "mis": "ausente_missao",
        "ap": "ausente_atividade",
        "lp": "licenca",
    }
    return mapping.get(sigla, sigla)


def _parse_senado_votacao(votacao_raw: dict) -> dict | None:
    """Parse a Senado votacao record into our Votacao model fields."""
    # Fields may be at top level or nested under SessaoPlenaria
    sessao = votacao_raw.get("SessaoPlenaria", votacao_raw)
    codigo_sessao = sessao.get("CodigoSessao", votacao_raw.get("CodigoSessao", ""))

    # Extract date
    data_str = sessao.get("DataSessao", votacao_raw.get("DataSessao", ""))
    if not data_str:
        return None

    try:
        if "-" in data_str:
            sessao_date = date.fromisoformat(data_str.split("T")[0])
        elif "/" in data_str:
            parts = data_str.split("/")
            sessao_date = date(int(parts[2]), int(parts[1]), int(parts[0]))
        else:
            return None
    except (ValueError, IndexError):
        return None

    # Build description from materia info
    sigla_tipo = votacao_raw.get("SiglaMateria", "") or votacao_raw.get("SiglaTipoMateria", "")
    numero = votacao_raw.get("NumeroMateria", "")
    ano = votacao_raw.get("AnoMateria", "")
    ementa = votacao_raw.get("Ementa", "") or votacao_raw.get("DescricaoVotacao", "")

    descricao = votacao_raw.get("DescricaoVotacao", "")
    resumo = None
    if sigla_tipo and numero:
        prefixo = f"{sigla_tipo} {numero}/{ano}" if ano else f"{sigla_tipo} {numero}"
        resumo = f"{prefixo}: {ementa}".strip(": ") if ementa else prefixo

    # Result: "A" = Aprovado, "R" = Rejeitado
    resultado_raw = votacao_raw.get("Resultado", "")
    resultado = None
    if resultado_raw:
        r = resultado_raw.strip().upper()
        if r == "A" or "aprovad" in r.lower():
            resultado = "aprovado"
        elif r == "R" or "rejeitad" in r.lower():
            resultado = "rejeitado"
        else:
            resultado = resultado_raw.strip()

    # Unique external ID for this votacao
    codigo_votacao = votacao_raw.get("CodigoVotacaoSve", "") or votacao_raw.get("CodigoSessaoVotacao", "") or votacao_raw.get("SequencialSessao", "")
    id_externo = f"senado-{codigo_sessao}-{codigo_votacao}" if codigo_votacao else f"senado-{codigo_sessao}"

    return {
        "id_externo": id_externo,
        # Código da matéria no Senado: leva à página oficial dela
        "proposicao_id": str(votacao_raw.get("CodigoMateria") or "") or None,
        "data": sessao_date,
        "descricao": descricao or None,
        "resumo_simples": resumo,
        "resultado": resultado,
        "casa": "senado",
    }


def _extract_votos(votacao_raw: dict) -> list[dict]:
    """Extract individual senator votes from a votacao record."""
    votos_wrapper = votacao_raw.get("Votos", {}).get("VotoParlamentar", [])
    if isinstance(votos_wrapper, dict):
        votos_wrapper = [votos_wrapper]

    votos = []
    for voto in votos_wrapper:
        # Try flat structure first, then nested IdentificacaoParlamentar
        identificacao = voto.get("IdentificacaoParlamentar", voto)
        codigo = str(identificacao.get("CodigoParlamentar", ""))
        sigla_voto = voto.get("Voto", "") or voto.get("SiglaVoto", "")
        if codigo and sigla_voto:
            normalized = _normalize_voto(sigla_voto)
            votos.append({
                "id_externo_senado": codigo,
                "voto": normalized[:20],
            })

    return votos


async def _sync_votacoes_senado_chunk(data_inicio: str, data_fim: str) -> int:
    """Sync votacoes for a single date range chunk (max 2 months)."""
    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.votacao import Votacao, VotoPolitico

    try:
        raw_votacoes = await fetch_votacoes_senado(data_inicio, data_fim)
    except httpx.HTTPError as e:
        logger.error("Failed to fetch senado votacoes for %s to %s: %s", data_inicio, data_fim, e)
        return 0

    logger.info("Fetched %d senado votacoes for %s to %s", len(raw_votacoes), data_inicio, data_fim)

    if not raw_votacoes:
        return 0

    async with async_session() as db:
        # Build id_externo_senado -> politico_id map
        result = await db.execute(
            select(Politico.id, Politico.id_externo_senado).where(
                # Inclui quem já saiu: o voto é de quem estava lá no dia, não de quem está hoje
                Politico.id_externo_senado.isnot(None),
            )
        )
        politico_map = {row.id_externo_senado: row.id for row in result.all()}

        count = 0
        for votacao_raw in raw_votacoes:
            parsed = _parse_senado_votacao(votacao_raw)
            if not parsed:
                continue

            # Check if votacao already exists
            existing = await db.execute(
                select(Votacao).where(Votacao.id_externo == parsed["id_externo"])
            )
            votacao = existing.scalars().first()

            if votacao:
                # Update fields if they were missing
                if not votacao.resumo_simples and parsed.get("resumo_simples"):
                    votacao.resumo_simples = parsed["resumo_simples"]
                if not votacao.proposicao_id and parsed.get("proposicao_id"):
                    votacao.proposicao_id = parsed["proposicao_id"]
                if votacao.resultado in (None, "") and parsed.get("resultado"):
                    votacao.resultado = parsed["resultado"]
            else:
                votacao = Votacao(**parsed)
                db.add(votacao)
                await db.flush()
                count += 1

            # Insert individual votes
            votos = _extract_votos(votacao_raw)
            # Uma consulta por votação, em vez de uma por voto
            ja_gravados = set(
                (await db.execute(
                    select(VotoPolitico.politico_id).where(VotoPolitico.votacao_id == votacao.id)
                )).scalars().all()
            )
            for voto_data in votos:
                politico_id = politico_map.get(voto_data["id_externo_senado"])
                if not politico_id or politico_id in ja_gravados:
                    continue
                db.add(
                    VotoPolitico(
                        politico_id=politico_id,
                        votacao_id=votacao.id,
                        voto=voto_data["voto"],
                    )
                )
                ja_gravados.add(politico_id)

            await db.commit()

        await db.commit()

    return count


async def _sync_votacoes_senado(
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> int:
    """Sync votacoes from Senado API in 55-day chunks (API max is 2 months)."""
    end = date.fromisoformat(data_fim) if data_fim else date.today()
    start = date.fromisoformat(data_inicio) if data_inicio else end - timedelta(days=60)

    chunk_days = 55  # Stay safely under 2 months
    total = 0

    current = start
    while current < end:
        chunk_end = min(current + timedelta(days=chunk_days), end)
        count = await _sync_votacoes_senado_chunk(current.isoformat(), chunk_end.isoformat())
        total += count
        logger.info(
            "Senado votacoes chunk %s to %s: %d new votacoes",
            current.isoformat(),
            chunk_end.isoformat(),
            count,
        )
        current = chunk_end + timedelta(days=1)
        # Rate limiting: brief pause between chunks
        await asyncio.sleep(1)

    logger.info("Total senado votacoes synced: %d", total)
    return total


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_votacoes_senado(self):
            """Sync recent votacoes from Senado API."""
            try:
                asyncio.run(_sync_votacoes_senado())
            except Exception as exc:
                logger.error("Failed to sync votacoes senado: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
