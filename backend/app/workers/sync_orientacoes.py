"""Sincroniza a orientação das bancadas (partidos, blocos, Governo) em cada votação da Câmara.

Fonte: GET {CAMARA_API_BASE_URL}/votacoes/{id}/orientacoes
Cada item traz siglaPartidoBloco, codTipoLideranca e orientacaoVoto.
"""

import asyncio
import logging
import unicodedata
from collections.abc import Callable
from datetime import date

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)

_ORIENTACOES_CONHECIDAS = {
    "sim": "sim",
    "nao": "não",
    "liberado": "liberado",
    "obstrucao": "obstrução",
    "abstencao": "abstenção",
}


def _sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )


def normalizar_orientacao(valor: str | None) -> str | None:
    if not valor:
        return None
    chave = _sem_acento(valor.strip().lower())
    return _ORIENTACOES_CONHECIDAS.get(chave)


def normalizar_sigla(sigla: str | None) -> str | None:
    if not sigla:
        return None
    return sigla.strip().upper()


def parse_orientacao(raw: dict) -> dict | None:
    sigla = normalizar_sigla(raw.get("siglaPartidoBloco"))
    orientacao = normalizar_orientacao(raw.get("orientacaoVoto"))
    if not sigla or not orientacao:
        return None
    return {
        "sigla_bancada": sigla,
        "tipo_lideranca": (raw.get("codTipoLideranca") or None),
        "orientacao": orientacao,
    }


async def fetch_orientacoes(client: httpx.AsyncClient, votacao_id_externo: str) -> list[dict]:
    from app.workers.sync_votacoes import _get_dados  # mesmas novas tentativas para 5xx/timeout

    url = f"{settings.CAMARA_API_BASE_URL}/votacoes/{votacao_id_externo}/orientacoes"
    return await _get_dados(client, url) or []


CONCORRENCIA = 12
LOTE = 200


async def _sync_orientacoes_camara(
    limite: int | None = None,
    progresso: Callable[[int, int], None] | None = None,
    desde: date | None = None,
) -> int:
    """Busca orientações das votações da Câmara que ainda não têm nenhuma registrada.

    A maioria das votações (as simbólicas de comissão) não tem orientação, então elas continuam
    "sem orientação" depois de verificadas. Por isso a lista de pendentes é lida uma vez só e
    percorrida inteira, em paralelo, em vez de ser relida a cada rodada.
    """
    from app.core.database import async_session
    from app.models.orientacao import OrientacaoVotacao
    from app.models.votacao import Votacao

    total = 0
    async with async_session() as db:
        ja_tem = select(OrientacaoVotacao.votacao_id).distinct()
        stmt = (
            select(Votacao.id, Votacao.id_externo)
            .where(Votacao.casa == "camara", Votacao.id_externo.isnot(None))
            .where(Votacao.id.not_in(ja_tem))
            .order_by(Votacao.data.desc())
        )
        if desde:  # rotina diária: só as votações recentes, não as ~28 mil antigas sem orientação
            stmt = stmt.where(Votacao.data >= desde)
        if limite:
            stmt = stmt.limit(limite)
        pendentes = (await db.execute(stmt)).all()
        logger.info("Votações sem orientação: %d", len(pendentes))

        sem = asyncio.Semaphore(CONCORRENCIA)

        async with httpx.AsyncClient(timeout=30.0) as client:

            async def baixar(id_externo: str):
                async with sem:
                    try:
                        return await fetch_orientacoes(client, id_externo)
                    except httpx.HTTPError as e:
                        logger.warning("Falha ao buscar orientações da votação %s: %s", id_externo, e)
                        return []

            for inicio in range(0, len(pendentes), LOTE):
                lote = pendentes[inicio:inicio + LOTE]
                baixados = await asyncio.gather(*(baixar(ext) for _, ext in lote))
                for (votacao_id, _), itens in zip(lote, baixados, strict=False):
                    vistas: set[str] = set()
                    for raw in itens:
                        parsed = parse_orientacao(raw)
                        if not parsed or parsed["sigla_bancada"] in vistas:
                            continue
                        vistas.add(parsed["sigla_bancada"])
                        db.add(OrientacaoVotacao(votacao_id=votacao_id, **parsed))
                        total += 1
                await db.commit()
                if progresso:
                    progresso(min(inicio + LOTE, len(pendentes)), len(pendentes))

    logger.info("Orientações gravadas: %d", total)
    return total


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_orientacoes_camara(self):
            """Sincroniza orientações de bancada das votações da Câmara."""
            try:
                asyncio.run(_sync_orientacoes_camara())
            except Exception as exc:
                logger.error("Failed to sync orientacoes: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
