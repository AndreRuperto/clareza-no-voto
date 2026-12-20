"""
Sync etica (REP propositions) directly to PostgreSQL from local machine.
Extracts deputy names from ementas and matches to politicos.
"""
import os
import asyncio
import re
import httpx
import asyncpg
from datetime import date

DB_URL = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://", 1)
CAMARA_API = "https://dadosabertos.camara.leg.br/api/v2"

_DESFAVOR_RE = re.compile(
    r"em desfavor\s+d[oa]\s+(?:Senhor[a]?\s+)?Deputad[oa]\s+(.+?)(?:,|\.|$)",
    re.IGNORECASE,
)


def normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip().upper())


def extract_deputy_name(ementa: str) -> str | None:
    match = _DESFAVOR_RE.search(ementa)
    if match:
        return normalize_name(match.group(1))
    return None


def extract_tipo(ementa: str) -> str:
    ementa_lower = ementa.lower()
    if "condenação criminal" in ementa_lower or "condenação" in ementa_lower:
        return "condenação criminal"
    if "quebra de decoro" in ementa_lower or "decoro parlamentar" in ementa_lower:
        return "quebra de decoro"
    if "incompatib" in ementa_lower:
        return "conduta incompatível"
    return "representação"


def map_status(situacao: str | None) -> str:
    if not situacao:
        return "em_andamento"
    s = situacao.lower()
    if "arquiv" in s:
        return "arquivado"
    if "devolvid" in s:
        return "arquivado"
    # "aprovad" não quer dizer condenação ("parecer aprovado" pode ser pelo arquivamento):
    # "condenado" só por decisão explícita, conferida à mão
    return "em_andamento"


def match_politico(deputy_name: str, politico_map: dict[str, int]) -> tuple[int | None, int]:
    """Nome exato, ou trecho com palavras inteiras e um único candidato (como o job do backend).

    Devolve (politico_id ou None, quantos candidatos o trecho teve). Com 0 ou 2 ou mais, não liga.
    """
    if deputy_name in politico_map:
        return politico_map[deputy_name], 1
    candidatos = {
        pid for db_name, pid in politico_map.items()
        if f" {deputy_name} " in f" {db_name} " or f" {db_name} " in f" {deputy_name} "
    }
    return (candidatos.pop() if len(candidatos) == 1 else None), len(candidatos)


async def fetch_reps(client: httpx.AsyncClient) -> list[dict]:
    """Fetch all REP propositions from Camara API."""
    params = {"siglaTipo": "REP", "itens": 100, "pagina": 1, "ordem": "DESC", "ordenarPor": "ano",
              # sem o ano, a API só devolve o que tramitou nos últimos 30 dias
              "ano": ",".join(str(a) for a in range(2020, date.today().year + 1))}
    all_reps = []

    while True:
        resp = await client.get(f"{CAMARA_API}/proposicoes", params=params)
        resp.raise_for_status()
        data = resp.json()
        items = data.get("dados", [])

        for item in items:
            if item.get("ano", 0) >= 2020:
                all_reps.append(item)

        links = {link["rel"]: link["href"] for link in data.get("links", [])}
        if "next" not in links:
            break
        params["pagina"] += 1

    return all_reps


async def fetch_rep_details(client: httpx.AsyncClient, rep_id: int) -> dict:
    resp = await client.get(f"{CAMARA_API}/proposicoes/{rep_id}")
    resp.raise_for_status()
    return resp.json().get("dados", {})


async def main():
    pool = await asyncpg.create_pool(DB_URL, min_size=2, max_size=5)
    client = httpx.AsyncClient(timeout=30.0)

    # Build politico name map
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, nome FROM politicos WHERE cargo_atual IN ('deputado', 'ex-deputado')"
        )
        politico_map = {normalize_name(row["nome"]): row["id"] for row in rows}

        # Load existing fonte_urls
        existing_rows = await conn.fetch(
            "SELECT fonte_url FROM apontamentos_eticos WHERE fonte_url IS NOT NULL"
        )
        existing_urls = {row["fonte_url"] for row in existing_rows}

    print("Fetching REP propositions...")
    reps = await fetch_reps(client)
    print(f"  Fetched {len(reps)} REPs (from 2020+)")

    count = 0
    not_found = []

    for rep in reps:
        ementa = rep.get("ementa", "")
        rep_id = rep.get("id")
        if not ementa or not rep_id:
            continue

        deputy_name = extract_deputy_name(ementa)
        if not deputy_name:
            continue

        # Match to politico
        politico_id, candidatos = match_politico(deputy_name, politico_map)

        if not politico_id:
            # 0 candidatos: não está no banco; 2 ou mais: ambíguo. Nos dois casos fica para revisão.
            not_found.append(deputy_name if candidatos == 0 else f"{deputy_name} (ambíguo: {candidatos} candidatos)")
            continue

        # Fetch details
        try:
            details = await fetch_rep_details(client, rep_id)
        except httpx.HTTPError:
            continue  # sem os detalhes não dá para reconhecer o registro antigo: criaria duplicata

        status_prop = details.get("statusProposicao", {})
        situacao = status_prop.get("descricaoSituacao", "")
        # A ficha identifica a REP; registros antigos ainda podem ter o endereço do inteiro teor
        fonte_url = f"https://www.camara.leg.br/propostas-legislativas/{rep_id}"

        if fonte_url in existing_urls or details.get("urlInteiroTeor") in existing_urls:
            continue

        data_str = rep.get("dataApresentacao", "")
        data_apresentacao = None
        if data_str:
            try:
                data_apresentacao = date.fromisoformat(data_str.split("T")[0])
            except ValueError:
                pass

        async with pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO apontamentos_eticos (politico_id, tipo, descricao, fonte_url, data, status, verificado_por, data_verificacao)
                   VALUES ($1, $2, $3, $4, $5, $6, $7, $8)""",
                politico_id, extract_tipo(ementa), ementa, fonte_url,
                data_apresentacao, map_status(situacao),
                "sync_etica_local", date.today(),
            )

        existing_urls.add(fonte_url)
        count += 1
        print(f"  Added: {deputy_name} - {extract_tipo(ementa)} (REP {rep_id})")

        await asyncio.sleep(0.5)

    await client.aclose()
    await pool.close()

    print(f"\nDone! {count} new apontamentos added")
    if not_found:
        unique_not_found = sorted(set(not_found))
        print(f"Deputies not found in DB ({len(unique_not_found)}):")
        for name in unique_not_found:
            print(f"  - {name}")


if __name__ == "__main__":
    asyncio.run(main())
