"""Scripts de carga manual em scripts/: casamento de nomes, presença, deduplicação e falhas que não podem sumir.

Cada teste monta um banco falso mínimo: `fetch` responde por tabela e as escritas ficam registradas.
"""
import re
from datetime import date

import httpx
import pytest

from tests.test_scripts_locais import _carregar_script


class Conexao:
    def __init__(self, banco):
        self.banco = banco

    async def fetch(self, sql, *args):
        return self.banco.consultar(sql, args)

    async def fetchrow(self, sql, *args):
        linhas = self.banco.consultar(sql, args)
        return linhas[0] if linhas else None

    async def fetchval(self, sql, *args):
        self.banco.escritas.append((sql, args))
        return len(self.banco.escritas)

    async def execute(self, sql, *args):
        self.banco.escritas.append((sql, args))
        return "UPDATE 0"

    async def executemany(self, sql, lotes):
        for args in lotes:
            self.banco.escritas.append((sql, tuple(args)))


class Banco:
    """`tabelas[nome]` são as linhas devolvidas por qualquer SELECT ... FROM nome (filtros simples abaixo)."""

    def __init__(self, **tabelas):
        self.tabelas = tabelas
        self.escritas: list[tuple[str, tuple]] = []

    def consultar(self, sql, args):
        tabela = re.search(r"FROM (\w+)", sql).group(1)
        linhas = list(self.tabelas.get(tabela, []))
        m = re.search(r"EXTRACT\(YEAR FROM data\) = \$(\d)", sql)
        if m:
            linhas = [r for r in linhas if r["data"].year == args[int(m.group(1)) - 1]]
        m = re.search(r"data >= \$(\d)", sql)
        if m:
            linhas = [r for r in linhas if r["data"] >= args[int(m.group(1)) - 1]]
        return linhas

    def inseridos(self, tabela):
        return [args for sql, args in self.escritas if re.search(rf"INSERT INTO {tabela}\b", sql)]

    def acquire(self):
        banco = self

        class _Ctx:
            async def __aenter__(self):
                return Conexao(banco)

            async def __aexit__(self, *exc):
                return False

        return _Ctx()


# ── sync_all_local: gastos ──────────────────────────────────────────────────

async def test_gastos_nao_reinsere_nota_de_dezembro_do_ano_anterior(monkeypatch):
    script = _carregar_script("sync_all_local", monkeypatch)
    ano = date.today().year
    dezembro = date(ano - 1, 12, 20)
    banco = Banco(
        politicos=[{"id": 7, "id_externo_camara": "204554"}],
        gastos=[{"politico_id": 7, "data": dezembro, "valor": 120.0, "cnpj_fornecedor": "123"}],
    )

    async def paginar(_client, _url, _params):
        # a consulta do ano corrente traz a nota com data de dezembro do ano anterior
        return [{"dataDocumento": dezembro.isoformat(), "valorDocumento": 120.0, "valorGlosa": 0,
                 "cnpjCpfFornecedor": "123", "tipoDespesa": "T", "nomeFornecedor": "F", "ano": ano}]

    monkeypatch.setattr(script, "paginate_camara", paginar)
    assert await script.sync_gastos(banco, None) == 0
    assert banco.inseridos("gastos") == []


# ── Ética (sync_all_local e sync_etica_local) ───────────────────────────────

POLITICOS_ETICA = [
    {"id": 1, "nome": "Jose Silva Filho"},
    {"id": 2, "nome": "Jose Silva Neto"},
    {"id": 3, "nome": "Maria Souza"},
    {"id": 4, "nome": "Ana Paula Lima"},
]


def _rep(rep_id, nome):
    return {"id": rep_id, "ano": 2024, "dataApresentacao": "2024-03-10",
            "ementa": f"Representação em desfavor do Deputado {nome}, por quebra de decoro."}


REPS = [
    _rep(10, "JOSE SILVA"),  # dois candidatos: não grava
    _rep(11, "MARIA SOUZA"),  # exato
    _rep(12, "ANA"),  # pedaço de nome com candidato único
    _rep(13, "PAULA LI"),  # pedaço de palavra: não casa
]


