"""Representações do Conselho de Ética: a ementa só pode ir para a ficha do deputado certo."""
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from sqlalchemy import select

from app.models.etica import ApontamentoEtico
from app.models.politico import Politico
from app.workers.sync_etica import _extract_deputy_name, _sync_etica_camara
from tests.conftest import TestAsyncSession


def _rep(rep_id: int, ementa: str) -> dict:
    return {"id": rep_id, "ementa": ementa, "ano": 2024, "dataApresentacao": "2024-03-01T10:00"}


async def _sincronizar(db_session, nomes: list[str], reps: list[dict]) -> dict[str, list[int]]:
    """Roda o sync com os deputados `nomes` no banco; devolve nome -> ids das REPs atribuídas."""
    for nome in nomes:
        db_session.add(Politico(nome=nome, cargo_atual="deputado"))
    await db_session.commit()

    async def detalhes(rep_id):
        return {"urlInteiroTeor": f"https://camara.leg.br/rep/{rep_id}"}

    with patch("app.workers.sync_etica.fetch_reps", new_callable=AsyncMock, return_value=reps), \
         patch("app.workers.sync_etica.fetch_rep_details", side_effect=detalhes), \
         patch("app.workers.sync_etica.fetch_ultima_tramitacao", new_callable=AsyncMock, return_value={}), \
         patch("app.core.database.async_session", TestAsyncSession):
        await _sync_etica_camara()
    linhas = (await db_session.execute(
        select(Politico.nome, ApontamentoEtico.fonte_url).join(Politico, Politico.id == ApontamentoEtico.politico_id)
    )).all()
    atribuidas: dict[str, list[int]] = {}
    for nome, url in linhas:
        atribuidas.setdefault(nome, []).append(int(url.rsplit("/", 1)[1]))
    return atribuidas


def test_nome_com_dr_abreviado_nao_e_cortado_no_ponto():
    nome = _extract_deputy_name("Representação em desfavor do Deputado Dr. Frederico, por quebra de decoro.")
    assert nome == "DR. FREDERICO"


async def test_trecho_de_nome_com_varios_candidatos_nao_vira_apontamento(db_session):
    atribuidas = await _sincronizar(
        db_session, ["JOÃO SILVA", "MARIA SILVA"],
        [_rep(1, "Representação em desfavor do Deputado SILVA, por quebra de decoro parlamentar.")],
    )
    assert atribuidas == {}


async def test_dr_abreviado_nao_cai_em_quem_tem_dr_no_meio_do_nome(db_session):
    atribuidas = await _sincronizar(
        db_session, ["André Janones", "Dr. Frederico"],
        [_rep(2, "Representação em desfavor do Deputado Dr. Frederico. Quebra de decoro parlamentar.")],
    )
    assert atribuidas == {"Dr. Frederico": [2]}


async def test_trecho_que_e_so_pedaco_de_palavra_nao_casa(db_session):
    # "DR" está dentro de "ANDRÉ", mas não é uma palavra do nome
    atribuidas = await _sincronizar(
        db_session, ["André Janones"],
        [_rep(3, "Representação em desfavor do Deputado Dr")],
    )
    assert atribuidas == {}


async def test_trecho_com_um_unico_candidato_continua_casando(db_session):
    atribuidas = await _sincronizar(
        db_session, ["Carla Zambelli Salgado", "Maria Silva"],
        [_rep(4, "Representação em desfavor da Deputada Carla Zambelli, por quebra de decoro.")],
    )
    assert atribuidas == {"Carla Zambelli Salgado": [4]}


def test_situacao_aprovada_nao_vira_condenado():
    from app.workers.sync_etica import _map_status

    assert _map_status("Parecer aprovado pelo arquivamento") == "arquivado"
    assert _map_status("Parecer Aprovado") == "em_andamento"
    assert _map_status("Arquivada") == "arquivado"


# ── Situação, duplicata e lista completa (20/12/2026) ───────────────────────

TEOR = "https://www.camara.leg.br/proposicoesWeb/prop_mostrarintegra?codteor=99"
FICHA = "https://www.camara.leg.br/propostas-legislativas/{}".format
EMENTA = "Representação em desfavor do Senhor Deputado ANDRE JANONES, por quebra de decoro."


async def _rodar(db_session, situacao, tramitacao=None, falha=False, historico=None, **registro):
    """Roda o sync da REP 50 com um registro já gravado; devolve (retorno, registros)."""
    p = Politico(nome="André Janones", cargo_atual="deputado")
    db_session.add(p)
    await db_session.flush()
    if registro:
        db_session.add(ApontamentoEtico(politico_id=p.id, tipo="quebra de decoro", **registro))
    await db_session.commit()

    async def detalhes(_rep_id):
        if falha:
            raise httpx.ReadTimeout("fora do ar")
        return {"urlInteiroTeor": TEOR,
                "statusProposicao": {"descricaoSituacao": situacao, "descricaoTramitacao": tramitacao}}

    with patch("app.workers.sync_etica.fetch_reps", new_callable=AsyncMock, return_value=[_rep(50, EMENTA)]), \
         patch("app.workers.sync_etica.fetch_rep_details", side_effect=detalhes), \
         patch("app.workers.sync_etica.fetch_ultima_tramitacao", new_callable=AsyncMock,
               side_effect=historico if isinstance(historico, Exception) else None,
               return_value=historico or {}), \
         patch("app.core.database.async_session", TestAsyncSession):
        n = await _sync_etica_camara()
    linhas = (await db_session.execute(
        select(ApontamentoEtico.status, ApontamentoEtico.fonte_url, ApontamentoEtico.verificado_por)
    )).all()
    return n, [tuple(x) for x in linhas]


