"""
Sync votacoes directly to PostgreSQL from local machine.
No Railway timeout limits - runs as long as needed.
"""
import os
import asyncio
import httpx
import asyncpg
import time
from datetime import date, timedelta

# Direct DB connection (Railway PostgreSQL)
DB_URL = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://", 1)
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
        raise  # o main põe o intervalo em "Failed ranges"; devolver 0 dizia "OK - 0"

    if not raw_votacoes:
        return 0

    # Get politico map
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT id, id_externo_camara FROM politicos WHERE id_externo_camara IS NOT NULL")
        politico_map = {row["id_externo_camara"]: row["id"] for row in rows}

    count = 0
    sem_votos: list[str] = []
    for raw in raw_votacoes:
        # Parse votacao
        proposicao_id = str(raw["proposicao"]["id"]) if raw.get("proposicao") and raw["proposicao"].get("id") else None
        data_str = raw.get("data", "")
        if not data_str:
            continue
        votacao_date = date.fromisoformat(data_str.split("T")[0])
        descricao = raw.get("descricao")
        resultado = str(raw["aprovacao"]) if raw.get("aprovacao") is not None else None
        if not raw.get("id"):
            continue
        votacao_ext_id = str(raw["id"])

        async with pool.acquire() as conn:
            # A votação é identificada pelo id da Câmara: no mesmo dia há votações distintas com a mesma descrição
            existing = await conn.fetchrow("SELECT id FROM votacoes WHERE id_externo = $1", votacao_ext_id)
            if not existing:
                # Linha antiga, gravada antes de existir id_externo: adota pela descrição uma vez, como o job
                existing = await conn.fetchrow(
                    "SELECT id FROM votacoes WHERE id_externo IS NULL AND descricao IS NOT DISTINCT FROM $1"
                    " AND data = $2 AND casa = $3 ORDER BY id LIMIT 1",
                    descricao, votacao_date, "camara"
                )
                if existing:
                    await conn.execute("UPDATE votacoes SET id_externo = $1 WHERE id = $2",
                                       votacao_ext_id, existing["id"])

            if existing:
                votacao_id = existing["id"]
            else:
                votacao_id = await conn.fetchval(
                    "INSERT INTO votacoes (id_externo, proposicao_id, data, descricao, resultado, casa)"
                    " VALUES ($1, $2, $3, $4, $5, $6)"
                    " ON CONFLICT (id_externo) DO UPDATE SET id_externo = EXCLUDED.id_externo RETURNING id",
                    votacao_ext_id, proposicao_id, votacao_date, descricao, resultado, "camara"
                )

            # Fetch individual votes
            try:
                votos = await fetch_votos(client, votacao_ext_id)
            except httpx.HTTPError as e:
                print(f"  Votos da votação {votacao_ext_id} não baixados: {e}")
                sem_votos.append(votacao_ext_id)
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

    if sem_votos:
        # As outras votações do bloco já foram gravadas; o erro põe o intervalo em "Failed ranges"
        # para rodar de novo (a votação já existe e só os votos que faltam entram)
        raise RuntimeError(f"{count} votações gravadas, mas sem votos: {', '.join(sem_votos)}")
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