def _detalhes(situacao):
    return {"statusProposicao": {"descricaoSituacao": situacao}, "urlInteiroTeor": None}


async def _etica_sync_all(monkeypatch, situacao="Aguardando Parecer"):
    script = _carregar_script("sync_all_local", monkeypatch)
    banco = Banco(politicos=POLITICOS_ETICA, apontamentos_eticos=[])

    async def paginar(_client, _url, _params):
        return REPS

    class _Resp:
        def json(self):
            return {"dados": _detalhes(situacao)}

    async def api_get(_client, _url, *a, **k):
        return _Resp()

    monkeypatch.setattr(script, "paginate_camara", paginar)
    monkeypatch.setattr(script, "api_get", api_get)
    await script.sync_etica(banco, None)
    return banco


async def _etica_local(monkeypatch, situacao="Aguardando Parecer"):
    script = _carregar_script("sync_etica_local", monkeypatch)
    banco = Banco(politicos=POLITICOS_ETICA, apontamentos_eticos=[])

    async def criar_pool(*_a, **_k):
        banco.close = _fechar
        return banco

    async def _fechar():
        return None

    async def reps(_client):
        return REPS

    async def detalhes(_client, _rep_id):
        return _detalhes(situacao)

    monkeypatch.setattr(script.asyncpg, "create_pool", criar_pool)
    monkeypatch.setattr(script, "fetch_reps", reps)
    monkeypatch.setattr(script, "fetch_rep_details", detalhes)
    await script.main()
    return banco


@pytest.mark.parametrize("rodar", [_etica_sync_all, _etica_local])
async def test_etica_so_liga_por_nome_exato_ou_candidato_unico(monkeypatch, rodar):
    banco = await rodar(monkeypatch)
    # politico_id é o primeiro argumento do INSERT; a URL de origem traz o id da REP
    ligados = {args[3].rsplit("/", 1)[1]: args[0] for args in banco.inseridos("apontamentos_eticos")}
    assert ligados == {"11": 3, "12": 4}


@pytest.mark.parametrize("rodar", [_etica_sync_all, _etica_local])
async def test_etica_parecer_aprovado_nao_vira_condenacao(monkeypatch, rodar):
    banco = await rodar(monkeypatch, situacao="Parecer Aprovado no Conselho de Ética")
    status = {args[5] for args in banco.inseridos("apontamentos_eticos")}
    assert status and "condenado" not in status


# ── Presença do Senado (sync_all_local e sync_presenca_senado_local) ────────

def _votacao_senado(codigo_sessao, votantes):
    return {
        "SessaoPlenaria": {"CodigoSessao": codigo_sessao, "DataSessao": date.today().isoformat()},
        "Votos": {"VotoParlamentar": [{"IdentificacaoParlamentar": {"CodigoParlamentar": c}} for c in votantes]},
    }


# Sessão 500 com duas votações: o senador 1 só vota na segunda; o senador 2 não vota em nenhuma
VOTACOES_SENADO = [_votacao_senado("500", ["3"]), _votacao_senado("500", ["1", "3"])]
SENADORES = [{"id": 1, "id_externo_senado": "1"}, {"id": 2, "id_externo_senado": "2"},
             {"id": 3, "id_externo_senado": "3"}]


class _RespSenado:
    def json(self):
        return {"ListaVotacoesPlenario": {"Votacoes": {"Votacao": VOTACOES_SENADO}}}


async def _presenca_senado_sync_all(monkeypatch):
    script = _carregar_script("sync_all_local", monkeypatch)
    banco = Banco(politicos=SENADORES, presencas=[])
    chamadas = []

    async def api_get(_client, url, *a, **k):
        chamadas.append(url)
        if len(chamadas) > 1:  # um bloco só, para a sessão não vir repetida
            raise httpx.ConnectError("fim")
        return _RespSenado()

    monkeypatch.setattr(script, "api_get", api_get)
    await script.sync_presenca_senado(banco, None)
    return banco


