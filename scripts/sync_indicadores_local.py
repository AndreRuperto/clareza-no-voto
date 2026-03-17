"""
Sync indicadores socioeconomicos (IBGE) directly to PostgreSQL from local machine.
Fetches PIB per capita, População estimada, and IDEB indicators per UF.
"""
import asyncio
import httpx
import asyncpg

DB_URL = "postgresql://postgres:ovxSFCqMuLAmNmGJBRGKwXvdDXODUbOC@mainline.proxy.rlwy.net:31343/railway"
IBGE_BASE_URL = "https://servicodados.ibge.gov.br/api/v3"

INDICATORS = [
    {"nome": "PIB per capita", "agregado": 5938, "variavel": 37, "nivel": "N3", "fonte": "IBGE - Contas Regionais"},
    {"nome": "População estimada", "agregado": 6579, "variavel": 9324, "nivel": "N3", "fonte": "IBGE - Estimativas de População"},
    {"nome": "IDEB - Anos Iniciais", "agregado": 5803, "variavel": 10267, "nivel": "N3", "fonte": "INEP/IDEB"},
    {"nome": "IDEB - Anos Finais", "agregado": 5803, "variavel": 10268, "nivel": "N3", "fonte": "INEP/IDEB"},
]

UF_CODES = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA",
    "16": "AP", "17": "TO", "21": "MA", "22": "PI", "23": "CE",
    "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE",
    "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP",
    "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT",
    "52": "GO", "53": "DF",
}


async def fetch_ibge_indicator(client: httpx.AsyncClient, agregado: int, variavel: int, nivel: str) -> list[dict]:
    """Fetch indicator data from IBGE. Returns list of {localidade_id, periodo, valor}."""
    url = f"{IBGE_BASE_URL}/agregados/{agregado}/periodos/last%205/variaveis/{variavel}"
    params = {"localidades": nivel}

    resp = await client.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()

    results = []
    for var_data in data:
        for resultado in var_data.get("resultados", []):
            for serie in resultado.get("series", []):
                localidade = serie.get("localidade", {})
                loc_id = localidade.get("id", "")

                for periodo, valor_str in serie.get("serie", {}).items():
                    if valor_str and valor_str != "...":
                        try:
                            valor = float(valor_str)
                        except ValueError:
                            continue
                        results.append({
                            "localidade_id": loc_id,
                            "periodo": periodo,
                            "valor": valor,
                        })

    return results


async def main():
    pool = await asyncpg.create_pool(DB_URL, min_size=2, max_size=5)
    client = httpx.AsyncClient(timeout=60.0)

    # Load existing indicators
    async with pool.acquire() as conn:
        existing_rows = await conn.fetch(
            "SELECT nome, ano, uf FROM indicadores_impacto"
        )
        existing_keys = {(row["nome"], row["ano"], row["uf"]) for row in existing_rows}

    print(f"Syncing indicadores from IBGE ({len(existing_keys)} existing records)...")

    total = 0
    for indicator in INDICATORS:
        nome = indicator["nome"]
        fonte = indicator["fonte"]
        print(f"\n  Fetching {nome}...", end=" ", flush=True)

        try:
            results = await fetch_ibge_indicator(client, indicator["agregado"], indicator["variavel"], indicator["nivel"])
        except httpx.HTTPError as e:
            print(f"FAILED - {e}")
            continue

        print(f"OK - {len(results)} data points")

        count = 0
        async with pool.acquire() as conn:
            for item in results:
                try:
                    ano = int(item["periodo"])
                except ValueError:
                    continue

                loc_id = item["localidade_id"]
                uf = UF_CODES.get(loc_id[:2]) if len(loc_id) >= 2 else None
                if not uf:
                    continue

                key = (nome, ano, uf)
                if key in existing_keys:
                    continue

                await conn.execute(
                    """INSERT INTO indicadores_impacto (nome, valor, ano, uf, fonte)
                       VALUES ($1, $2, $3, $4, $5)""",
                    nome, item["valor"], ano, uf, fonte,
                )
                existing_keys.add(key)
                count += 1

        total += count
        print(f"    Added {count} new records for {nome}")

    await client.aclose()
    await pool.close()
    print(f"\nDone! Total: {total} new indicator records")


if __name__ == "__main__":
    asyncio.run(main())
