"""Sincroniza a orientação das bancadas (partidos, blocos, Governo) em cada votação da Câmara.

Fonte: GET {CAMARA_API_BASE_URL}/votacoes/{id}/orientacoes
Cada item traz siglaPartidoBloco, codTipoLideranca e orientacaoVoto.
"""

import asyncio
import logging
import unicodedata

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
    url = f"{settings.CAMARA_API_BASE_URL}/votacoes/{votacao_id_externo}/orientacoes"
    response = await client.get(url)
    response.raise_for_status()
    return response.json().get("dados", [])


async def _sync_orientacoes_camara(limite: int | None = None) -> int:
    """Busca orientações das votações da Câmara que ainda não têm nenhuma registrada."""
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
        if limite:
            stmt = stmt.limit(limite)
        pendentes = (await db.execute(stmt)).all()
        logger.info("Votações sem orientação: %d", len(pendentes))

        async with httpx.AsyncClient(timeout=30.0) as client:
            for votacao_id, id_externo in pendentes:
                try:
                    itens = await fetch_orientacoes(client, id_externo)
                except httpx.HTTPError as e:
                    logger.warning("Falha ao buscar orientações da votação %s: %s", id_externo, e)
                    continue

                vistas: set[str] = set()
                for raw in itens:
                    parsed = parse_orientacao(raw)
                    if not parsed or parsed["sigla_bancada"] in vistas:
                        continue
                    vistas.add(parsed["sigla_bancada"])
                    db.add(OrientacaoVotacao(votacao_id=votacao_id, **parsed))
                    total += 1

            await db.commit()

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