async def _presenca_senado_local(monkeypatch):
    script = _carregar_script("sync_presenca_senado_local", monkeypatch)
    banco = Banco(politicos=SENADORES, presencas=[])
    blocos = []

    async def criar_pool(*_a, **_k):
        banco.close = _fechar
        return banco

    async def _fechar():
        return None

    async def buscar(_client, _ini, _fim):
        blocos.append(_ini)
        return VOTACOES_SENADO if len(blocos) == 1 else []

    monkeypatch.setattr(script.asyncpg, "create_pool", criar_pool)
    monkeypatch.setattr(script, "fetch_votacoes_senado", buscar)
    await script.main()
    return banco


@pytest.mark.parametrize("rodar", [_presenca_senado_sync_all, _presenca_senado_local])
async def test_presenca_senado_considera_todas_as_votacoes_da_sessao(monkeypatch, rodar):
    banco = await rodar(monkeypatch)
    linhas = {(args[0], args[1]): args[3] for args in banco.inseridos("presencas")}
    assert linhas == {(1, "senado-500"): True, (2, "senado-500"): False, (3, "senado-500"): True}


# ── Presença da Câmara (sync_all_local e sync_presenca_local) ───────────────

DEPUTADOS = [{"id": 1, "id_externo_camara": "1"}, {"id": 2, "id_externo_camara": "2"},
             {"id": 3, "id_externo_camara": "3"}]
EVENTO = {"id": 100, "dataHoraInicio": f"{date.today().isoformat()}T14:00"}


class _RespLista:
    def __init__(self, dados):
        self._dados = dados

    def json(self):
        return {"dados": self._dados, "links": []}


def _camara_falsa(exercicio_ok=True):
    """Respostas por URL: o deputado 1 está em exercício, o 3 marcou presença, o 2 está licenciado."""

    def responder(url):
        if url.endswith("/eventos"):
            return [EVENTO]
        if url.endswith("/eventos/100/deputados"):
            return [{"id": 3}]
        if url.endswith("/deputados"):
            if not exercicio_ok:
                raise httpx.ConnectError("fora do ar")
            return [{"id": 1}]
        raise AssertionError(url)

    async def api_get(_client, url, *a, **k):
        return _RespLista(responder(url))

    async def paginar(_client, url, _params):
        return responder(url)

    return api_get, paginar


async def _presenca_camara_sync_all(monkeypatch, exercicio_ok=True):
    script = _carregar_script("sync_all_local", monkeypatch)
    banco = Banco(politicos=DEPUTADOS, presencas=[])
    api_get, paginar = _camara_falsa(exercicio_ok)
    monkeypatch.setattr(script, "api_get", api_get)
    monkeypatch.setattr(script, "paginate_camara", paginar)
    await script.sync_presenca(banco, None)
    return banco


async def _presenca_camara_local(monkeypatch, exercicio_ok=True):
    script = _carregar_script("sync_presenca_local", monkeypatch)
    banco = Banco(politicos=DEPUTADOS, presencas=[])

    async def criar_pool(*_a, **_k):
        banco.close = _fechar
        return banco

    async def _fechar():
        return None

    api_get, _ = _camara_falsa(exercicio_ok)
    monkeypatch.setattr(script.asyncpg, "create_pool", criar_pool)
    monkeypatch.setattr(script, "api_get", api_get)
    await script.main()
    return banco


@pytest.mark.parametrize("rodar", [_presenca_camara_sync_all, _presenca_camara_local])
async def test_presenca_camara_sem_falta_para_quem_esta_fora_de_exercicio(monkeypatch, rodar):
    banco = await rodar(monkeypatch)
    linhas = {args[0]: args[3] for args in banco.inseridos("presencas")}
    assert linhas == {1: False, 3: True}  # o licenciado (2) não recebe falta


