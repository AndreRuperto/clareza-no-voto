"""O que estava em votação: só o que a fonte diz, com os textos reais da Câmara e do Senado (ADR 013)."""
from datetime import date

import pytest

import app.workers.sync_votacoes as sv
from app.models.politico import Politico
from app.models.votacao import Votacao, VotoPolitico
from app.services.o_que_foi_votado import o_que_foi_votado
from app.workers.sync_votacoes_senado import _parse_senado_votacao
from tests.conftest import TestAsyncSession


def camara(registro, abertura="", id_externo="2234260-208"):
    return o_que_foi_votado("camara", registro, abertura, id_externo)


def test_requerimento_sem_texto_diz_que_a_fonte_nao_informa():
    r = camara("Rejeitado o Requerimento. Sim: 79; Não: 240; Total: 319.")
    assert r["em_votacao"] is None
    assert r["em_votacao_situacao"] == "nao_informado"
    assert r["registro_oficial"] == "Rejeitado o Requerimento."
    assert "Não é a votação do projeto em si" in r["explicacao"]


def test_votacao_antiga_nao_afirma_que_a_fonte_nao_informa():
    r = camara("Rejeitado o Requerimento. Sim: 79; Não: 240; Total: 319.", abertura=None)
    assert (r["em_votacao"], r["em_votacao_situacao"]) == (None, "nao_coletado")


def test_urgencia_nao_parece_a_votacao_do_projeto():
    r = camara("Aprovado o Requerimento de Urgência (Art. 155 do RICD). Sim:329 ; não:11; total: 340.")
    assert r["em_votacao"] == "Aprovado o Requerimento de Urgência (Art. 155 do RICD)."
    assert r["explicacao"].startswith("Pedido para o projeto andar mais rápido")


def test_abertura_da_propria_votacao_aparece():
    dtq = "Votação do DTQ 3: PL: Destaque para Votação em Separado do(a) artigo 1º, apresentado ao PL 4035/2023."
    r = camara("Mantido o texto. Sim: 205; não: 53; total: 263.", dtq)
    assert (r["em_votacao"], r["em_votacao_situacao"]) == (dtq, "informado")
    assert "separado para ser votado sozinho" in r["explicacao"]


DTQ4 = "Votação do DTQ 4: Bloco Fdr. PSOL/REDE: Destaque para Votação em Separado Turno 1 do(a) expressão"


@pytest.mark.parametrize("registro,abertura,esperado", [
    # Pares reais (2352476-165, 2352476-158 e 2233802-424): a API devolveu a abertura de outra votação
    ("Rejeitado o Requerimento. Sim: 49; não: 318; total: 368.", DTQ4, None),
    ("Aprovado o Requerimento nº 2.581/2024, que solicita a quebra de interstício.", DTQ4,
     "Aprovado o Requerimento nº 2.581/2024, que solicita a quebra de interstício."),
    ("Aprovada, em primeiro turno, a Proposta de Emenda à Constituição nº 221, de 2019. Sim: 472; Não: 22.",
     "Votação da Emenda Aglutinativa nº 1.",
     "Aprovada, em primeiro turno, a Proposta de Emenda à Constituição nº 221, de 2019."),
    ("Rejeitada a Emenda de Plenário nº 40. Sim: 35; não: 375.", "Votação do DTQ 7: Emenda de Plenário nº 1.",
     "Rejeitada a Emenda de Plenário nº 40."),
    ("Mantido o texto. Sim: 1; Não: 2.", "Votação da Emenda de Redação nº 1.", None),
])
def test_abertura_de_outra_votacao_e_descartada(registro, abertura, esperado):
    assert camara(registro, abertura)["em_votacao"] == esperado


def test_turno_unico_nao_diz_nada_e_vale_o_registro():
    r = camara("Aprovado o Projeto de Lei nº 4.035, de 2023, ressalvados os destaques. Sim: 235; não: 110.",
               "Votação em turno único.")
    assert r["em_votacao"] == "Aprovado o Projeto de Lei nº 4.035, de 2023, ressalvados os destaques."
    assert r["explicacao"] == "Votação do projeto de lei."


@pytest.mark.parametrize("texto,trecho", [
    ("Votação nominal da Mensagem nº 9, de 2025 - André Veras Guimarães (Irã).", "Indicação de uma pessoa"),
    ("Votação nominal da PEC nº 37, de 2022 (2º Turno).", "mudar a Constituição"),
    ("Votação nominal da Emenda nº 16 ao Projeto de Lei do Senado nº 6, de 2019, destacada.", "proposta de mudança"),
    ("Votação nominal do PLV nº 12/2023, nos termos do Parecer.", "precisa do Congresso"),
])
def test_senado_usa_a_descricao(texto, trecho):
    r = o_que_foi_votado("senado", texto, None, "senado-594169-4423")
    assert (r["em_votacao"], r["em_votacao_situacao"]) == (texto, "informado")
    assert trecho in r["explicacao"]


