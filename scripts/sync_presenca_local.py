"""
Sync presença (Câmara attendance) directly to PostgreSQL from local machine.
Fetches plenary session events and records presence/absence for current deputados only.
"""
import asyncio
import httpx
import asyncpg
from datetime import date, timedelta
from tqdm import tqdm

DB_URL = "postgresql://postgres:ovxSFCqMuLAmNmGJBRGKwXvdDXODUbOC@mainline.proxy.rlwy.net:31343/railway"
CAMARA_API = "https://dadosabertos.camara.leg.br/api/v2"

# Default: last 90 days
START = date.today() - timedelta(days=90)
END = date.today()

# 110 = Sessão Deliberativa (full plenary)
PLENARY_EVENT_TYPE = 110


async def api_get(client: httpx.AsyncClient, url: str, params: dict | None = None, max_retries: int = 3) -> httpx.Response:
    for attempt in range(max_retries):
        try:
            resp = await client.get(url, params=params)
            if resp.status_code in (429, 502, 503, 504):
                wait = 5 * (attempt + 1)
                tqdm.write(f"  ⏳ {resp.status_code} - retry in {wait}s...")
                await asyncio.sleep(wait)
                continue
            resp.raise_for_status()
            return resp
        except httpx.TimeoutException:
            wait = 10 * (attempt + 1)
            tqdm.write(f"  ⏳ Timeout - retry in {wait}s...")
            await asyncio.sleep(wait)
    resp = await client.get(url, params=params)
    resp.raise_for_status()
    return resp


async def fetch_eventos(client: httpx.AsyncClient, data_inicio: str, data_fim: str) -> list[dict]:
    all_eventos = []
    params = {
        "codTipoEvento": PLENARY_EVENT_TYPE,
        "dataInicio": data_inicio,
        "dataFim": data_fim,
        "itens": 100,
        "pagina": 1,
        "ordem": "DESC",
        "ordenarPor": "dataHoraInicio",
    }
    while True:
        resp = await api_get(client, f"{CAMARA_API}/eventos", params=params)
        data = resp.json()
        all_eventos.extend(data.get("dados", []))
        links = {link["rel"]: link["href"] for link in data.get("links", [])}
        if "next" not in links:
            break
        params["pagina"] += 1
    return all_eventos


async def main():
    pool = await asyncpg.create_pool(DB_URL, min_size=2, max_size=5)
    client = httpx.AsyncClient(timeout=30.0)

    # Only current deputados
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, id_externo_camara FROM politicos WHERE cargo_atual='deputado' AND id_externo_camara IS NOT NULL"
        )
        politico_map = {row["id_externo_camara"]: row["id"] for row in rows}

        existing_rows = await conn.fetch(
            "SELECT sessao_id, politico_id FROM presencas WHERE data >= $1 AND data <= $2",
            START, END,
        )
        existing_keys = {(row["sessao_id"], row["politico_id"]) for row in existing_rows}

    print(f"Syncing presença from {START} to {END}...")
    print(f"  {len(politico_map)} deputados atuais, {len(existing_keys)} existing records")

    eventos = await fetch_eventos(client, START.isoformat(), END.isoformat())
    print(f"  Fetched {len(eventos)} plenary events (Sessão Deliberativa)")

    total = 0
    for i, evento in enumerate(tqdm(eventos, desc="Presença", unit="evt")):
        evento_id = evento.get("id")
        data_str = evento.get("dataHoraInicio", "")
        if not evento_id or not data_str:
            continue

        try:
            evento_date = date.fromisoformat(data_str.split("T")[0])
        except ValueError:
            continue

        sessao_id = str(evento_id)

        try:
            dresp = await api_get(client, f"{CAMARA_API}/eventos/{evento_id}/deputados")
            presentes_raw = dresp.json().get("dados", [])
        except httpx.HTTPError as e:
            tqdm.write(f"  Event {evento_id} - FAILED: {e}")
            continue

        presentes_ext = {str(d.get("id", "")) for d in presentes_raw if d.get("id")}

        # Build batch insert
        batch = []
        for ext_id, politico_id in politico_map.items():
            key = (sessao_id, politico_id)
            if key in existing_keys:
                continue
            batch.append((politico_id, sessao_id, evento_date, ext_id in presentes_ext, None))
            existing_keys.add(key)

        if batch:
            async with pool.acquire() as conn:
                await conn.executemany(
                    "INSERT INTO presencas (politico_id, sessao_id, data, presente, justificativa) VALUES ($1,$2,$3,$4,$5)",
                    batch,
                )
            total += len(batch)
            tqdm.write(f"  [{i+1}/{len(eventos)}] Event {evento_id} ({evento_date}) - {len(presentes_ext)} present, {len(batch)} rows")

        await asyncio.sleep(0.5)

    await client.aclose()
    await pool.close()
    print(f"\nDone! {total} presença records added")


if __name__ == "__main__":
    asyncio.run(main())