@pytest.mark.parametrize("rodar", [_presenca_camara_sync_all, _presenca_camara_local])
async def test_presenca_camara_pula_sessao_sem_lista_de_exercicio(monkeypatch, rodar):
    banco = await rodar(monkeypatch, exercicio_ok=False)
    assert banco.inseridos("presencas") == []


# ── sync_all_local: votações ────────────────────────────────────────────────

async def test_sync_all_votacoes_mesma_descricao_no_mesmo_dia_ficam_separadas(monkeypatch):
    from tests.test_scripts_locais import BancoFalso, PoolFalso

    class _Banco(BancoFalso):
        def _select(self, sql, args):
            # o script escreve "politico_id=$1"; o filtro do banco falso espera "politico_id = $1"
            return super()._select(re.sub(r"(\w)=\$", r"\1 = $", sql), args)

    script = _carregar_script("sync_all_local", monkeypatch)
    banco = _Banco([{"id": 1, "id_externo_camara": "111"}, {"id": 2, "id_externo_camara": "222"}])
    votacoes = [
        {"id": "2400-1", "data": "2026-03-10", "descricao": "Aprovado o Requerimento", "aprovacao": 1},
        {"id": "2400-2", "data": "2026-03-10", "descricao": "Aprovado o Requerimento", "aprovacao": 1},
    ]
    votos = {"2400-1": [("111", "Sim")], "2400-2": [("111", "Não"), ("222", "Sim")]}
    blocos = []

    async def paginar(_client, _url, _params):
        blocos.append(_params["dataInicio"])
        return votacoes if len(blocos) == 1 else []

    async def api_get(_client, url, *a, **k):
        ext_id = url.rsplit("/", 2)[1]
        return _RespLista([{"deputado_": {"id": d}, "tipoVoto": v} for d, v in votos[ext_id]])

    monkeypatch.setattr(script, "paginate_camara", paginar)
    monkeypatch.setattr(script, "api_get", api_get)
    pool = PoolFalso(banco)
    await script.sync_votacoes(pool, None)
    blocos.clear()
    await script.sync_votacoes(pool, None)  # rodar de novo não duplica

    assert sorted(v["id_externo"] for v in banco.tabelas["votacoes"]) == ["2400-1", "2400-2"]
    assert len(banco.tabelas["votos_politicos"]) == 3


# ── sync_all_local: candidato do TSE ────────────────────────────────────────

def test_candidato_do_tse_so_casa_com_nome_igual(monkeypatch):
    script = _carregar_script("sync_all_local", monkeypatch)
    ana = {"id": 1, "nomeUrna": "ANA", "nomeCompleto": "ANA MARIA SOUZA"}
    ana_paula = {"id": 2, "nomeUrna": "ANA PAULA LIMA", "nomeCompleto": "ANA PAULA DE LIMA"}
    # nome de urna curto não cai em quem o contém, nem o contrário
    assert script._match_nome("Ana Paula Lima", [ana]) is None
    assert script._match_nome("Ana", [ana_paula]) is None
    assert script._match_nome("Ana Paula", [ana_paula]) is None
    # igualdade continua valendo, pelo nome de urna ou pelo completo
    assert script._match_nome("Ana Paula Lima", [ana, ana_paula]) is ana_paula
    assert script._match_nome("Ana Maria Souza", [ana, ana_paula]) is ana


# ── sync_all_local: emendas ─────────────────────────────────────────────────

async def test_emendas_so_ligam_ao_parlamentar_com_nome_igual(monkeypatch):
    script = _carregar_script("sync_all_local", monkeypatch)
    # "Erika" (nome curto) vem antes; o ilike traz planos das duas ERIKAs para qualquer uma
    banco = Banco(politicos=[{"id": 1, "nome": "Erika"}, {"id": 2, "nome": "Érika Kokay"}],
                  emendas_parlamentares=[])
    planos = [{"id_plano_acao": 10, "nome_parlamentar_emenda_plano_acao": "ERIKA KOKAY"},
              {"id_plano_acao": 11, "nome_parlamentar_emenda_plano_acao": "ERIKA HILTON"}]

    class _Resp:
        def json(self):
            return planos

    async def api_get(_client, _url, *a, **k):
        return _Resp()

    monkeypatch.setattr(script, "api_get", api_get)
    await script.sync_emendas(banco, None)
    ligados = {args[1]: args[0] for args in banco.inseridos("emendas_parlamentares")}
    assert ligados == {10: 2}  # o de ERIKA HILTON não tem dono no banco e fica de fora


