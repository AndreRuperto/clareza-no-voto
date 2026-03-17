"""
Sync deputados directly to PostgreSQL from local machine.
Fetches current legislature (57) and historical (56, 55).
"""
import asyncio
import httpx
import asyncpg

DB_URL = "postgresql://postgres:ovxSFCqMuLAmNmGJBRGKwXvdDXODUbOC@mainline.proxy.rlwy.net:31343/railway"
CAMARA_API = "https://dadosabertos.camara.leg.br/api/v2"

CURRENT_LEG = 57
HISTORICAL_LEGS = [56, 55]


def parse_deputado(raw: dict) -> dict:
    return {
        "nome": raw["nome"],
        "partido": raw.get("siglaPartido"),
        "estado": raw.get("siglaUf"),
        "foto_url": raw.get("urlFoto"),
        "cargo_atual": "deputado",
        "id_externo_camara": str(raw["id"]),
        "legislatura": raw.get("idLegislatura"),
    }


async def fetch_deputados(client: httpx.AsyncClient, legislatura: int) -> list[dict]:
    """Fetch all deputados from a given legislature with pagination."""
    params = {"itens": 100, "pagina": 1, "ordem": "ASC", "ordenarPor": "nome", "idLegislatura": legislatura}
    all_deputados = []

    while True:
        resp = await client.get(f"{CAMARA_API}/deputados", params=params)
        resp.raise_for_status()
        data = resp.json()
        all_deputados.extend(parse_deputado(d) for d in data["dados"])

        links = {link["rel"]: link["href"] for link in data.get("links", [])}
        if "next" not in links:
            break
        params["pagina"] += 1

    return all_deputados


async def main():
    pool = await asyncpg.create_pool(DB_URL, min_size=2, max_size=5)
    client = httpx.AsyncClient(timeout=30.0)

    # --- Sync current legislature ---
    print(f"Fetching deputados from legislature {CURRENT_LEG}...")
    current_deps = await fetch_deputados(client, CURRENT_LEG)
    print(f"  Fetched {len(current_deps)} deputados")

    current_ids = set()
    async with pool.acquire() as conn:
        for dep in current_deps:
            ext_id = dep["id_externo_camara"]
            current_ids.add(ext_id)

            existing = await conn.fetchrow(
                "SELECT id FROM politicos WHERE id_externo_camara = $1", ext_id
            )
            if existing:
                await conn.execute(
                    """UPDATE politicos SET nome=$1, partido=$2, estado=$3, foto_url=$4,
                       cargo_atual=$5, legislatura=$6 WHERE id_externo_camara=$7""",
                    dep["nome"], dep["partido"], dep["estado"], dep["foto_url"],
                    dep["cargo_atual"], dep["legislatura"], ext_id,
                )
            else:
                await conn.execute(
                    """INSERT INTO politicos (nome, partido, estado, foto_url, cargo_atual, id_externo_camara, legislatura)
                       VALUES ($1, $2, $3, $4, $5, $6, $7)""",
                    dep["nome"], dep["partido"], dep["estado"], dep["foto_url"],
                    dep["cargo_atual"], ext_id, dep["legislatura"],
                )

    print(f"  Synced {len(current_deps)} current deputados")

    # --- Sync historical legislatures ---
    for leg in HISTORICAL_LEGS:
        print(f"Fetching deputados from legislature {leg}...")
        try:
            hist_deps = await fetch_deputados(client, leg)
        except httpx.HTTPError as e:
            print(f"  FAILED to fetch legislature {leg}: {e}")
            continue

        # Deduplicate (API returns multiple entries per deputy for party changes)
        seen: dict[str, dict] = {}
        for dep in hist_deps:
            ext_id = dep["id_externo_camara"]
            if ext_id not in seen:
                seen[ext_id] = dep

        new_count = 0
        async with pool.acquire() as conn:
            for ext_id, dep in seen.items():
                if ext_id in current_ids:
                    continue  # Already synced as current deputy

                existing = await conn.fetchrow(
                    "SELECT id FROM politicos WHERE id_externo_camara = $1", ext_id
                )
                if existing:
                    continue  # Already in DB

                dep["cargo_atual"] = "ex-deputado"
                await conn.execute(
                    """INSERT INTO politicos (nome, partido, estado, foto_url, cargo_atual, id_externo_camara, legislatura)
                       VALUES ($1, $2, $3, $4, $5, $6, $7)""",
                    dep["nome"], dep["partido"], dep["estado"], dep["foto_url"],
                    dep["cargo_atual"], ext_id, dep["legislatura"],
                )
                new_count += 1

        print(f"  Legislature {leg}: added {new_count} historical deputados (from {len(seen)} unique)")

    await client.aclose()
    await pool.close()
    print("\nDone!")


if __name__ == "__main__":
    asyncio.run(main())
