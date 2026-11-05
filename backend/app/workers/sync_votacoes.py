import asyncio
import logging
from datetime import date, timedelta

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)


def parse_votacao_camara(raw: dict, detalhe: dict | None = None) -> dict:
    # Build resumo_simples from proposicoesAfetadas ementa or descUltimaAberturaVotacao
    resumo = None
    if detalhe:
        afetadas = detalhe.get("proposicoesAfetadas") or []
        if afetadas:
            ementa = afetadas[0].get("ementa", "")
            sigla = afetadas[0].get("siglaTipo", "")
            numero = afetadas[0].get("numero", "")
            ano = afetadas[0].get("ano", "")
            prefixo = f"{sigla} {numero}/{ano}" if sigla and numero else ""
            resumo = f"{prefixo}: {ementa}".strip(": ") if ementa else prefixo or None
        if not resumo:
            resumo = detalhe.get("descUltimaAberturaVotacao")

    aprovacao = raw.get("aprovacao")
    resultado = "aprovado" if aprovacao == 1 else "rejeitado" if aprovacao == 0 else str(aprovacao) if aprovacao is not None else None

    return {
        "id_externo": str(raw.get("id", "")),
        "proposicao_id": str(raw["proposicao"]["id"]) if raw.get("proposicao") and raw["proposicao"].get("id") else None,
        "data": date.fromisoformat(raw.get("data", "").split("T")[0]) if raw.get("data") else None,
        "descricao": raw.get("descricao"),
        "resumo_simples": resumo,
        "resultado": resultado,
        "casa": "camara",
    }


def parse_voto(raw: dict) -> dict:
    dep = raw.get("deputado_", {})
    return {
        "id_externo_camara": str(dep.get("id", "")),
        "voto": raw.get("tipoVoto", "").lower(),
    }


async def fetch_votacoes_camara(data_inicio: str, data_fim: str) -> list[dict]:
    url = f"{settings.CAMARA_API_BASE_URL}/votacoes"
    params = {
        "dataInicio": data_inicio,
        "dataFim": data_fim,
        "itens": 100,
        "pagina": 1,
        "ordem": "DESC",
        "ordenarPor": "dataHoraRegistro",
    }
    all_votacoes = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            all_votacoes.extend(data["dados"])

            links = {link["rel"]: link["href"] for link in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1

    return all_votacoes


async def fetch_votacao_detalhe(client: httpx.AsyncClient, votacao_id: str) -> dict | None:
    try:
        response = await client.get(f"{settings.CAMARA_API_BASE_URL}/votacoes/{votacao_id}")
        response.raise_for_status()
        return response.json().get("dados", {})
    except httpx.HTTPError:
        return None


async def fetch_votos(votacao_id: str) -> list[dict]:
    url = f"{settings.CAMARA_API_BASE_URL}/votacoes/{votacao_id}/votos"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get("dados", [])


async def _sync_votacoes_chunk(data_inicio: str, data_fim: str) -> int:
    """Sync votacoes for a single date range chunk."""
    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.votacao import Votacao, VotoPolitico

    try:
        raw_votacoes = await fetch_votacoes_camara(data_inicio, data_fim)
    except httpx.HTTPError as e:
        logger.error("Failed to fetch votacoes for %s to %s: %s", data_inicio, data_fim, e)
        return 0

    logger.info("Fetched %d votacoes for %s to %s", len(raw_votacoes), data_inicio, data_fim)

    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.id_externo_camara).where(
                Politico.id_externo_camara.isnot(None)
            )
        )
        politico_map = {row.id_externo_camara: row.id for row in result.all()}

        async with httpx.AsyncClient(timeout=30.0) as client:
            for raw in raw_votacoes:
                votacao_ext_id = str(raw.get("id", ""))

                # Fetch detail to get ementa from proposicoesAfetadas
                detalhe = await fetch_votacao_detalhe(client, votacao_ext_id)
                parsed = parse_votacao_camara(raw, detalhe)
                if not parsed["data"]:
                    continue

                # Match by id_externo first, fallback to descricao+data
                existing = await db.execute(
                    select(Votacao).where(Votacao.id_externo == parsed["id_externo"])
                )
                votacao = existing.scalars().first()
                if not votacao:
                    existing = await db.execute(
                        select(Votacao).where(
                            Votacao.descricao == parsed["descricao"],
                            Votacao.data == parsed["data"],
                            Votacao.casa == "camara",
                        )
                    )
                    votacao = existing.scalars().first()
                if votacao:
                    if not votacao.id_externo:
                        votacao.id_externo = parsed["id_externo"]
                    if not votacao.resumo_simples and parsed.get("resumo_simples"):
                        votacao.resumo_simples = parsed["resumo_simples"]
                    if votacao.resultado in (None, "1", "0", "True", "False") and parsed.get("resultado"):
                        votacao.resultado = parsed["resultado"]
                else:
                    votacao = Votacao(**parsed)
                    db.add(votacao)
                    await db.flush()

                try:
                    votos = await fetch_votos(votacao_ext_id)
                except httpx.HTTPError:
                    await db.commit()
                    continue

                # Uma consulta por votação (antes era uma por voto: ~500 idas ao banco por votação)
                ja_gravados = set(
                    (await db.execute(
                        select(VotoPolitico.politico_id).where(VotoPolitico.votacao_id == votacao.id)
                    )).scalars().all()
                )
                for voto_raw in votos:
                    voto = parse_voto(voto_raw)
                    politico_id = politico_map.get(voto["id_externo_camara"])
                    if politico_id and voto["voto"] and politico_id not in ja_gravados:
                        db.add(
                            VotoPolitico(
                                politico_id=politico_id,
                                votacao_id=votacao.id,
                                voto=voto["voto"],
                            )
                        )
                        ja_gravados.add(politico_id)

                # Grava votação por votação: o progresso fica visível e uma falha não perde o mês inteiro
                await db.commit()

        await db.commit()

    return len(raw_votacoes)


async def _sync_votacoes_batch(
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> int:
    """Sync votacoes in 90-day chunks to avoid API limits."""
    end = date.fromisoformat(data_fim) if data_fim else min(date.today(), date(2025, 12, 31))
    start = date.fromisoformat(data_inicio) if data_inicio else date(2025, 2, 1)
    chunk_days = 90
    total = 0

    current = start
    while current < end:
        chunk_end = min(current + timedelta(days=chunk_days), end)
        count = await _sync_votacoes_chunk(current.isoformat(), chunk_end.isoformat())
        total += count
        logger.info("Chunk %s to %s: %d votacoes", current.isoformat(), chunk_end.isoformat(), count)
        current = chunk_end + timedelta(days=1)

    logger.info("Total votacoes synced: %d", total)
    return total


async def _sync_votacoes_camara():
    """Sync all votacoes (non-batched, for Celery)."""
    await _sync_votacoes_batch()


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_votacoes_camara(self):
            """Sync recent votacoes from Camara API."""
            try:
                asyncio.run(_sync_votacoes_camara())
            except Exception as exc:
                logger.error("Failed to sync votacoes: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