def test_tipo_desconhecido_fica_sem_explicacao():
    assert o_que_foi_votado("senado", "Votação nominal da Indicação nº 5.", None)["explicacao"] is None


def test_link_so_com_codigo_da_fonte():
    assert camara("x")["fonte_url"] == "https://www.camara.leg.br/propostas-legislativas/2234260"
    assert camara("x", id_externo=None)["fonte_url"] is None
    assert camara("x", id_externo="exemplo-1")["fonte_url"] is None
    senado = "https://www25.senado.leg.br/web/atividade"
    assert o_que_foi_votado("senado", "x", None, "senado-594169-4423", "172997")["fonte_url"] \
        == f"{senado}/materias/-/materia/172997"
    assert o_que_foi_votado("senado", "x", None, "senado-594169-4423")["fonte_url"] \
        == f"{senado}/sessao-plenaria/-/pauta/594169"


def test_coleta_separa_vazio_de_falha():
    raw = {"id": "1-2", "data": "2026-12-16", "descricao": "Rejeitado o Requerimento."}
    assert sv.parse_votacao_camara(raw, {"descUltimaAberturaVotacao": None})["texto_abertura"] == ""
    assert sv.parse_votacao_camara(raw, {"descUltimaAberturaVotacao": " Votação do DTQ 1. "})["texto_abertura"] \
        == "Votação do DTQ 1."
    assert sv.parse_votacao_camara(raw, None)["texto_abertura"] is None


def test_senado_guarda_o_codigo_da_materia():
    raw = {"CodigoSessao": "594169", "DataSessao": "2026-11-03", "CodigoVotacaoSve": "4423", "CodigoMateria": "172997"}
    assert _parse_senado_votacao(raw)["proposicao_id"] == "172997"
    del raw["CodigoMateria"]
    assert _parse_senado_votacao(raw)["proposicao_id"] is None


async def test_votacao_antiga_e_completada_e_depois_nao_e_buscada(monkeypatch):
    buscadas = []

    async def lista(ini, fim):
        return [{"id": "10-1", "data": "2026-03-10", "descricao": "Mantido o texto.", "aprovacao": 1}]

    async def detalhe(client, ext_id):
        buscadas.append(ext_id)
        return {"descUltimaAberturaVotacao": "Votação do DTQ 1: Destaque para Votação em Separado do art. 2º."}

    async def votos(ext_id, client=None):
        return [{"deputado_": {"id": 100}, "tipoVoto": "Sim"}]

    monkeypatch.setattr(sv, "fetch_votacoes_camara", lista)
    monkeypatch.setattr(sv, "fetch_votacao_detalhe", detalhe)
    monkeypatch.setattr(sv, "fetch_votos", votos)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    async with TestAsyncSession() as db:
        p = Politico(nome="Dep", cargo_atual="deputado", id_externo_camara="100")
        v = Votacao(id_externo="10-1", data=date(2026, 3, 10), descricao="Mantido o texto.", casa="camara",
                    resumo_simples="PL 1/2026: x", resultado="aprovado")
        db.add_all([p, v])
        await db.flush()
        db.add(VotoPolitico(politico_id=p.id, votacao_id=v.id, voto="sim"))
        await db.commit()
        vid = v.id

    await sv._sync_votacoes_chunk("2026-03-01", "2026-03-31")
    async with TestAsyncSession() as db:
        assert (await db.get(Votacao, vid)).texto_abertura.startswith("Votação do DTQ 1")
    await sv._sync_votacoes_chunk("2026-03-01", "2026-03-31")
    assert buscadas == ["10-1"]


async def test_ficha_devolve_o_que_foi_votado(async_client, db_session):
    p = Politico(nome="Dep", cargo_atual="deputado")
    v = Votacao(id_externo="2234260-199", data=date(2026, 12, 16), casa="camara", texto_abertura="",
                descricao="Rejeitado o Requerimento. Sim: 79; Não: 240.", resumo_simples="PL 6461/2019: Estatuto")
    db_session.add_all([p, v])
    await db_session.flush()
    db_session.add(VotoPolitico(politico_id=p.id, votacao_id=v.id, voto="não"))
    await db_session.commit()

    item = (await async_client.get(f"/politicos/{p.id}/votacoes")).json()["itens"][0]
    assert item["em_votacao"] is None
    assert item["em_votacao_situacao"] == "nao_informado"
    assert item["fonte_url"].endswith("/2234260")
    assert item["voto"] == "não"
