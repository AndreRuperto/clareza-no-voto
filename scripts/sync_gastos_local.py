"""
Sync gastos (CEAP expenses) directly to PostgreSQL from local machine.
Fetches expenses for all deputados for the current year.
"""
import os
import asyncio
import httpx
import asyncpg
from datetime import date

DB_URL = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://", 1)
CAMARA_API = "https://dadosabertos.camara.leg.br/api/v2"

CURRENT_YEAR = date.today().year


async def fetch_gastos_deputado(client: httpx.AsyncClient, id_externo: str, ano: int) -> list[dict]:
    """Fetch expenses for a single deputy with pagination."""
    url = f"{CAMARA_API}/deputados/{id_externo}/despesas"
    params = {"ano": ano, "itens": 100, "pagina": 1, "ordem": "DESC", "ordenarPor": "dataDocumento"}
    all_gastos = []

    while True:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()
        all_gastos.extend(data["dados"])

        links = {link["rel"]: link["href"] for link in data.get("links", [])}
        if "next" not in links:
            break
        params["pagina"] += 1

    return all_gastos


async def main():
    pool = await asyncpg.create_pool(DB_URL, min_size=2, max_size=5)
    client = httpx.AsyncClient(timeout=30.0)

    # Get all current deputados
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, id_externo_camara FROM politicos WHERE cargo_atual = 'deputado' AND id_externo_camara IS NOT NULL ORDER BY id"
        )

    print(f"Syncing gastos for {len(rows)} deputados (year {CURRENT_YEAR})...")

    total_gastos = 0
    failed = []

    for i, row in enumerate(rows):
        politico_id = row["id"]
        id_externo = row["id_externo_camara"]

        try:
            raw_gastos = await fetch_gastos_deputado(client, id_externo, CURRENT_YEAR)
        except httpx.HTTPError as e:
            print(f"  [{i+1}/{len(rows)}] {id_externo} - FAILED: {e}")
            failed.append(id_externo)
            continue

        count = 0
        async with pool.acquire() as conn:
            for raw in raw_gastos:
                data_str = raw.get("dataDocumento")
                # valorLiquido vem com o sinal trocado em muitas despesas da Câmara; documento - glosa é o valor certo
                valor = round(float(raw.get("valorDocumento") or 0) - float(raw.get("valorGlosa") or 0), 2) if raw.get("valorDocumento") is not None else float(raw.get("valorLiquido") or 0)
                if not data_str or not valor:
                    continue

                try:
                    gasto_date = date.fromisoformat(data_str.split("T")[0])
                except ValueError:
                    continue

                await conn.execute(
                    """INSERT INTO gastos (politico_id, data, valor, categoria, fornecedor, cnpj_fornecedor, documento_url)
                       VALUES ($1, $2, $3, $4, $5, $6, $7)""",
                    politico_id, gasto_date, valor,
                    raw.get("tipoDespesa"), raw.get("nomeFornecedor"),
                    raw.get("cnpjCpfFornecedor"), raw.get("urlDocumento"),
                )
                count += 1

        total_gastos += count
        if (i + 1) % 10 == 0 or count > 0:
            print(f"  [{i+1}/{len(rows)}] {id_externo} - {count} gastos")

        await asyncio.sleep(0.5)  # Rate limiting

    await client.aclose()
    await pool.close()

    print(f"\nDone! Total: {total_gastos} gastos synced")
    if failed:
        print(f"Failed ({len(failed)}): {', '.join(failed)}")


if __name__ == "__main__":
    asyncio.run(main())
