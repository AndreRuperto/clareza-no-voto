import asyncio
import logging
from datetime import date

import httpx
from sqlalchemy import select

logger = logging.getLogger(__name__)

# IBGE Agregados API v3
# Reference: https://servicodados.ibge.gov.br/api/docs/agregados
IBGE_BASE_URL = "https://servicodados.ibge.gov.br/api/v3"

# Indicators we sync, mapped to IBGE aggregation table IDs and variable IDs
# Format: (name, agregado_id, variavel_id, localidade_nivel)
# N3 = UF level, N1 = Brazil level
IBGE_INDICATORS = [
    # PIB per capita by UF
    {
        "nome": "PIB per capita",
        "agregado": 5938,
        "variavel": 37,
        "nivel": "N3",
        "fonte": "IBGE - Contas Regionais",
    },
    # População estimada by UF
    {
        "nome": "População estimada",
        "agregado": 6579,
        "variavel": 9324,
        "nivel": "N3",
        "fonte": "IBGE - Estimativas de População",
    },
]

# IDEB from INEP (via IBGE sidra)
# IDEB is not directly on IBGE API, so we use a curated set
IDEB_INDICATORS = [
    {
        "nome": "IDEB - Anos Iniciais",
        "agregado": 5803,
        "variavel": 10267,
        "nivel": "N3",
        "fonte": "INEP/IDEB",
    },
    {
        "nome": "IDEB - Anos Finais",
        "agregado": 5803,
        "variavel": 10268,
        "nivel": "N3",
        "fonte": "INEP/IDEB",
    },
]

# UF code -> sigla mapping (IBGE codes)
UF_CODES = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA",
    "16": "AP", "17": "TO", "21": "MA", "22": "PI", "23": "CE",
    "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE",
    "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP",
    "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT",
    "52": "GO", "53": "DF",
}


async def fetch_ibge_indicator(
    agregado: int,
    variavel: int,
    nivel: str,
    periodos: str = "last",
) -> list[dict]:
    """Fetch indicator data from IBGE Agregados API.

    Returns list of {localidade_id, localidade_nome, periodo, valor}.
    """
    # URL pattern: /agregados/{id}/periodos/{p}/variaveis/{v}?localidades={nivel}
    url = f"{IBGE_BASE_URL}/agregados/{agregado}/periodos/{periodos}/variaveis/{variavel}"
    params = {f"localidades": nivel}

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(url, params=params)
        response.raise_for_status()
        data = response.json()

    results = []
    # Response is a list with one entry per variable
    for var_data in data:
        resultados = var_data.get("resultados", [])
        for resultado in resultados:
            series = resultado.get("series", [])
            for serie in series:
                localidade = serie.get("localidade", {})
                loc_id = localidade.get("id", "")
                loc_nome = localidade.get("nome", "")

                for periodo, valor_str in serie.get("serie", {}).items():
                    if valor_str and valor_str != "...":
                        try:
                            valor = float(valor_str)
                        except ValueError:
                            continue
                        results.append({
                            "localidade_id": loc_id,
                            "localidade_nome": loc_nome,
                            "periodo": periodo,
                            "valor": valor,
                        })

    return results


async def _sync_indicadores_ibge() -> int:
    """Sync socioeconomic indicators from IBGE for all UFs."""
    from app.core.database import async_session
    from app.models.indicador import IndicadorImpacto

    logger.info("Starting indicadores sync from IBGE")

    all_indicators = IBGE_INDICATORS + IDEB_INDICATORS
    count = 0

    async with async_session() as db:
        # Load existing indicators to avoid duplicates
        existing_result = await db.execute(
            select(IndicadorImpacto.nome, IndicadorImpacto.ano, IndicadorImpacto.uf)
        )
        existing_keys = {(row.nome, row.ano, row.uf) for row in existing_result.all()}

        for indicator in all_indicators:
            nome = indicator["nome"]
            fonte = indicator["fonte"]

            try:
                # Fetch last 5 periods
                results = await fetch_ibge_indicator(
                    agregado=indicator["agregado"],
                    variavel=indicator["variavel"],
                    nivel=indicator["nivel"],
                    periodos="last%205",  # URL encoded "last 5"
                )
            except httpx.HTTPError as e:
                logger.warning("Failed to fetch %s: %s", nome, e)
                continue

            logger.info("Fetched %d data points for %s", len(results), nome)

            for item in results:
                try:
                    ano = int(item["periodo"])
                except ValueError:
                    continue

                # Map IBGE localidade code to UF sigla
                loc_id = item["localidade_id"]
                uf = UF_CODES.get(loc_id[:2]) if len(loc_id) >= 2 else None

                if not uf:
                    continue

                key = (nome, ano, uf)
                if key in existing_keys:
                    continue

                db.add(IndicadorImpacto(
                    nome=nome,
                    valor=item["valor"],
                    ano=ano,
                    uf=uf,
                    fonte=fonte,
                ))
                existing_keys.add(key)
                count += 1

        await db.commit()

    logger.info("Indicadores sync complete: %d new records", count)
    return count


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_indicadores_ibge(self):
            """Sync socioeconomic indicators from IBGE."""
            try:
                asyncio.run(_sync_indicadores_ibge())
            except Exception as exc:
                logger.error("Failed to sync indicadores: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
