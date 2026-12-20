"""
Sync ALL data directly to PostgreSQL from local machine.
Runs all sync steps in the correct dependency order with tqdm progress.

Usage:
    python scripts/sync_all_local.py              # Run all syncs
    python scripts/sync_all_local.py deputados     # Run specific sync
    python scripts/sync_all_local.py gastos votacoes  # Run multiple
"""
import os
import asyncio
import sys
import re
import unicodedata
import httpx
import asyncpg
from datetime import date, timedelta
from tqdm import tqdm

# ── Config ──────────────────────────────────────────────────────────────────
DB_URL = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://", 1)
CAMARA_API = "https://dadosabertos.camara.leg.br/api/v2"
SENADO_API = "https://legis.senado.leg.br/dadosabertos"
IBGE_BASE_URL = "https://servicodados.ibge.gov.br/api/v3"
TSE_API = "https://divulgacandcontas.tse.jus.br/divulga/rest/v1"
TRANSFEREGOV_API = "https://api.transferegov.gestao.gov.br"
DATAJUD_API_KEY = os.environ.get("DATAJUD_API_KEY", "")

CURRENT_LEG = 57
HISTORICAL_LEGS = [56, 55]
VOTACOES_START = date(2025, 7, 8)
VOTACOES_CHUNK_DAYS = 7
PRESENCA_DAYS = 90
PRESENCA_SENADO_DAYS = 60
SENADO_CHUNK_DAYS = 55

UF_CODES = {
    "11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA",
    "16": "AP", "17": "TO", "21": "MA", "22": "PI", "23": "CE",
    "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE",
    "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP",
    "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT",
    "52": "GO", "53": "DF",
}

IBGE_INDICATORS = [
    {"nome": "PIB per capita", "agregado": 5938, "variavel": 37, "nivel": "N3", "fonte": "IBGE - Contas Regionais"},
    {"nome": "População estimada", "agregado": 6579, "variavel": 9324, "nivel": "N3", "fonte": "IBGE - Estimativas de População"},
    {"nome": "IDEB - Anos Iniciais", "agregado": 5803, "variavel": 10267, "nivel": "N3", "fonte": "INEP/IDEB"},
    {"nome": "IDEB - Anos Finais", "agregado": 5803, "variavel": 10268, "nivel": "N3", "fonte": "INEP/IDEB"},
]

_DESFAVOR_RE = re.compile(
    r"em desfavor\s+d[oa]\s+(?:Senhor[a]?\s+)?Deputad[oa]\s+(.+?)(?:,|\.|$)",
    re.IGNORECASE,
)


# ── Helpers ─────────────────────────────────────────────────────────────────

async def api_get(client: httpx.AsyncClient, url: str, params: dict | None = None, max_retries: int = 3, **kwargs) -> httpx.Response:
    """HTTP GET with retry logic for transient errors (429, 5xx, timeouts)."""
    for attempt in range(max_retries):
        try:
            resp = await client.get(url, params=params, **kwargs)
            if resp.status_code in (429, 502, 503, 504):
                wait = 5 * (attempt + 1)
                tqdm.write(f"  ⏳ {resp.status_code} on {url.split('/')[-1]} - retry in {wait}s...")
                await asyncio.sleep(wait)
                continue
            resp.raise_for_status()
            return resp
        except httpx.TimeoutException:
            wait = 10 * (attempt + 1)
            tqdm.write(f"  ⏳ Timeout on {url.split('/')[-1]} - retry in {wait}s...")
            await asyncio.sleep(wait)
    # Last attempt, let it raise
    resp = await client.get(url, params=params, **kwargs)
    resp.raise_for_status()
    return resp


async def paginate_camara(client: httpx.AsyncClient, url: str, params: dict) -> list[dict]:
    """Generic Camara API paginator with retry."""
    all_data = []
    params = {**params, "pagina": 1}
    while True:
        resp = await api_get(client, url, params=params)
        data = resp.json()
        all_data.extend(data.get("dados", []))
        links = {link["rel"]: link["href"] for link in data.get("links", [])}
        if "next" not in links:
            break
        params["pagina"] += 1
    return all_data


# ── 1. Deputados ────────────────────────────────────────────────────────────

