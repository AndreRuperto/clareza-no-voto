"""
Sync senadores directly to PostgreSQL from local machine.
Fetches current senators from Senado API.
"""
import asyncio
import httpx
import asyncpg

DB_URL = "postgresql://postgres:ovxSFCqMuLAmNmGJBRGKwXvdDXODUbOC@mainline.proxy.rlwy.net:31343/railway"
SENADO_API = "https://legis.senado.leg.br/dadosabertos"


def parse_senador(raw: dict) -> dict:
    identificacao = raw.get("IdentificacaoParlamentar", {})
    return {
        "nome": identificacao.get("NomeParlamentar", identificacao.get("NomeCompletoParlamentar", "")),
        "partido": identificacao.get("SiglaPartidoParlamentar"),
        "estado": identificacao.get("UfParlamentar"),
        "foto_url": identificacao.get("UrlFotoParlamentar"),
        "cargo_atual": "senador",
        "id_externo_senado": str(identificacao.get("CodigoParlamentar", "")),
    }


async def fetch_senadores(client: httpx.AsyncClient) -> list[dict]:
    """Fetch all current senators."""
    resp = await client.get(f"{SENADO_API}/senador/lista/atual.json")
    resp.raise_for_status()
    data = resp.json()

    parlamentares = (
        data.get("ListaParlamentarEmExercicio", {})
        .get("Parlamentares", {})
        .get("Parlamentar", [])
    )
    return [parse_senador(p) for p in parlamentares]


async def main():
    pool = await asyncpg.create_pool(DB_URL, min_size=2, max_size=5)
    client = httpx.AsyncClient(timeout=30.0)

    print("Fetching senadores from Senado API...")
    senadores = await fetch_senadores(client)
    print(f"  Fetched {len(senadores)} senadores")

    count_new = 0
    count_updated = 0
    async with pool.acquire() as conn:
        for sen in senadores:
            ext_id = sen["id_externo_senado"]
            if not ext_id:
                continue

            existing = await conn.fetchrow(
                "SELECT id FROM politicos WHERE id_externo_senado = $1", ext_id
            )
            if existing:
                await conn.execute(
                    """UPDATE politicos SET nome=$1, partido=$2, estado=$3, foto_url=$4, cargo_atual=$5
                       WHERE id_externo_senado=$6""",
                    sen["nome"], sen["partido"], sen["estado"], sen["foto_url"],
                    sen["cargo_atual"], ext_id,
                )
                count_updated += 1
            else:
                await conn.execute(
                    """INSERT INTO politicos (nome, partido, estado, foto_url, cargo_atual, id_externo_senado)
                       VALUES ($1, $2, $3, $4, $5, $6)""",
                    sen["nome"], sen["partido"], sen["estado"], sen["foto_url"],
                    sen["cargo_atual"], ext_id,
                )
                count_new += 1

    await client.aclose()
    await pool.close()
    print(f"\nDone! New: {count_new}, Updated: {count_updated}")


if __name__ == "__main__":
    asyncio.run(main())
