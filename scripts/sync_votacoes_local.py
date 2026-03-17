"""
Sync votacoes directly to PostgreSQL from local machine.
No Railway timeout limits - runs as long as needed.
"""
import asyncio
import httpx
import asyncpg
import time
from datetime import date, timedelta

# Direct DB connection (Railway PostgreSQL)
DB_URL = "postgresql://postgres:ovxSFCqMuLAmNmGJBRGKwXvdDXODUbOC@mainline.proxy.rlwy.net:31343/railway"
CAMARA_API = "https://dadosabertos.camara.leg.br/api/v2"

# Date range to sync
START = date(2025, 7, 8)
END = date(2026, 3, 16)
CHUNK_DAYS = 7


async def fetch_votacoes(client: httpx.AsyncClient, data_inicio: str, data_fim: str) -> list[dict]:
    """Fetch votacoes from Camara API with pagination."""
    params = {
        "dataInicio": data_inicio,
        "dataFim": data_fim,
        "itens": 100,
        "pagina": 1,
        "ordem": "DESC",
        "ordenarPor": "dataHoraRegistro",
    }
    all_votacoes = []
    while True:
        resp = await client.get(f"{CAMARA_API}/votacoes", params=params)
        resp.raise_for_status()
        data = resp.json()
        all_votacoes.extend(data["dados"])
        links = {link["rel"]: link["href"] for link in data.get("links", [])}
        if "next" not in links:
            break
        params["pagina"] += 1
    return all_votacoes


async def fetch_votos(client: httpx.AsyncClient, votacao_id: str) -> list[dict]:
    """Fetch individual votes for a votacao."""
    resp = await client.get(f"{CAMARA_API}/votacoes/{votacao_id}/votos")
    resp.raise_for_status()
    return resp.json().get("dados", [])


async def sync_chunk(pool: asyncpg.Pool, client: httpx.AsyncClient, data_inicio: str, data_fim: str) -> int:
    """Sync a single date range chunk."""
    # Fetch votacoes from API
    try:
        raw_votacoes = await fetch_votacoes(client, data_inicio, data_fim)
    except httpx.HTTPError as e:
        print(f"  API error fetching votacoes: {e}")
        return 0

    if not raw_votacoes:
        return 0

    # Get politico map
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT id, id_externo_camara FROM politicos WHERE id_externo_camara IS NOT NULL")
        politico_map = {row["id_externo_camara"]: row["id"] for row in rows}

    count = 0
    for raw in raw_votacoes:
        # Parse votacao
        proposicao_id = str(raw["proposicao"]["id"]) if raw.get("proposicao") and raw["proposicao"].get("id") else None
        data_str = raw.get("data", "")
        if not data_str:
            continue
        votacao_date = date.fromisoformat(data_str.split("T")[0])
        descricao = raw.get("descricao")
        resultado = str(raw["aprovacao"]) if raw.get("aprovacao") is not None else None
        votacao_ext_id = str(raw.get("id", ""))

        async with pool.acquire() as conn:
            # Check if votacao exists
            existing = await conn.fetchrow(
                "SELECT id FROM votacoes WHERE descricao = $1 AND data = $2 AND casa = $3",
                descricao, votacao_date, "camara"
            )

            if existing:
                votacao_id = existing["id"]
            else:
                votacao_id = await conn.fetchval(
                    "INSERT INTO votacoes (proposicao_id, data, descricao, resultado, casa) VALUES ($1, $2, $3, $4, $5) RETURNING id",
                    proposicao_id, votacao_date, descricao, resultado, "camara"
                )

            # Fetch individual votes
            try:
                votos = await fetch_votos(client, votacao_ext_id)
            except httpx.HTTPError:
                continue

            for voto_raw in votos:
                dep = voto_raw.get("deputado_", {})
                id_externo = str(dep.get("id", ""))
                tipo_voto = voto_raw.get("tipoVoto", "").lower()

                politico_id = politico_map.get(id_externo)
                if politico_id and tipo_voto:
                    exists = await conn.fetchrow(
                        "SELECT id FROM votos_politicos WHERE politico_id = $1 AND votacao_id = $2",
                        politico_id, votacao_id
                    )
                    if not exists:
                        await conn.execute(
                            "INSERT INTO votos_politicos (politico_id, votacao_id, voto) VALUES ($1, $2, $3)",
                            politico_id, votacao_id, tipo_voto
                        )

        count += 1

    return count


async def main():
    pool = await asyncpg.create_pool(DB_URL, min_size=2, max_size=5)
    client = httpx.AsyncClient(timeout=30.0)

    current = START
    total = 0
    failed = []

    while current < END:
        chunk_end = min(current + timedelta(days=CHUNK_DAYS), END)
        print(f"Syncing {current.isoformat()} to {chunk_end.isoformat()}...", end=" ", flush=True)

        try:
            count = await sync_chunk(pool, client, current.isoformat(), chunk_end.isoformat())
            print(f"OK - {count} votacoes")
            total += count
        except Exception as e:
            print(f"FAILED - {e}")
            failed.append(f"{current.isoformat()} to {chunk_end.isoformat()}")

        current = chunk_end + timedelta(days=1)
        await asyncio.sleep(1)

    await client.aclose()
    await pool.close()

    print(f"\nDone! Total: {total} votacoes synced")
    if failed:
        print("Failed ranges:")
        for r in failed:
            print(f"  - {r}")


if __name__ == "__main__":
    asyncio.run(main())