async def test_registro_antigo_tem_a_situacao_atualizada_sem_duplicar(db_session):
    n, linhas = await _rodar(db_session, "Arquivada", status="em_andamento", fonte_url=TEOR,
                             verificado_por="sync_etica_camara")
    assert n == 1
    assert linhas == [("arquivado", FICHA(50), "sync_etica_camara")]


async def test_rodar_de_novo_nao_muda_nem_duplica(db_session):
    n, linhas = await _rodar(db_session, "Arquivada", status="arquivado", fonte_url=FICHA(50),
                             verificado_por="sync_etica_camara")
    assert n == 0 and len(linhas) == 1


async def test_correcao_manual_nao_e_sobrescrita(db_session):
    n, linhas = await _rodar(db_session, "Arquivada", status="condenado", fonte_url=TEOR, verificado_por="André")
    assert n == 0
    assert linhas == [("condenado", TEOR, "André")]


async def test_situacao_em_branco_mantem_a_ultima_conhecida(db_session):
    _, linhas = await _rodar(db_session, None, status="arquivado", fonte_url=FICHA(50),
                             verificado_por="sync_etica_camara")
    assert linhas[0][0] == "arquivado"


async def test_situacao_em_branco_na_ficha_vem_do_historico(db_session):
    """REP 5/2024: ficha sem situação, histórico do mesmo andamento com "Tramitação Finalizada"."""
    n, linhas = await _rodar(db_session, None, "Apresentação de Recurso",
                             historico={"descricaoSituacao": "Tramitação Finalizada",
                                        "descricaoTramitacao": "Apresentação de Recurso"},
                             status="em_andamento", fonte_url=FICHA(50), verificado_por="sync_etica_camara")
    assert n == 1
    assert linhas == [("encerrado_conselho", FICHA(50), "sync_etica_camara")]


async def test_situacao_da_ficha_vence_o_historico(db_session):
    _, linhas = await _rodar(db_session, "Arquivada", historico={"descricaoSituacao": "Tramitação Finalizada"})
    assert linhas[0][0] == "arquivado"


async def test_falha_no_historico_deixa_a_rep_para_a_proxima_rodada(db_session):
    n, linhas = await _rodar(db_session, None, historico=httpx.ReadTimeout("fora do ar"))
    assert n == 0 and linhas == []


async def test_historico_usa_o_andamento_mais_recente():
    from app.workers.sync_etica import fetch_ultima_tramitacao

    dados = [{"sequencia": 2, "descricaoSituacao": None}, {"sequencia": 1, "descricaoSituacao": "Arquivada"}]

    async def get(_self, url, params=None):
        assert url.endswith("/proposicoes/50/tramitacoes")
        return httpx.Response(200, json={"dados": dados}, request=httpx.Request("GET", url))

    with patch("httpx.AsyncClient.get", get):
        assert (await fetch_ultima_tramitacao(50))["sequencia"] == 2
        dados.clear()
        assert await fetch_ultima_tramitacao(50) == {}


async def test_falha_nos_detalhes_nao_cria_duplicata(db_session):
    n, linhas = await _rodar(db_session, None, falha=True, status="em_andamento", fonte_url=TEOR,
                             verificado_por="sync_etica_camara")
    assert n == 0
    assert linhas == [("em_andamento", TEOR, "sync_etica_camara")]


async def test_rep_nova_casa_nome_sem_acento_e_grava_a_ficha(db_session):
    n, linhas = await _rodar(db_session, "Tramitação Finalizada", "Providência Interna")
    assert n == 1
    assert linhas == [("encerrado_conselho", FICHA(50), "sync_etica_camara")]


async def test_homonimos_exatos_nao_sao_ligados(db_session):
    atribuidas = await _sincronizar(
        db_session, ["João Silva", "JOAO SILVA"],
        [_rep(5, "Representação em desfavor do Deputado João Silva, por quebra de decoro.")],
    )
    assert atribuidas == {}


@pytest.mark.parametrize("situacao,tramitacao,esperado", [
    ("Tramitação Finalizada", "Providência Interna", "encerrado_conselho"),
    ("Aguardando Encaminhamento", "Declaração de Prejudicialidade", "prejudicado"),
    ("Aguardando Encaminhamento", "Apresentação de Recurso", "em_andamento"),
    ("Retirado pelo(a) Autor(a)", "Despacho", "retirado"),
    ("Pronta para Pauta", "Providência Interna", "em_andamento"),
    (None, "Apresentação de Recurso", "em_andamento"),
])
def test_situacoes_que_a_camara_usa(situacao, tramitacao, esperado):
    from app.workers.sync_etica import _map_status

    assert _map_status(situacao, tramitacao) == esperado


async def test_lista_pede_todos_os_anos():
    """Sem `ano`, a API da Câmara só devolve o que tramitou nos últimos 30 dias."""
    from datetime import date

    from app.workers.sync_etica import fetch_reps

    pedidos = []

    async def get(_self, url, params=None):
        pedidos.append(dict(params))
        return httpx.Response(200, json={"dados": [{"id": 1, "ano": 2021}], "links": []},
                              request=httpx.Request("GET", url))

    with patch("httpx.AsyncClient.get", get):
        assert len(await fetch_reps()) == 1
    anos = pedidos[0]["ano"].split(",")
    assert anos[0] == "2020" and anos[-1] == str(date.today().year)


async def test_falha_ao_listar_sobe_para_o_job():
    with patch("app.workers.sync_etica.fetch_reps", side_effect=httpx.ConnectError("fora do ar")), \
         pytest.raises(httpx.ConnectError):
        await _sync_etica_camara()