async def sync_deputados(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    all_legs = [CURRENT_LEG] + HISTORICAL_LEGS
    total = 0
    current_ids: set[str] = set()

    pbar = tqdm(all_legs, desc="Deputados", unit="leg")
    for leg in pbar:
        pbar.set_postfix(legislatura=leg)
        raw = await paginate_camara(client, f"{CAMARA_API}/deputados", {
            "itens": 100, "ordem": "ASC", "ordenarPor": "nome", "idLegislatura": leg,
        })

        # Deduplicate
        seen: dict[str, dict] = {}
        for d in raw:
            ext_id = str(d["id"])
            if ext_id not in seen:
                seen[ext_id] = d

        async with pool.acquire() as conn:
            for ext_id, d in seen.items():
                is_current = (leg == CURRENT_LEG)
                if is_current:
                    current_ids.add(ext_id)
                elif ext_id in current_ids:
                    continue

                cargo = "deputado" if is_current else "ex-deputado"
                existing = await conn.fetchrow(
                    "SELECT id FROM politicos WHERE id_externo_camara = $1", ext_id
                )
                if existing:
                    if is_current:
                        await conn.execute(
                            """UPDATE politicos SET nome=$1, partido=$2, estado=$3, foto_url=$4,
                               cargo_atual=$5, legislatura=$6 WHERE id_externo_camara=$7""",
                            d["nome"], d.get("siglaPartido"), d.get("siglaUf"),
                            d.get("urlFoto"), cargo, d.get("idLegislatura"), ext_id,
                        )
                        total += 1
                else:
                    await conn.execute(
                        """INSERT INTO politicos (nome, partido, estado, foto_url, cargo_atual, id_externo_camara, legislatura)
                           VALUES ($1, $2, $3, $4, $5, $6, $7)""",
                        d["nome"], d.get("siglaPartido"), d.get("siglaUf"),
                        d.get("urlFoto"), cargo, ext_id, d.get("idLegislatura"),
                    )
                    total += 1

    return total


# ── 2. Senadores ────────────────────────────────────────────────────────────

async def sync_senadores(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    resp = await api_get(client, f"{SENADO_API}/senador/lista/atual.json")
    parlamentares = (
        resp.json()
        .get("ListaParlamentarEmExercicio", {})
        .get("Parlamentares", {})
        .get("Parlamentar", [])
    )

    total = 0
    for p in tqdm(parlamentares, desc="Senadores", unit="sen"):
        ident = p.get("IdentificacaoParlamentar", {})
        ext_id = str(ident.get("CodigoParlamentar", ""))
        if not ext_id:
            continue

        nome = ident.get("NomeParlamentar", ident.get("NomeCompletoParlamentar", ""))
        partido = ident.get("SiglaPartidoParlamentar")
        estado = ident.get("UfParlamentar")
        foto = ident.get("UrlFotoParlamentar")

        async with pool.acquire() as conn:
            existing = await conn.fetchrow(
                "SELECT id FROM politicos WHERE id_externo_senado = $1", ext_id
            )
            if existing:
                await conn.execute(
                    """UPDATE politicos SET nome=$1, partido=$2, estado=$3, foto_url=$4, cargo_atual='senador'
                       WHERE id_externo_senado=$5""",
                    nome, partido, estado, foto, ext_id,
                )
            else:
                await conn.execute(
                    """INSERT INTO politicos (nome, partido, estado, foto_url, cargo_atual, id_externo_senado)
                       VALUES ($1, $2, $3, $4, 'senador', $5)""",
                    nome, partido, estado, foto, ext_id,
                )
            total += 1

    return total


# ── 3. Votações ─────────────────────────────────────────────────────────────

async def sync_votacoes(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    # Build politico map
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT id, id_externo_camara FROM politicos WHERE id_externo_camara IS NOT NULL")
        politico_map = {row["id_externo_camara"]: row["id"] for row in rows}

    # Build date chunks
    chunks = []
    current = VOTACOES_START
    end = date.today()
    while current < end:
        chunk_end = min(current + timedelta(days=VOTACOES_CHUNK_DAYS), end)
        chunks.append((current, chunk_end))
        current = chunk_end + timedelta(days=1)

    total = 0
    for start_d, end_d in tqdm(chunks, desc="Votações", unit="chunk"):
        try:
            raw_votacoes = await paginate_camara(client, f"{CAMARA_API}/votacoes", {
                "dataInicio": start_d.isoformat(), "dataFim": end_d.isoformat(),
                "itens": 100, "ordem": "DESC", "ordenarPor": "dataHoraRegistro",
            })
        except httpx.HTTPError:
            continue

        for raw in raw_votacoes:
            prop = raw.get("proposicao") or {}
            proposicao_id = str(prop["id"]) if prop.get("id") else None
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
                        descricao, votacao_date, "camara",
                    )
                    if existing:
                        await conn.execute("UPDATE votacoes SET id_externo = $1 WHERE id = $2",
                                           votacao_ext_id, existing["id"])
                if existing:
                    votacao_id = existing["id"]
                else:
                    votacao_id = await conn.fetchval(
                        "INSERT INTO votacoes (id_externo, proposicao_id, data, descricao, resultado, casa)"
                        " VALUES ($1,$2,$3,$4,$5,$6)"
                        " ON CONFLICT (id_externo) DO UPDATE SET id_externo = EXCLUDED.id_externo RETURNING id",
                        votacao_ext_id, proposicao_id, votacao_date, descricao, resultado, "camara",
                    )

                try:
                    vresp = await api_get(client, f"{CAMARA_API}/votacoes/{votacao_ext_id}/votos")
                    votos = vresp.json().get("dados", [])
                except httpx.HTTPError:
                    continue

                for voto_raw in votos:
                    dep = voto_raw.get("deputado_", {})
                    ext_id = str(dep.get("id", ""))
                    tipo_voto_raw = voto_raw.get("tipoVoto")
                    tipo_voto = tipo_voto_raw.lower() if tipo_voto_raw else None
                    politico_id = politico_map.get(ext_id)
                    if politico_id and tipo_voto:
                        exists = await conn.fetchrow(
                            "SELECT id FROM votos_politicos WHERE politico_id=$1 AND votacao_id=$2",
                            politico_id, votacao_id,
                        )
                        if not exists:
                            await conn.execute(
                                "INSERT INTO votos_politicos (politico_id, votacao_id, voto) VALUES ($1,$2,$3)",
                                politico_id, votacao_id, tipo_voto,
                            )

            total += 1

        await asyncio.sleep(1)

    return total


# ── 4. Gastos ───────────────────────────────────────────────────────────────

async def sync_gastos(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    current_year = date.today().year

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, id_externo_camara FROM politicos WHERE cargo_atual='deputado' AND id_externo_camara IS NOT NULL ORDER BY id"
        )
        # Load existing gastos keys to avoid duplicates. A consulta do ano corrente traz notas datadas
        # no ano anterior (dezembro reembolsado em janeiro): as chaves dele também precisam estar aqui.
        existing_rows = await conn.fetch(
            "SELECT politico_id, data, valor, cnpj_fornecedor FROM gastos WHERE data >= $1",
            date(current_year - 1, 1, 1),
        )
        existing_keys = {
            (r["politico_id"], r["data"], float(r["valor"]), r["cnpj_fornecedor"])
            for r in existing_rows
        }

    total = 0
    for row in tqdm(rows, desc="Gastos", unit="dep"):
        politico_id, id_externo = row["id"], row["id_externo_camara"]
        try:
            raw_gastos = await paginate_camara(client, f"{CAMARA_API}/deputados/{id_externo}/despesas", {
                "ano": current_year, "itens": 100, "ordem": "DESC", "ordenarPor": "dataDocumento",
            })
        except httpx.HTTPError:
            continue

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

                key = (politico_id, gasto_date, valor, raw.get("cnpjCpfFornecedor"))
                if key in existing_keys:
                    continue

                await conn.execute(
                    """INSERT INTO gastos (politico_id, data, valor, categoria, fornecedor, cnpj_fornecedor, documento_url)
                       VALUES ($1,$2,$3,$4,$5,$6,$7)""",
                    politico_id, gasto_date, valor,
                    raw.get("tipoDespesa"), raw.get("nomeFornecedor"),
                    raw.get("cnpjCpfFornecedor"), raw.get("urlDocumento"),
                )
                existing_keys.add(key)
                total += 1

        await asyncio.sleep(0.3)

    return total


# ── 5. Ética ────────────────────────────────────────────────────────────────

def _normalize_name(name: str) -> str:
    return re.sub(r"\s+", " ", name.strip().upper())


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def _extract_tipo(ementa: str) -> str:
    e = ementa.lower()
    if "condenação" in e:
        return "condenação criminal"
    if "quebra de decoro" in e or "decoro parlamentar" in e:
        return "quebra de decoro"
    if "incompatib" in e:
        return "conduta incompatível"
    return "representação"


def _map_status(situacao: str | None) -> str:
    if not situacao:
        return "em_andamento"
    s = situacao.lower()
    if "arquiv" in s or "devolvid" in s:
        return "arquivado"
    # "aprovad" não quer dizer condenação ("parecer aprovado" pode ser pelo arquivamento):
    # "condenado" só por decisão explícita, conferida à mão
    return "em_andamento"


def _casar_deputado(deputy_name: str, politico_map: dict[str, int]) -> tuple[int | None, int]:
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


async def sync_etica(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    # Build name map
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT id, nome FROM politicos WHERE cargo_atual IN ('deputado','ex-deputado')")
        politico_map = {_normalize_name(row["nome"]): row["id"] for row in rows}
        existing_rows = await conn.fetch("SELECT fonte_url FROM apontamentos_eticos WHERE fonte_url IS NOT NULL")
        existing_urls = {row["fonte_url"] for row in existing_rows}

    # Fetch REPs
    all_reps = await paginate_camara(client, f"{CAMARA_API}/proposicoes", {
        "siglaTipo": "REP", "itens": 100, "ordem": "DESC", "ordenarPor": "ano",
        # sem o ano, a API só devolve o que tramitou nos últimos 30 dias
        "ano": ",".join(str(a) for a in range(2020, date.today().year + 1)),
    })
    reps = [r for r in all_reps if r.get("ano", 0) >= 2020]

    total = 0
    for rep in tqdm(reps, desc="Ética", unit="rep"):
        ementa = rep.get("ementa", "")
        rep_id = rep.get("id")
        if not ementa or not rep_id:
            continue

        match = _DESFAVOR_RE.search(ementa)
        if not match:
            continue
        deputy_name = _normalize_name(match.group(1))

        politico_id, candidatos = _casar_deputado(deputy_name, politico_map)
        if not politico_id:
            tqdm.write(f"  ⚠ Ética REP {rep_id}: '{deputy_name}' com {candidatos} candidato(s); não gravada, revisar")
            continue

        try:
            dresp = await api_get(client, f"{CAMARA_API}/proposicoes/{rep_id}")
            details = dresp.json().get("dados", {})
        except httpx.HTTPError:
            continue  # sem os detalhes não dá para reconhecer o registro antigo: criaria duplicata

        status_prop = details.get("statusProposicao", {})
        situacao = status_prop.get("descricaoSituacao", "")
        # A ficha identifica a REP; registros antigos ainda podem ter o endereço do inteiro teor
        fonte_url = f"https://www.camara.leg.br/propostas-legislativas/{rep_id}"

        if fonte_url in existing_urls or details.get("urlInteiroTeor") in existing_urls:
            continue

        data_str = rep.get("dataApresentacao", "")
        data_ap = None
        if data_str:
            try:
                data_ap = date.fromisoformat(data_str.split("T")[0])
            except ValueError:
                pass

        async with pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO apontamentos_eticos (politico_id, tipo, descricao, fonte_url, data, status, verificado_por, data_verificacao)
                   VALUES ($1,$2,$3,$4,$5,$6,$7,$8)""",
                politico_id, _extract_tipo(ementa), ementa, fonte_url,
                data_ap, _map_status(situacao), "sync_all_local", date.today(),
            )
        existing_urls.add(fonte_url)
        total += 1
        await asyncio.sleep(0.3)

    return total


# ── 6. Presença Câmara ──────────────────────────────────────────────────────

async def _deputados_em_exercicio(client: httpx.AsyncClient, dia: date) -> set[str]:
    """Ids (Câmara) dos deputados em exercício no dia, como no job do backend. Lista vazia é erro."""
    dados = await paginate_camara(client, f"{CAMARA_API}/deputados", {
        "dataInicio": dia.isoformat(), "dataFim": dia.isoformat(), "itens": 1000,
    })
    ids = {str(d["id"]) for d in dados if d.get("id")}
    if not ids:
        raise RuntimeError(f"A Câmara não listou deputados em exercício em {dia}")
    return ids


async def _sync_presenca_range(
    pool: asyncpg.Pool, client: httpx.AsyncClient, start: date, end: date, desc: str
) -> int:
    async with pool.acquire() as conn:
        # Only current deputados, not ex-deputados or senadores
        rows = await conn.fetch(
            "SELECT id, id_externo_camara FROM politicos WHERE cargo_atual='deputado' AND id_externo_camara IS NOT NULL"
        )
        politico_map = {row["id_externo_camara"]: row["id"] for row in rows}
        existing_rows = await conn.fetch(
            "SELECT sessao_id, politico_id FROM presencas WHERE data >= $1 AND data <= $2", start, end
        )
        existing_keys = {(row["sessao_id"], row["politico_id"]) for row in existing_rows}

    # Only Sessão Deliberativa (110) — full plenary attendance
    all_eventos = await paginate_camara(client, f"{CAMARA_API}/eventos", {
        "codTipoEvento": 110, "dataInicio": start.isoformat(), "dataFim": end.isoformat(),
        "itens": 100, "ordem": "DESC", "ordenarPor": "dataHoraInicio",
    })

    total = 0
    em_exercicio: dict[date, set[str]] = {}
    for evento in tqdm(all_eventos, desc=desc, unit="evt"):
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
        except httpx.HTTPError:
            continue

        presentes_ext = {str(d.get("id", "")) for d in presentes_raw if d.get("id")}

        # Falta só para quem estava em exercício no dia (licenciados não); sem a lista, pula a sessão
        if evento_date not in em_exercicio:
            try:
                em_exercicio[evento_date] = await _deputados_em_exercicio(client, evento_date)
            except (httpx.HTTPError, RuntimeError) as e:
                tqdm.write(f"  ⚠ Sem lista de exercício em {evento_date}; sessão {evento_id} pulada: {e}")
                continue
        esperados = em_exercicio[evento_date] | presentes_ext

        batch = []
        for ext_id, politico_id in politico_map.items():
            if ext_id not in esperados:
                continue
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

        await asyncio.sleep(0.5)

    return total


async def sync_presenca(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    start = date.today() - timedelta(days=PRESENCA_DAYS)
    return await _sync_presenca_range(pool, client, start, date.today(), "Presença Câmara")


async def sync_presenca_historico(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    """Backfill attendance from start of legislature 57 (2025-02-01) to today."""
    start = date(2025, 2, 1)
    cutoff = date.today() - timedelta(days=PRESENCA_DAYS)  # avoid overlap with rolling sync
    return await _sync_presenca_range(pool, client, start, cutoff, "Presença Histórico")


# ── 7. Presença Senado ──────────────────────────────────────────────────────

async def sync_presenca_senado(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    start = date.today() - timedelta(days=PRESENCA_SENADO_DAYS)
    end = date.today()

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, id_externo_senado FROM politicos WHERE id_externo_senado IS NOT NULL AND cargo_atual='senador'"
        )
        politico_map = {row["id_externo_senado"]: row["id"] for row in rows}
        existing_rows = await conn.fetch(
            "SELECT sessao_id, politico_id FROM presencas WHERE data >= $1 AND data <= $2", start, end
        )
        existing_keys = {(row["sessao_id"], row["politico_id"]) for row in existing_rows}

    # Fetch in chunks
    chunks = []
    current = start
    while current < end:
        chunk_end = min(current + timedelta(days=SENADO_CHUNK_DAYS), end)
        chunks.append((current, chunk_end))
        current = chunk_end + timedelta(days=1)

    all_votacoes = []
    for s, e in tqdm(chunks, desc="Presença Senado (fetch)", unit="chunk"):
        sfmt = s.isoformat().replace("-", "")
        efmt = e.isoformat().replace("-", "")
        try:
            resp = await api_get(client, f"{SENADO_API}/plenario/lista/votacao/{sfmt}/{efmt}.json")
            data = resp.json()
            votacoes = data.get("ListaVotacoesPlenario", {}).get("Votacoes", {}).get("Votacao", [])
            if isinstance(votacoes, dict):
                votacoes = [votacoes]
            all_votacoes.extend(votacoes)
        except httpx.HTTPError:
            pass
        await asyncio.sleep(1)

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

        codigo_sessao = sessao.get("CodigoSessao", "")
        sessao_id = f"senado-{codigo_sessao}"

        votos_wrapper = votacao.get("Votos", {}).get("VotoParlamentar", [])
        if isinstance(votos_wrapper, dict):
            votos_wrapper = [votos_wrapper]
        presentes_codigos = set()
        for v in votos_wrapper:
            cod = str(v.get("IdentificacaoParlamentar", {}).get("CodigoParlamentar", ""))
            if cod:
                presentes_codigos.add(cod)
        sessoes.setdefault(sessao_id, (sessao_date, set()))[1].update(presentes_codigos)

    total = 0
    for sessao_id, (sessao_date, presentes_codigos) in tqdm(sessoes.items(), desc="Presença Senado (save)", unit="sessão"):
        batch = []
        for ext_id, politico_id in politico_map.items():
            key = (sessao_id, politico_id)
            if key in existing_keys:
                continue
            batch.append((politico_id, sessao_id, sessao_date, ext_id in presentes_codigos, None))
            existing_keys.add(key)

        if batch:
            async with pool.acquire() as conn:
                await conn.executemany(
                    "INSERT INTO presencas (politico_id, sessao_id, data, presente, justificativa) VALUES ($1,$2,$3,$4,$5)",
                    batch,
                )
            total += len(batch)

    return total


# ── 8. Indicadores IBGE ─────────────────────────────────────────────────────

async def sync_indicadores(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    async with pool.acquire() as conn:
        existing_rows = await conn.fetch("SELECT nome, ano, uf FROM indicadores_impacto")
        existing_keys = {(row["nome"], row["ano"], row["uf"]) for row in existing_rows}

    total = 0
    for indicator in tqdm(IBGE_INDICATORS, desc="Indicadores", unit="ind"):
        nome = indicator["nome"]
        fonte = indicator["fonte"]
        url = f"{IBGE_BASE_URL}/agregados/{indicator['agregado']}/periodos/last%205/variaveis/{indicator['variavel']}"

        try:
            resp = await api_get(client, url, params={"localidades": indicator["nivel"]}, timeout=90.0)
            data = resp.json()
        except httpx.HTTPError:
            continue

        async with pool.acquire() as conn:
            for var_data in data:
                for resultado in var_data.get("resultados", []):
                    for serie in resultado.get("series", []):
                        loc_id = serie.get("localidade", {}).get("id", "")
                        for periodo, valor_str in serie.get("serie", {}).items():
                            if not valor_str or valor_str == "...":
                                continue
                            try:
                                ano = int(periodo)
                                valor = float(valor_str)
                            except ValueError:
                                continue

                            uf = UF_CODES.get(loc_id[:2]) if len(loc_id) >= 2 else None
                            if not uf:
                                continue

                            key = (nome, ano, uf)
                            if key in existing_keys:
                                continue

                            await conn.execute(
                                "INSERT INTO indicadores_impacto (nome, valor, ano, uf, fonte) VALUES ($1,$2,$3,$4,$5)",
                                nome, valor, ano, uf, fonte,
                            )
                            existing_keys.add(key)
                            total += 1

    return total


# ── 9. Financiamento de Campanha (TSE) ─────────────────────────────────────

ELEICAO_CODES = {
    2022: {"deputado_federal": "2040602022", "senador": "2040602022"},
    2018: {"deputado_federal": "2022802018", "senador": "2022802018"},
}
CARGO_CODES = {"deputado_federal": 6, "senador": 5}


def _map_cargo(cargo_atual: str) -> str | None:
    if cargo_atual == "deputado":
        return "deputado_federal"
    if cargo_atual == "senador":
        return "senador"
    return None


def _match_nome(nome_db: str, candidatos: list[dict]) -> dict | None:
    """Candidato com nome de urna ou nome completo igual ao do banco.

    A lista já vem da UF do parlamentar. Trecho de nome não vale: "ANA" casava com "ANA PAULA LIMA"
    e punha receitas e bens de outra pessoa na ficha.
    """
    nome_norm = _normalize_name(nome_db)
    for c in candidatos:
        if _normalize_name(c.get("nomeUrna") or "") == nome_norm:
            return c
    for c in candidatos:
        if _normalize_name(c.get("nomeCompleto") or "") == nome_norm:
            return c
    return None


async def sync_financiamento(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    anos = [2022, 2018]

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, nome, cargo_atual, estado FROM politicos WHERE cargo_atual IN ('deputado', 'senador')"
        )
        existing_rows = await conn.fetch(
            "SELECT politico_id, ano_eleicao FROM financiamentos_campanha"
        )
        existing = {(r["politico_id"], r["ano_eleicao"]) for r in existing_rows}

    _cache: dict[tuple, list[dict]] = {}
    total = 0

    for row in tqdm(rows, desc="Financiamento", unit="pol"):
        politico_id, nome, cargo_atual, estado = row["id"], row["nome"], row["cargo_atual"], row["estado"]
        cargo_name = _map_cargo(cargo_atual)
        if not cargo_name:
            continue
        cargo_code = CARGO_CODES[cargo_name]
        uf = estado or "BR"

        for ano in anos:
            if (politico_id, ano) in existing:
                continue

            eleicao_id = ELEICAO_CODES.get(ano, {}).get(cargo_name)
            if not eleicao_id:
                continue

            cache_key = (ano, cargo_name, uf)
            try:
                if cache_key not in _cache:
                    url = f"{TSE_API}/candidatura/listar/{ano}/{uf}/{eleicao_id}/{cargo_code}/candidatos"
                    resp = await api_get(client, url)
                    _cache[cache_key] = resp.json().get("candidatos", []) if resp.status_code != 404 else []
                    await asyncio.sleep(1.0)

                candidatos = _cache[cache_key]
                match = _match_nome(nome, candidatos)
                if not match:
                    continue

                cand_id = match.get("id")
                if not cand_id:
                    continue

                detail_url = f"{TSE_API}/candidatura/buscar/{ano}/{uf}/{eleicao_id}/candidato/{cand_id}"
                dresp = await api_get(client, detail_url)
                await asyncio.sleep(1.0)
                if not dresp.text:
                    continue
                detail = dresp.json()

                async with pool.acquire() as conn:
                    await conn.execute(
                        """INSERT INTO financiamentos_campanha
                           (politico_id, ano_eleicao, cargo_disputado, numero_candidato,
                            total_receitas, total_despesas, doacoes_pf, doacoes_pj,
                            fundo_partidario, fundo_eleitoral, limite_gastos,
                            divida_campanha, bens_declarados, situacao_candidatura, fonte_url)
                           VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15)""",
                        politico_id, ano, cargo_name, str(detail.get("numero") or ""),
                        float(detail.get("gastoCampanha1T", 0) or 0),
                        float(detail.get("gastoCampanha", 0) or 0),
                        0, 0, 0, 0, None, 0,
                        float(detail.get("totalDeBens", 0) or 0) or None,
                        detail.get("descricaoSituacao"),
                        f"https://divulgacandcontas.tse.jus.br/divulga/#/candidato/{ano}/{cand_id}",
                    )
                existing.add((politico_id, ano))
                total += 1

            except httpx.HTTPError:
                continue

    return total


# ── 10. Emendas Parlamentares (TransfereGov) ──────────────────────────────

async def sync_emendas(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    anos = [2024, 2023]

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, nome FROM politicos WHERE cargo_atual IN ('deputado', 'senador')"
        )
        existing_rows = await conn.fetch(
            "SELECT id_plano_acao FROM emendas_parlamentares WHERE id_plano_acao IS NOT NULL"
        )
        existing_ids = {r["id_plano_acao"] for r in existing_rows}

    total = 0
    for row in tqdm(rows, desc="Emendas", unit="pol"):
        politico_id, nome = row["id"], row["nome"]
        for ano in anos:
            try:
                all_emendas = []
                pagina = 1
                while True:
                    url = f"{TRANSFEREGOV_API}/transferenciasespeciais/plano_acao_especial"
                    params = {
                        "nome_parlamentar_emenda_plano_acao": f"ilike.*{nome}*",
                        "ano_plano_acao": f"eq.{ano}",
                        "limit": 15,
                        "offset": (pagina - 1) * 15,
                    }
                    resp = await api_get(client, url, params=params)
                    batch = resp.json()
                    all_emendas.extend(batch)
                    if len(batch) < 15:
                        break
                    pagina += 1

                for raw in all_emendas:
                    id_plano = raw.get("id_plano_acao")
                    if id_plano in existing_ids:
                        continue

                    nome_parlamentar = raw.get("nome_parlamentar_emenda_plano_acao", "")
                    if not nome_parlamentar:
                        continue
                    # O ilike traz qualquer nome que contenha o do banco ("ERIKA" traz ERIKA KOKAY e ERIKA HILTON):
                    # só liga com o nome inteiro igual (sem acento); na dúvida, não grava
                    if _sem_acento(_normalize_name(nome_parlamentar)) != _sem_acento(_normalize_name(nome)):
                        continue

                    async with pool.acquire() as conn:
                        await conn.execute(
                            """INSERT INTO emendas_parlamentares
                               (politico_id, id_plano_acao, codigo_plano_acao, ano,
                                numero_emenda, situacao, valor_custeio, valor_investimento,
                                cnpj_beneficiario, nome_beneficiario, uf_beneficiario,
                                area_politica_publica)
                               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)""",
                            politico_id, id_plano,
                            raw.get("codigo_plano_acao"), raw.get("ano_plano_acao"),
                            raw.get("numero_emenda_parlamentar_plano_acao"),
                            raw.get("situacao_plano_acao"),
                            float(raw.get("valor_custeio_plano_acao", 0) or 0),
                            float(raw.get("valor_investimento_plano_acao", 0) or 0),
                            raw.get("cnpj_beneficiario_plano_acao"),
                            raw.get("nome_beneficiario_plano_acao"),
                            raw.get("uf_beneficiario_plano_acao"),
                            (raw.get("codigo_descricao_areas_politicas_publicas_plano_acao") or "")[:500] or None,
                        )
                    existing_ids.add(id_plano)
                    total += 1

            except httpx.HTTPError:
                continue
            await asyncio.sleep(1.0)

    return total


# ── 11. Processos Judiciais (DataJud) ──────────────────────────────────────

TRIBUNAIS = ["stj", "tse", "trf1", "trf3"]


async def sync_processos(pool: asyncpg.Pool, client: httpx.AsyncClient) -> int:
    if not DATAJUD_API_KEY:
        tqdm.write("  ⚠ DATAJUD_API_KEY not configured, skipping processos")
        return 0

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT id, nome FROM politicos WHERE cargo_atual IN ('deputado', 'senador')"
        )
        existing_rows = await conn.fetch(
            "SELECT politico_id, numero_processo FROM processos_judiciais"
        )
        existing = {(r["politico_id"], r["numero_processo"]) for r in existing_rows}

    total = 0
    for row in tqdm(rows, desc="Processos", unit="pol"):
        politico_id, nome = row["id"], row["nome"]
        nome_upper = nome.strip().upper()

        for tribunal in TRIBUNAIS:
            try:
                url = f"https://api-publica.datajud.cnj.jus.br/api_publica_{tribunal}/_search"
                headers = {
                    "Authorization": f"APIKey {DATAJUD_API_KEY}",
                    "Content-Type": "application/json",
                }
                body = {
                    "query": {"multi_match": {
                        "query": nome,
                        "fields": ["numeroProcesso", "classe.nome", "assuntos.nome", "orgaoJulgador.nome"],
                    }},
                    "size": 10,
                }
                resp_raw = await client.post(url, json=body, headers=headers, timeout=30.0)
                if resp_raw.status_code == 404:
                    continue
                resp_raw.raise_for_status()
                hits = resp_raw.json().get("hits", {}).get("hits", [])

                for hit in hits:
                    raw = hit["_source"]
                    numero = re.sub(r"[.\-/]", "", raw.get("numeroProcesso", ""))
                    if not numero or (politico_id, numero) in existing:
                        continue

                    # Verify name is in parties
                    found = False
                    for polo_key in ("poloAtivo", "poloPassivo"):
                        for parte in raw.get(polo_key, []):
                            if nome_upper in (parte.get("nome") or "").upper():
                                found = True
                                break
                        if found:
                            break
                    has_polo = any(raw.get(k) for k in ("poloAtivo", "poloPassivo"))
                    if has_polo and not found:
                        continue

                    # Determine polo
                    polo = None
                    for parte in raw.get("poloAtivo", []):
                        if nome_upper in (parte.get("nome") or "").upper():
                            polo = "ativo"
                            break
                    if not polo:
                        for parte in raw.get("poloPassivo", []):
                            if nome_upper in (parte.get("nome") or "").upper():
                                polo = "passivo"
                                break

                    assuntos = raw.get("assuntos", [])
                    assunto = None
                    if assuntos:
                        first = assuntos[0]
                        if isinstance(first, dict):
                            assunto = first.get("nome")
                        elif isinstance(first, str):
                            assunto = first

                    movimentos = raw.get("movimentos", [])
                    ultima_mov = None
                    if movimentos:
                        sorted_movs = sorted(movimentos, key=lambda m: m.get("dataHora", ""), reverse=True)
                        ultima_mov = sorted_movs[0].get("nome")

                    data_ajuiz = None
                    if raw.get("dataAjuizamento"):
                        try:
                            data_ajuiz = date.fromisoformat(raw["dataAjuizamento"].split("T")[0])
                        except (ValueError, AttributeError):
                            pass

                    data_atualizacao = None
                    if raw.get("dataHoraUltimaAtualizacao"):
                        try:
                            data_atualizacao = date.fromisoformat(raw["dataHoraUltimaAtualizacao"].split("T")[0])
                        except (ValueError, AttributeError):
                            pass

                    async with pool.acquire() as conn:
                        await conn.execute(
                            """INSERT INTO processos_judiciais
                               (politico_id, numero_processo, numero_formatado, tribunal,
                                classe, assunto, orgao_julgador, data_ajuizamento,
                                data_ultima_atualizacao, grau, polo, descricao_movimentacao)
                               VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12)""",
                            politico_id, numero,
                            (raw.get("formato") or {}).get("numero"),
                            tribunal.upper(),
                            (raw.get("classe") or {}).get("nome"),
                            assunto,
                            (raw.get("orgaoJulgador") or {}).get("nome"),
                            data_ajuiz, data_atualizacao,
                            raw.get("grau"), polo, ultima_mov,
                        )
                    existing.add((politico_id, numero))
                    total += 1

            except httpx.HTTPError:
                continue
            await asyncio.sleep(2.0)

    return total


# ── Main ────────────────────────────────────────────────────────────────────

# Minimum record counts to consider a sync "already populated"
SKIP_THRESHOLDS = {
    "deputados": ("politicos", "cargo_atual IN ('deputado','ex-deputado')", 500),
    "senadores": ("politicos", "cargo_atual = 'senador'", 50),
    "votacoes": ("votacoes", "1=1", 3000),
    "gastos": ("gastos", "1=1", 50000),
    "etica": ("apontamentos_eticos", "1=1", 50),
    "presenca": ("presencas", "1=1", 1000),
    "presenca_historico": ("presencas", "data < (CURRENT_DATE - INTERVAL '90 days')", 30000),
    "presenca_senado": ("presencas", "sessao_id LIKE 'senado-%'", 100),
    "indicadores": ("indicadores_impacto", "1=1", 200),
    "financiamento": ("financiamentos_campanha", "1=1", 300),
    "emendas": ("emendas_parlamentares", "1=1", 100),
    "processos": ("processos_judiciais", "1=1", 50),
}

SYNC_STEPS = [
    ("deputados", sync_deputados),
    ("senadores", sync_senadores),
    ("votacoes", sync_votacoes),
    ("gastos", sync_gastos),
    ("etica", sync_etica),
    ("presenca", sync_presenca),
    ("presenca_historico", sync_presenca_historico),
    ("presenca_senado", sync_presenca_senado),
    ("indicadores", sync_indicadores),
    ("financiamento", sync_financiamento),
    ("emendas", sync_emendas),
    ("processos", sync_processos),
]


async def main():
    # Parse CLI args
    force = "--force" in sys.argv
    requested = [a for a in sys.argv[1:] if a != "--force"] or None
    steps = SYNC_STEPS
    if requested:
        valid = {name for name, _ in SYNC_STEPS}
        for r in requested:
            if r not in valid:
                print(f"Unknown sync: '{r}'. Available: {', '.join(valid)}")
                sys.exit(1)
        steps = [(name, fn) for name, fn in SYNC_STEPS if name in requested]

    pool = await asyncpg.create_pool(DB_URL, min_size=2, max_size=5)
    client = httpx.AsyncClient(timeout=60.0)

    # Check existing data
    async with pool.acquire() as conn:
        db_counts = {}
        for name, (table, where, _) in SKIP_THRESHOLDS.items():
            count = await conn.fetchval(f"SELECT COUNT(*) FROM {table} WHERE {where}")
            db_counts[name] = count

    results = {}
    print(f"\n{'='*60}")
    print(f"  Clareza no Voto - Sync Local ({len(steps)} steps)")
    print(f"{'='*60}\n")

    for name, fn in steps:
        print(f"\n── {name.upper()} ──")

        # Skip if already has enough data
        if not force and name in SKIP_THRESHOLDS:
            _, _, threshold = SKIP_THRESHOLDS[name]
            current = db_counts.get(name, 0)
            if current >= threshold:
                results[name] = f"SKIPPED ({current} existing)"
                print(f"  ⏭ Skipped — already has {current} records (threshold: {threshold})")
                print(f"    Use --force or pass '{name}' explicitly to re-sync")
                continue

        try:
            count = await fn(pool, client)
            results[name] = count
            print(f"  ✓ {count} records")
        except Exception as e:
            results[name] = f"FAILED: {e}"
            print(f"  ✗ FAILED: {e}")

    await client.aclose()
    await pool.close()

    # Summary
    print(f"\n{'='*60}")
    print("  SUMMARY")
    print(f"{'='*60}")
    for name, result in results.items():
        if isinstance(result, int):
            status = f"✓ {result} records"
        elif isinstance(result, str) and result.startswith("SKIPPED"):
            status = f"⏭ {result}"
        else:
            status = f"✗ {result}"
        print(f"  {name:<20} {status}")
    print()


if __name__ == "__main__":
    asyncio.run(main())
