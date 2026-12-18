"""
Sync presença do Senado directly to PostgreSQL from local machine.
Derives attendance from voting records (voted = present, no vote = absent).
Handles Senado API max 2-month range limitation.
"""
import os
import asyncio
import httpx
import asyncpg
from datetime import date, timedelta

DB_URL = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://", 1)
SENADO_API = "https://legis.senado.leg.br/dadosabertos"

# Default: last 60 days
START = date.today() - timedelta(days=60)
END = date.today()
CHUNK_DAYS = 55  # Stay under 2-month API limit


async def fetch_votacoes_senado(client: httpx.AsyncClient, data_inicio: str, data_fim: str) -> list[dict]:
    """Fetch plenary votes from Senado API. Dates in YYYYMMDD format."""
    start_fmt = data_inicio.replace("-", "")
    end_fmt = data_fim.replace("-", "")
    url = f"{SENADO_API}/plenario/lista/votacao/{start_fmt}/{end_fmt}.json"

    resp = await client.get(url)
    resp.raise_for_status()
    data = resp.json()

    lista = data.get("ListaVotacoesPlenario", {})
    votacoes = lista.get("Votacoes", {}).get("Votacao", [])

    if isinstance(votacoes, dict):
        votacoes = [votacoes]

    return votacoes


def extract_senadores_from_votacao(votacao: dict) -> tuple[str, list[dict]]:
    """Extract session code and senator votes."""
    sessao = votacao.get("SessaoPlenaria", {})
    codigo_sessao = sessao.get("CodigoSessao", "")

    votos_wrapper = votacao.get("Votos", {}).get("VotoParlamentar", [])
    if isinstance(votos_wrapper, dict):
        votos_wrapper = [votos_wrapper]

    senadores = []
    for voto in votos_wrapper:
        identificacao = voto.get("IdentificacaoParlamentar", {})
        codigo = str(identificacao.get("CodigoParlamentar", ""))
        if codigo:
            senadores.append({"codigo": codigo})

    return codigo_sessao, senadores


async def main():
    pool = await asyncpg.create_pool(DB_URL, min_size=2, max_size=5)
    client = httpx.AsyncClient(timeout=30.0)

    # Build senador map
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, id_externo_senado FROM politicos WHERE id_externo_senado IS NOT NULL AND cargo_atual = 'senador'"
        )
        politico_map = {row["id_externo_senado"]: row["id"] for row in rows}

        # Load existing presença
        existing_rows = await conn.fetch(
            "SELECT sessao_id, politico_id FROM presencas WHERE data >= $1 AND data <= $2",
            START, END,
        )
        existing_keys = {(row["sessao_id"], row["politico_id"]) for row in existing_rows}

    print(f"Syncing presença senado from {START} to {END}...")
    print(f"  {len(politico_map)} senadores in DB, {len(existing_keys)} existing records")

    # Fetch votacoes in chunks (API max 2-month range)
    all_votacoes = []
    current = START
    while current < END:
        chunk_end = min(current + timedelta(days=CHUNK_DAYS), END)
        print(f"  Fetching {current} to {chunk_end}...", end=" ", flush=True)

        try:
            votacoes = await fetch_votacoes_senado(client, current.isoformat(), chunk_end.isoformat())
            all_votacoes.extend(votacoes)
            print(f"OK - {len(votacoes)} votacoes")
        except httpx.HTTPError as e:
            print(f"FAILED - {e}")

        current = chunk_end + timedelta(days=1)
        await asyncio.sleep(1)

    print(f"  Total: {len(all_votacoes)} votacoes")

    if not all_votacoes:
        await client.aclose()
        await pool.close()
        print("No votacoes found, nothing to sync.")
        return

    # Uma sessão tem várias votações: presente é quem votou em qualquer uma delas.
    # Agrupa antes de gravar; gravar na primeira votação dava falta a quem só votou nas seguintes.
    sessoes: dict[str, tuple[date, set[str]]] = {}
    for votacao in all_votacoes:
        sessao = votacao.get("SessaoPlenaria", {})
        data_str = sessao.get("DataSessao", "")
        if not data_str:
            continue

        try:
            if "-" in data_str:
                sessao_date = date.fromisoformat(data_str.split("T")[0])
            elif "/" in data_str:
                parts = data_str.split("/")
                sessao_date = date(int(parts[2]), int(parts[1]), int(parts[0]))
            else:
                continue
        except (ValueError, IndexError):
            continue

        codigo_sessao, senadores_votaram = extract_senadores_from_votacao(votacao)
        sessao_id = f"senado-{codigo_sessao}"
        sessoes.setdefault(sessao_id, (sessao_date, set()))[1].update(s["codigo"] for s in senadores_votaram)

    count = 0
    for sessao_id, (sessao_date, presentes_codigos) in sessoes.items():
        async with pool.acquire() as conn:
            for ext_id, politico_id in politico_map.items():
                key = (sessao_id, politico_id)
                if key in existing_keys:
                    continue

                presente = ext_id in presentes_codigos
                await conn.execute(
                    """INSERT INTO presencas (politico_id, sessao_id, data, presente, justificativa)
                       VALUES ($1, $2, $3, $4, $5)""",
                    politico_id, sessao_id, sessao_date, presente, None,
                )
                existing_keys.add(key)
                count += 1

    await client.aclose()
    await pool.close()
    print(f"\nDone! {count} presença records added")


if __name__ == "__main__":
    asyncio.run(main())
