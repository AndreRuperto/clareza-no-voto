import asyncio
import logging
import re
from datetime import date

import httpx
from sqlalchemy import and_, or_, select

from app.core.config import settings

logger = logging.getLogger(__name__)

PAGE_SIZE = 15


def _normalize_name(name: str) -> str:
    """Normalize name for comparison: uppercase, strip, collapse spaces."""
    return re.sub(r"\s+", " ", name.strip().upper())


async def fetch_emendas_por_autor(nome: str, ano: int, pagina: int = 1) -> list[dict]:
    """Fetch parliamentary amendments by author name from TransfereGov API."""
    url = f"{settings.TRANSFEREGOV_API_BASE_URL}/transferenciasespeciais/plano_acao_especial"
    params = {
        "nome_parlamentar_emenda_plano_acao": f"ilike.*{nome}*",
        "ano_plano_acao": f"eq.{ano}",
        "limit": PAGE_SIZE,
        "offset": (pagina - 1) * PAGE_SIZE,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        return response.json()


async def fetch_all_emendas_autor(nome: str, ano: int) -> list[dict]:
    """Fetch all pages of amendments for an author in a given year."""
    all_emendas = []
    pagina = 1

    while True:
        batch = await fetch_emendas_por_autor(nome, ano, pagina)
        all_emendas.extend(batch)
        if len(batch) < PAGE_SIZE:
            break
        pagina += 1

    return all_emendas


def parse_emenda(raw: dict, politico_id: int) -> dict:
    """Parse TransfereGov response into our EmendaParlamentar model fields."""
    return {
        "politico_id": politico_id,
        "id_plano_acao": raw.get("id_plano_acao"),
        "codigo_plano_acao": raw.get("codigo_plano_acao"),
        "ano": raw.get("ano_plano_acao"),
        "numero_emenda": raw.get("numero_emenda_parlamentar_plano_acao"),
        "situacao": raw.get("situacao_plano_acao"),
        "valor_custeio": float(raw.get("valor_custeio_plano_acao", 0) or 0),
        "valor_investimento": float(raw.get("valor_investimento_plano_acao", 0) or 0),
        "cnpj_beneficiario": raw.get("cnpj_beneficiario_plano_acao"),
        "nome_beneficiario": raw.get("nome_beneficiario_plano_acao"),
        "uf_beneficiario": raw.get("uf_beneficiario_plano_acao"),
        "area_politica_publica": (
            raw.get("codigo_descricao_areas_politicas_publicas_plano_acao") or ""
        )[:500] or None,
    }


async def _sync_emendas(anos: list[int] | None = None) -> int:
    """Sync parliamentary amendments from TransfereGov for all politicians."""
    from app.core.database import async_session
    from app.models.emenda import EmendaParlamentar
    from app.models.politico import Politico

    if anos is None:
        anos = [2024, 2023]

    logger.info("Starting emendas sync for anos: %s", anos)

    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.nome, Politico.cargo_atual).where(
                # A emenda do ano da troca foi proposta por quem estava no cargo no ano anterior: sem os
                # deputados que saíram nesse ano, as emendas deles não entrariam (ADR 011)
                or_(
                    Politico.cargo_atual.in_(["deputado", "senador"]),
                    and_(Politico.cargo_atual == "ex-deputado",
                         Politico.data_fim_mandato >= date(min(anos), 1, 1)),
                ),
            )
        )
        politicos = result.all()

    logger.info("Found %d politicos to sync emendas", len(politicos))

    async with async_session() as db:
        # Load existing id_plano_acao to avoid duplicates
        existing_result = await db.execute(
            select(EmendaParlamentar.id_plano_acao).where(
                EmendaParlamentar.id_plano_acao.isnot(None)
            )
        )
        existing_ids = {r[0] for r in existing_result.all()}

        count = 0
        for politico_id, nome, _cargo_atual in politicos:
            for ano in anos:
                try:
                    raw_emendas = await fetch_all_emendas_autor(nome, ano)

                    for raw in raw_emendas:
                        id_plano = raw.get("id_plano_acao")
                        if id_plano in existing_ids:
                            continue

                        # Verify the name actually matches (ilike is fuzzy)
                        nome_parlamentar = raw.get(
                            "nome_parlamentar_emenda_plano_acao", ""
                        )
                        if not nome_parlamentar:
                            continue

                        # Check that at least the surname matches
                        nome_parts = _normalize_name(nome).split()
                        parlamentar_parts = _normalize_name(nome_parlamentar).split()
                        sobrenome = nome_parts[-1] if nome_parts else ""
                        if sobrenome not in parlamentar_parts:
                            continue

                        parsed = parse_emenda(raw, politico_id)
                        db.add(EmendaParlamentar(**parsed))
                        existing_ids.add(id_plano)
                        count += 1

                except httpx.HTTPError as e:
                    logger.warning(
                        "Failed to fetch emendas for %s (%d): %s", nome, ano, e
                    )
                    continue

                # Be gentle with the API
                await asyncio.sleep(1.0)

        await db.commit()

    logger.info("Emendas sync complete: %d new records", count)
    return count


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_emendas(self):
            """Sync parliamentary amendments from TransfereGov."""
            try:
                asyncio.run(_sync_emendas())
            except Exception as exc:
                logger.error("Failed to sync emendas: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
