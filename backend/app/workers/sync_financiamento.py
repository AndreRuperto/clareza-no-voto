import asyncio
import logging
import re

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)

# TSE full election IDs by year (ordinary elections)
ELEICAO_CODES = {
    2022: {"deputado_federal": "2040602022", "senador": "2040602022"},
    2018: {"deputado_federal": "2022802018", "senador": "2022802018"},
}

CARGO_CODES = {
    "deputado_federal": 6,
    "senador": 5,
}


def _normalize(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip().upper())


def _map_cargo(cargo_atual: str) -> str | None:
    if cargo_atual == "deputado":
        return "deputado_federal"
    if cargo_atual == "senador":
        return "senador"
    return None


async def _fetch_candidatos_uf(
    client: httpx.AsyncClient, ano: int, eleicao_id: str, cargo_code: int, uf: str
) -> list[dict]:
    """Fetch candidate list for a UF. Returns list of candidate summaries."""
    url = (
        f"{settings.TSE_API_BASE_URL}/candidatura/listar"
        f"/{ano}/{uf}/{eleicao_id}/{cargo_code}/candidatos"
    )
    response = await client.get(url)
    if response.status_code == 404:
        return []
    response.raise_for_status()
    return response.json().get("candidatos", [])


async def _fetch_candidato_detail(
    client: httpx.AsyncClient, ano: int, uf: str, eleicao_id: str, candidato_id: str
) -> dict | None:
    """Fetch full candidate details including financial data."""
    url = (
        f"{settings.TSE_API_BASE_URL}/candidatura/buscar"
        f"/{ano}/{uf}/{eleicao_id}/candidato/{candidato_id}"
    )
    response = await client.get(url)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    text = response.text
    if not text:
        return None
    return response.json()


def _match_nome(nome_db: str, candidatos: list[dict]) -> dict | None:
    """Somente correspondência exata e inequívoca; nunca associar finanças por nome parcial."""
    nome = _normalize(nome_db)
    matches = [
        c for c in candidatos
        if nome in {_normalize(c.get("nomeUrna") or ""), _normalize(c.get("nomeCompleto") or "")}
    ]
    return matches[0] if len(matches) == 1 else None


def _numero_oficial(value) -> float | None:
    """Não converter campo ausente em zero."""
    if value is None or value == "":
        return None
    try:
        if isinstance(value, str):
            value = value.replace("R$", "").strip().replace(".", "").replace(",", ".")
        return float(value)
    except (ValueError, TypeError):
        return None


def _parse_detail(detail: dict, politico_id: int, ano: int, cargo: str) -> dict:
    """Os campos gastoCampanha/1T do TSE NÃO são receitas/despesas executadas.

    Eles identificam limites de campanha; somar financiamento só quando a API
    fornecer os respectivos totais explicitamente.
    """
    return {
        "politico_id": politico_id,
        "ano_eleicao": ano,
        "cargo_disputado": cargo,
        "numero_candidato": str(detail.get("numero") or ""),
        "total_receitas": _numero_oficial(detail.get("totalReceitas")),
        "total_despesas": _numero_oficial(detail.get("totalDespesas")),
        "doacoes_pf": None, "doacoes_pj": None,
        "fundo_partidario": None, "fundo_eleitoral": None,
        "limite_gastos": _numero_oficial(detail.get("gastoCampanha")),
        "divida_campanha": None,
        "bens_declarados": _numero_oficial(detail.get("totalDeBens")),
        "situacao_candidatura": detail.get("descricaoSituacao"),
        "fonte_url": (
            f"https://divulgacandcontas.tse.jus.br/divulga/#/"
            f"candidato/{ano}/{detail.get('id', '')}"
        ),
    }


async def _sync_financiamento(anos: list[int] | None = None) -> int:
    """Sync campaign finance from TSE candidate profiles."""
    from app.core.database import async_session
    from app.models.financiamento import FinanciamentoCampanha
    from app.models.politico import Politico

    if anos is None:
        anos = [2022, 2018]

    logger.info("Starting financiamento sync for anos: %s", anos)

    async with async_session() as db:
        result = await db.execute(
            select(
                Politico.id, Politico.nome, Politico.cargo_atual, Politico.estado,
            ).where(Politico.cargo_atual.in_(["deputado", "senador"]))
        )
        politicos = result.all()

    logger.info("Found %d politicos to sync financiamento", len(politicos))

    async with async_session() as db:
        existing_result = await db.execute(
            select(FinanciamentoCampanha.politico_id, FinanciamentoCampanha.ano_eleicao)
        )
        existing = {(r[0], r[1]) for r in existing_result.all()}

        # Cache: (ano, cargo, uf) -> candidate list
        _cache: dict[tuple, list[dict]] = {}
        count = 0

        async with httpx.AsyncClient(timeout=30.0) as client:
            for politico_id, nome, cargo_atual, estado in politicos:
                cargo_name = _map_cargo(cargo_atual)
                if not cargo_name:
                    continue

                cargo_code = CARGO_CODES[cargo_name]
                uf = estado or "BR"

                for ano in anos:
                    if (politico_id, ano) in existing:
                        continue

                    eleicao_id = ELEICAO_CODES.get(ano, {}).get(cargo_name)
                    if not eleicao_id:
                        continue

                    cache_key = (ano, cargo_name, uf)
                    try:
                        if cache_key not in _cache:
                            candidatos = await _fetch_candidatos_uf(
                                client, ano, eleicao_id, cargo_code, uf
                            )
                            _cache[cache_key] = candidatos
                            await asyncio.sleep(1.0)
                        else:
                            candidatos = _cache[cache_key]

                        match = _match_nome(nome, candidatos)
                        if not match:
                            continue

                        cand_id = match.get("id")
                        if not cand_id:
                            continue

                        detail = await _fetch_candidato_detail(
                            client, ano, uf, eleicao_id, str(cand_id)
                        )
                        await asyncio.sleep(1.0)

                        if not detail:
                            continue

                        parsed = _parse_detail(detail, politico_id, ano, cargo_name)
                        db.add(FinanciamentoCampanha(**parsed))
                        existing.add((politico_id, ano))
                        count += 1
                        logger.info("Added financiamento: %s (%s, %d)", nome, cargo_name, ano)

                    except httpx.HTTPError as e:
                        logger.warning("Failed financiamento for %s (%d): %s", nome, ano, e)
                        continue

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