# ── sync_senadores_local ────────────────────────────────────────────────────

async def _senadores_local(monkeypatch, lista):
    script = _carregar_script("sync_senadores_local", monkeypatch)
    banco = Banco(politicos=[])

    async def criar_pool(*_a, **_k):
        banco.close = _fechar
        return banco

    async def _fechar():
        return None

    async def buscar(_client):
        return [script.parse_senador({"IdentificacaoParlamentar": {"CodigoParlamentar": c, "NomeParlamentar": f"S{c}"}})
                for c in lista]

    monkeypatch.setattr(script.asyncpg, "create_pool", criar_pool)
    monkeypatch.setattr(script, "fetch_senadores", buscar)
    await script.main()
    return [args for sql, args in banco.escritas if "ex-senador" in sql]


async def test_senador_fora_da_lista_atual_deixa_de_ser_senador(monkeypatch):
    rebaixa = await _senadores_local(monkeypatch, ["10", "11"])
    assert len(rebaixa) == 1
    assert sorted(rebaixa[0][0]) == ["10", "11"]  # quem não está nesta lista vira ex-senador


async def test_lista_vazia_do_senado_nao_rebaixa_ninguem(monkeypatch):
    assert await _senadores_local(monkeypatch, []) == []


# ── sync_votacoes_local: falhas da API ──────────────────────────────────────

async def test_erro_ao_listar_votacoes_vai_para_os_intervalos_com_falha(monkeypatch, capsys):
    from tests.test_scripts_locais import BancoFalso, PoolFalso

    script = _carregar_script("sync_votacoes_local", monkeypatch)
    banco = BancoFalso([{"id": 1, "id_externo_camara": "111"}])

    async def fora_do_ar(_client, _ini, _fim):
        raise httpx.ReadTimeout("timeout")

    async def criar_pool(*_a, **_k):
        return PoolFalso(banco)

    monkeypatch.setattr(script, "fetch_votacoes", fora_do_ar)
    monkeypatch.setattr(script.asyncpg, "create_pool", criar_pool)
    monkeypatch.setattr(script, "START", date(2026, 3, 1))
    monkeypatch.setattr(script, "END", date(2026, 3, 5))

    with pytest.raises(httpx.ReadTimeout):
        await script.sync_chunk(PoolFalso(banco), None, "2026-03-01", "2026-03-05")
    await script.main()
    saida = capsys.readouterr().out
    assert "OK - 0" not in saida
    assert "Failed ranges:" in saida and "2026-03-01 to 2026-03-05" in saida


async def test_falha_ao_buscar_votos_e_registrada(monkeypatch):
    from tests.test_scripts_locais import PoolFalso, _preparar_votacoes, _votacao

    script = _carregar_script("sync_votacoes_local", monkeypatch)
    banco = _preparar_votacoes(script, monkeypatch, [_votacao("2400-1", "A"), _votacao("2400-2", "B")],
                               {"2400-1": [("111", "Sim")]})
    original = script.fetch_votos

    async def votos(client, ext_id):
        if ext_id == "2400-2":
            raise httpx.ReadTimeout("timeout")
        return await original(client, ext_id)

    monkeypatch.setattr(script, "fetch_votos", votos)
    # o bloco termina com erro que diz qual votação ficou sem votos; o resto foi gravado
    with pytest.raises(Exception, match="2400-2"):
        await script.sync_chunk(PoolFalso(banco), None, "2026-03-10", "2026-03-10")
    assert len(banco.tabelas["votos_politicos"]) == 1
