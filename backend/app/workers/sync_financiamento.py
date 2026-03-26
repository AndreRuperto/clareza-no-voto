import asyncio
import logging
from datetime import date

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)

# TSE election codes by year (ordinary elections)
ELEICAO_CODES = {
    2022: {"presidente": "544", "governador": "546", "senador": "546", "deputado_federal": "546"},
    2024: {"prefeito": "619", "vereador": "619"},
    2020: {"prefeito": "426", "vereador": "426"},
    2018: {"presidente": "297", "governador": "299", "senador": "299", "deputado_federal": "299"},
}

# Cargo codes used by TSE API
CARGO_CODES = {
    "presidente": 1,
    "governador": 3,
    "senador": 5,
    "deputado_federal": 6,
    "deputado_estadual": 7,
    "prefeito": 11,
    "vereador": 13,
}


def _map_cargo_to_tse(cargo_atual: str) -> list[tuple[str, int]]:
    """Map our cargo_atual to TSE cargo names and codes."""
    if cargo_atual == "deputado":
        return [("deputado_federal", CARGO_CODES["deputado_federal"])]
    if cargo_atual == "senador":
        return [("senador", CARGO_CODES["senador"])]
    return []


async def fetch_candidato_financiamento(
    ano: int, eleicao_id: str, cargo_code: int, candidato_id: str
) -> dict | None:
    """Fetch campaign finance data for a candidate from TSE DivulgaCandContas API."""
    url = (
        f"{settings.TSE_API_BASE_URL}/prestador/consulta"
        f"/{eleicao_id}/{ano}/-1/{cargo_code}/90/90/{candidato_id}"
    )

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        if response.status_code == 404:
            return None
        response.raise_for_status()
        return response.json()


async def fetch_candidatos_lista(
    ano: int, eleicao_id: str, cargo_code: int, uf: str = "-1"
) -> list[dict]:
    """List candidates for a given election/position to find id_candidato."""
    # municipio=-1 means national/state level
    url = (
        f"{settings.TSE_API_BASE_URL}/candidatura/listar"
        f"/{ano}/{uf}/{eleicao_id}/{cargo_code}/candidatos"
    )

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        if response.status_code == 404:
            return []
        response.raise_for_status()
        data = response.json()
        return data.get("candidatos", [])


async def buscar_candidato_por_nome(
    ano: int, eleicao_id: str, cargo_code: int, nome: str, uf: str = "-1"
) -> dict | None:
    """Search candidate list by name to find their TSE candidato ID."""
    candidatos = await fetch_candidatos_lista(ano, eleicao_id, cargo_code, uf)
    nome_upper = nome.strip().upper()

    for c in candidatos:
        nome_urna = (c.get("nomeUrna") or "").upper()
        nome_completo = (c.get("nomeCompleto") or "").upper()
        if nome_upper in nome_urna or nome_upper in nome_completo or nome_urna in nome_upper:
            return c

    return None


def parse_financiamento(raw: dict, politico_id: int, ano: int, cargo: str) -> dict:
    """Parse TSE prestacao de contas response into our model fields."""
    pc = raw.get("dadosConsolidados", raw)

    return {
        "politico_id": politico_id,
        "ano_eleicao": ano,
        "cargo_disputado": cargo,
        "numero_candidato": raw.get("numeroCandidato"),
        "total_receitas": float(pc.get("totalRecebido", 0) or 0),
        "total_despesas": float(pc.get("totalDespesas", 0) or 0),
        "doacoes_pf": float(pc.get("totalRecebidoPF", 0) or 0),
        "doacoes_pj": float(pc.get("totalRecebidoPJ", 0) or 0),
        "fundo_partidario": float(pc.get("totalRecebidoFP", 0) or 0),
        "fundo_eleitoral": float(pc.get("totalRecebidoFEFC", 0) or 0),
        "limite_gastos": float(pc.get("limiteDeGastos", 0) or 0) or None,
        "divida_campanha": float(pc.get("totalDivida", 0) or 0),
        "bens_declarados": float(pc.get("totalBens", 0) or 0) or None,
        "situacao_candidatura": raw.get("descricaoSituacao"),
        "fonte_url": (
            f"https://divulgacandcontas.tse.jus.br/divulga/#/"
            f"candidato/{ano}/{raw.get('id', '')}"
        ),
    }


async def _sync_financiamento(anos: list[int] | None = None) -> int:
    """Sync campaign finance data from TSE for all politicians with id_externo_tse."""
    from app.core.database import async_session
    from app.models.financiamento import FinanciamentoCampanha
    from app.models.politico import Politico

    if anos is None:
        anos = [2022, 2018]

    logger.info("Starting financiamento sync for anos: %s", anos)

    async with async_session() as db:
        result = await db.execute(
            select(
                Politico.id,
                Politico.nome,
                Politico.cargo_atual,
                Politico.estado,
                Politico.id_externo_tse,
            ).where(
                Politico.cargo_atual.in_(["deputado", "senador"]),
            )
        )
        politicos = result.all()

    logger.info("Found %d politicos to sync financiamento", len(politicos))
    count = 0

    async with async_session() as db:
        # Load existing records to avoid duplicates
        existing_result = await db.execute(
            select(
                FinanciamentoCampanha.politico_id,
                FinanciamentoCampanha.ano_eleicao,
            )
        )
        existing = {(r[0], r[1]) for r in existing_result.all()}

        for politico_id, nome, cargo_atual, estado, id_tse in politicos:
            cargo_mappings = _map_cargo_to_tse(cargo_atual)

            for ano in anos:
                for cargo_name, cargo_code in cargo_mappings:
                    if (politico_id, ano) in existing:
                        continue

                    eleicao_codes = ELEICAO_CODES.get(ano, {})
                    eleicao_id = eleicao_codes.get(cargo_name)
                    if not eleicao_id:
                        continue

                    try:
                        # If we have a TSE id, try direct lookup
                        if id_tse:
                            raw = await fetch_candidato_financiamento(
                                ano, eleicao_id, cargo_code, id_tse
                            )
                        else:
                            # Search by name
                            uf = estado or "-1"
                            candidato = await buscar_candidato_por_nome(
                                ano, eleicao_id, cargo_code, nome, uf
                            )
                            if not candidato:
                                continue
                            cand_id = candidato.get("id")
                            if not cand_id:
                                continue
                            raw = await fetch_candidato_financiamento(
                                ano, eleicao_id, cargo_code, str(cand_id)
                            )

                        if not raw:
                            continue

                        parsed = parse_financiamento(raw, politico_id, ano, cargo_name)
                        db.add(FinanciamentoCampanha(**parsed))
                        existing.add((politico_id, ano))
                        count += 1
                        logger.info(
                            "Added financiamento: %s (%s, %d)", nome, cargo_name, ano
                        )

                    except httpx.HTTPError as e:
                        logger.warning(
                            "Failed to fetch financiamento for %s (%d): %s",
                            nome, ano, e,
                        )
                        continue

                    # Rate limit: ~30 req/60s
                    await asyncio.sleep(2.0)

        await db.commit()

    logger.info("Financiamento sync complete: %d new records", count)
    return count


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_financiamento(self):
            """Sync campaign finance data from TSE."""
            try:
                asyncio.run(_sync_financiamento())
            except Exception as exc:
                logger.error("Failed to sync financiamento: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
