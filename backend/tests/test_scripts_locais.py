"""Scripts de carga manual em scripts/: rodar de novo não pode duplicar dados.

Os scripts falam direto com o asyncpg; aqui um pool falso guarda as linhas em memória e imita o que o
Postgres faria com as restrições únicas (nulo não colide com nulo; ON CONFLICT DO NOTHING ignora).
"""
import importlib.util
import re
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _carregar_script(nome: str, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://teste@localhost/teste")
    spec = importlib.util.spec_from_file_location(nome, SCRIPTS / f"{nome}.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)

    async def sem_espera(_segundos):
        return None

    monkeypatch.setattr(modulo.asyncio, "sleep", sem_espera)
    return modulo


class ViolacaoUnica(Exception):
    pass


class BancoFalso:
    """Tabelas em memória com as restrições únicas do banco de verdade."""

    UNICAS = {
        "gastos": [("politico_id", "id_lancamento")],
        "votacoes": [("id_externo",)],
        "votos_politicos": [("politico_id", "votacao_id")],
    }

    def __init__(self, politicos: list[dict]):
        self.tabelas: dict[str, list[dict]] = {"politicos": politicos, "gastos": [], "votacoes": [],
                                               "votos_politicos": []}

    def _inserir(self, sql: str, args) -> int | None:
        m = re.search(r"INSERT INTO (\w+)\s*\(([^)]*)\)", sql)
        tabela, colunas = m.group(1), [c.strip() for c in m.group(2).split(",")]
        linha = dict(zip(colunas, args, strict=True))
        for unica in self.UNICAS.get(tabela, []):
            valores = tuple(linha.get(c) for c in unica)
            if None in valores:
                continue
            igual = next((r for r in self.tabelas[tabela] if tuple(r.get(c) for c in unica) == valores), None)
            if igual is not None:
                if "DO UPDATE" in sql.upper():
                    return igual["id"]
                if "ON CONFLICT" in sql.upper():
                    return None
                raise ViolacaoUnica(f"{tabela} {unica} {valores}")
        linha["id"] = len(self.tabelas[tabela]) + 1
        self.tabelas[tabela].append(linha)
        return linha["id"]

    def _select(self, sql: str, args) -> list[dict]:
        tabela = re.search(r"FROM (\w+)", sql).group(1)
        linhas = self.tabelas[tabela]
        if tabela == "politicos":
            return [r for r in linhas if r.get("id_externo_camara") is not None]
        onde = re.search(r"WHERE (.*)", sql, re.S).group(1)
        # "coluna = $n" nunca casa com nulo, como no Postgres; "IS NOT DISTINCT FROM" casa
        for coluna, n in re.findall(r"(\w+) = \$(\d)", onde):
            linhas = [r for r in linhas if r.get(coluna) is not None and r.get(coluna) == args[int(n) - 1]]
        for coluna, n in re.findall(r"(\w+) IS NOT DISTINCT FROM \$(\d)", onde):
            linhas = [r for r in linhas if r.get(coluna) == args[int(n) - 1]]
        for coluna in re.findall(r"(\w+) IS NULL", onde):
            linhas = [r for r in linhas if r.get(coluna) is None]
        return linhas

    def _update(self, sql: str, args):
        m = re.search(r"UPDATE (\w+) SET (\w+) = \$(\d) WHERE id = \$(\d)", sql)
        tabela, coluna, n_valor, n_id = m.groups()
        for r in self.tabelas[tabela]:
            if r["id"] == args[int(n_id) - 1]:
                r[coluna] = args[int(n_valor) - 1]


class ConexaoFalsa:
    def __init__(self, banco: BancoFalso):
        self.banco = banco

    async def fetch(self, sql, *args):
        return self.banco._select(sql, args)

    async def fetchrow(self, sql, *args):
        linhas = self.banco._select(sql, args)
        return linhas[0] if linhas else None

    async def fetchval(self, sql, *args):
        if sql.lstrip().upper().startswith("INSERT"):
            return self.banco._inserir(sql, args)
        linha = await self.fetchrow(sql, *args)
        return linha["id"] if linha else None

    async def execute(self, sql, *args):
        if sql.lstrip().upper().startswith("UPDATE"):
            self.banco._update(sql, args)
        else:
            self.banco._inserir(sql, args)


class PoolFalso:
    def __init__(self, banco: BancoFalso):
        self.banco = banco

    def acquire(self):
        banco = self.banco

        class _Ctx:
            async def __aenter__(self):
                return ConexaoFalsa(banco)

            async def __aexit__(self, *exc):
                return False

        return _Ctx()

    async def close(self):
        pass


def _despesa(cod: str, valor: float, data: str = "2026-03-10") -> dict:
    return {
        "codDocumento": cod, "codLote": "1", "parcela": 0, "numDocumento": f"NF{cod}",
        "dataDocumento": data, "valorDocumento": valor, "valorGlosa": 0, "valorLiquido": valor,
        "ano": 2026, "mes": 3, "cnpjCpfFornecedor": "12345678000199", "nomeFornecedor": "Posto",
        "tipoDespesa": "COMBUSTÍVEIS E LUBRIFICANTES.", "urlDocumento": None,
    }


# ── Gastos ──────────────────────────────────────────────────────────────────

async def test_gastos_rodar_duas_vezes_nao_duplica(monkeypatch):
    script = _carregar_script("sync_gastos_local", monkeypatch)
    banco = BancoFalso([{"id": 7, "id_externo_camara": "204554", "cargo_atual": "deputado"}])
    # Duas notas idênticas no mesmo dia são despesas reais diferentes (ADR 005) e contam as duas
    despesas = [_despesa("100", 250.0), _despesa("101", 80.5), _despesa("101", 80.5)]

    async def criar_pool(*_a, **_k):
        return banco_pool

    async def buscar(_client, _id_externo, _ano):
        return despesas

    banco_pool = PoolFalso(banco)
    monkeypatch.setattr(script.asyncpg, "create_pool", criar_pool)
    monkeypatch.setattr(script, "fetch_gastos_deputado", buscar)

    await script.main()
    await script.main()

    gastos = banco.tabelas["gastos"]
    assert len(gastos) == 3
    assert sorted(g["valor"] for g in gastos) == [80.5, 80.5, 250.0]
    assert all(g["politico_id"] == 7 for g in gastos)


@pytest.mark.parametrize("ano_competencia", [2026, None])
async def test_gastos_grava_ano_de_competencia_para_o_worker_achar_a_linha(monkeypatch, ano_competencia):
    """O worker procura as linhas com id_lancamento pelo ano de competência; sem ele, tentaria inserir de novo."""
    script = _carregar_script("sync_gastos_local", monkeypatch)
    banco = BancoFalso([{"id": 7, "id_externo_camara": "204554", "cargo_atual": "deputado"}])
    despesa = _despesa("100", 250.0)
    despesa["ano"] = ano_competencia

    async def criar_pool(*_a, **_k):
        return PoolFalso(banco)

    async def buscar(_client, _id_externo, _ano):
        return [despesa]

    monkeypatch.setattr(script.asyncpg, "create_pool", criar_pool)
    monkeypatch.setattr(script, "fetch_gastos_deputado", buscar)

    await script.main()

    (gasto,) = banco.tabelas["gastos"]
    assert gasto["ano_competencia"] == (ano_competencia or script.CURRENT_YEAR)
    from app.workers.sync_gastos import ids_lancamento
    assert gasto["id_lancamento"] == ids_lancamento([despesa])[0]


# ── Votações ────────────────────────────────────────────────────────────────

def _votacao(ext_id: str, descricao: str | None, aprovacao: int = 1) -> dict:
    return {"id": ext_id, "data": "2026-03-10", "descricao": descricao, "aprovacao": aprovacao,
            "proposicao": {"id": 9000 + int(ext_id.rsplit("-", 1)[1])}}


def _preparar_votacoes(script, monkeypatch, votacoes: list[dict], votos: dict[str, list[tuple[str, str]]],
                       banco: BancoFalso | None = None) -> BancoFalso:
    banco = banco or BancoFalso([{"id": 1, "id_externo_camara": "111"}, {"id": 2, "id_externo_camara": "222"}])

    async def buscar_votacoes(_client, _ini, _fim):
        return votacoes

    async def buscar_votos(_client, ext_id):
        return [{"deputado_": {"id": dep}, "tipoVoto": voto} for dep, voto in votos.get(ext_id, [])]

    monkeypatch.setattr(script, "fetch_votacoes", buscar_votacoes)
    monkeypatch.setattr(script, "fetch_votos", buscar_votos)
    return banco


async def test_votacoes_mesma_descricao_no_mesmo_dia_ficam_separadas(monkeypatch):
    script = _carregar_script("sync_votacoes_local", monkeypatch)
    banco = _preparar_votacoes(
        script, monkeypatch,
        [_votacao("2400-1", "Requerimento de urgência", aprovacao=1),
         _votacao("2400-2", "Requerimento de urgência", aprovacao=0)],
        {"2400-1": [("111", "Sim"), ("222", "Sim")], "2400-2": [("111", "Não"), ("222", "Sim")]},
    )

    await script.sync_chunk(PoolFalso(banco), None, "2026-03-10", "2026-03-10")

    votacoes = {v["id_externo"]: v for v in banco.tabelas["votacoes"]}
    assert set(votacoes) == {"2400-1", "2400-2"}
    assert votacoes["2400-1"]["resultado"] == "1" and votacoes["2400-2"]["resultado"] == "0"
    assert votacoes["2400-2"]["proposicao_id"] == "9002"
    votos = {(banco.tabelas["votacoes"][v["votacao_id"] - 1]["id_externo"], v["politico_id"]): v["voto"]
             for v in banco.tabelas["votos_politicos"]}
    assert votos == {("2400-1", 1): "sim", ("2400-1", 2): "sim", ("2400-2", 1): "não", ("2400-2", 2): "sim"}


async def test_votacao_sem_descricao_nao_duplica_a_cada_execucao(monkeypatch):
    script = _carregar_script("sync_votacoes_local", monkeypatch)
    banco = _preparar_votacoes(script, monkeypatch, [_votacao("2400-3", None)], {"2400-3": [("111", "Sim")]})
    pool = PoolFalso(banco)

    await script.sync_chunk(pool, None, "2026-03-10", "2026-03-10")
    await script.sync_chunk(pool, None, "2026-03-10", "2026-03-10")

    assert [v["id_externo"] for v in banco.tabelas["votacoes"]] == ["2400-3"]
    assert len(banco.tabelas["votos_politicos"]) == 1


async def test_votacao_antiga_sem_id_externo_e_adotada_em_vez_de_duplicada(monkeypatch):
    """Linhas gravadas antes de existir id_externo: casam pela descrição uma vez e ganham o id (como no job)."""
    from datetime import date

    script = _carregar_script("sync_votacoes_local", monkeypatch)
    banco = BancoFalso([{"id": 1, "id_externo_camara": "111"}, {"id": 2, "id_externo_camara": "222"}])
    banco.tabelas["votacoes"].append({"id": 1, "id_externo": None, "proposicao_id": "9004", "data": date(2026, 3, 10),
                                      "descricao": "Requerimento de urgência", "resultado": "1", "casa": "camara"})
    _preparar_votacoes(
        script, monkeypatch,
        [_votacao("2400-4", "Requerimento de urgência"), _votacao("2400-5", "Requerimento de urgência")],
        {"2400-4": [("111", "Sim")], "2400-5": [("111", "Não")]},
        banco,
    )

    await script.sync_chunk(PoolFalso(banco), None, "2026-03-10", "2026-03-10")

    assert [(v["id"], v["id_externo"]) for v in banco.tabelas["votacoes"]] == [(1, "2400-4"), (2, "2400-5")]
    assert len(banco.tabelas["votos_politicos"]) == 2
