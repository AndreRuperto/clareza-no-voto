"""Campanha pelos dados abertos do TSE: associação por nome e soma das contas."""
from datetime import date
from types import SimpleNamespace as P

from sqlalchemy import select

import app.workers.sync_campanha_tse as tse
from app.models.financiamento import FinanciamentoCampanha
from app.models.politico import Politico
from tests.conftest import TestAsyncSession


def _cand(sq, uf, nome_urna, nome="", cargo="6", nasc="01/01/1970", sit="ELEITO"):
    return {"SQ_CANDIDATO": sq, "SG_UF": uf, "CD_CARGO": cargo, "NR_CANDIDATO": "1234",
            "NM_CANDIDATO": nome, "NM_URNA_CANDIDATO": nome_urna, "DT_NASCIMENTO": nasc,
            "DS_SIT_TOT_TURNO": sit, "DS_SITUACAO_CANDIDATURA": "APTO"}


def test_associa_por_nome_de_urna_na_mesma_uf_e_desempata_pela_data():
    cands = tse.ler_candidatos([
        _cand("1", "SP", "JOÃO DA SILVA"),
        _cand("2", "RJ", "JOÃO DA SILVA"),  # outra UF
        _cand("3", "MG", "ANA", nasc="02/02/1980"),
        _cand("4", "MG", "ANA", nasc="03/03/1990"),  # homônima na mesma UF
        _cand("5", "BA", "ZÉ", cargo="7"),  # deputado estadual: fora
        _cand("6", "PR", "BETO"), _cand("7", "PR", "BETO"),  # homônimos sem data para desempatar
    ])
    politicos = [
        P(id=10, nome="João da Silva", estado="SP", data_nascimento=None),
        P(id=11, nome="Ana", estado="MG", data_nascimento=date(1990, 3, 3)),
        P(id=12, nome="Zé", estado="BA", data_nascimento=None),
        P(id=13, nome="Beto", estado="PR", data_nascimento=None),
    ]
    assoc = tse.associar(politicos, cands)
    assert {pid: c.sq for pid, c in assoc.items()} == {10: "1", 11: "4"}


def test_soma_receitas_por_fonte_e_despesas():
    contas = {}
    tse.somar_receitas([
        {"SQ_CANDIDATO": "1", "VR_RECEITA": "1.000,50", "DS_FONTE_RECEITA": "FUNDO ESPECIAL",
         "DS_ORIGEM_RECEITA": "Recursos de partido político"},
        {"SQ_CANDIDATO": "1", "VR_RECEITA": "200,00", "DS_FONTE_RECEITA": "FUNDO PARTIDARIO",
         "DS_ORIGEM_RECEITA": "Recursos de partido político"},
        {"SQ_CANDIDATO": "1", "VR_RECEITA": "50,00", "DS_FONTE_RECEITA": "OUTROS RECURSOS",
         "DS_ORIGEM_RECEITA": "Recursos de pessoas físicas"},
        {"SQ_CANDIDATO": "1", "VR_RECEITA": "10,00", "DS_FONTE_RECEITA": "OUTROS RECURSOS",
         "DS_ORIGEM_RECEITA": "Recursos próprios"},
        {"SQ_CANDIDATO": "9", "VR_RECEITA": "999,00", "DS_FONTE_RECEITA": "FUNDO ESPECIAL",
         "DS_ORIGEM_RECEITA": "x"},
    ], {"1"}, contas)
    tse.somar_despesas([{"SQ_CANDIDATO": "1", "VR_DESPESA_CONTRATADA": "300,25"},
                        {"SQ_CANDIDATO": "9", "VR_DESPESA_CONTRATADA": "1,00"}], {"1"}, contas)
    c = contas["1"]
    assert (c.receitas, c.fundo_eleitoral, c.fundo_partidario, c.pessoas_fisicas, c.despesas) == (
        1260.5, 1000.5, 200.0, 50.0, 300.25)
    assert "9" not in contas


async def test_grava_e_regrava_sem_inventar_despesa(monkeypatch):
    async with TestAsyncSession() as db:
        p = Politico(nome="João da Silva", cargo_atual="deputado", estado="SP")
        db.add(p)
        await db.commit()
        await db.refresh(p)
        db.add(FinanciamentoCampanha(politico_id=p.id, ano_eleicao=2026, total_receitas=None))
        await db.commit()

    def falso(ano, sqs_de, avisar):
        sqs_de_orig = sqs_de
        def sqs_de(c):
            return sqs_de_orig(c, None)
        cands = tse.ler_candidatos([_cand("1", "SP", "JOAO DA SILVA")])
        sqs = sqs_de(cands)
        contas = {}
        tse.somar_receitas([{"SQ_CANDIDATO": "1", "VR_RECEITA": "100,00",
                             "DS_FONTE_RECEITA": "FUNDO ESPECIAL", "DS_ORIGEM_RECEITA": ""}], sqs, contas)
        return tse.Leitura(cands, contas)

    monkeypatch.setattr(tse, "_ler_tse", falso)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    assert await tse.sync_campanha_tse(2026) == 1

    async with TestAsyncSession() as db:
        (f,) = (await db.execute(select(FinanciamentoCampanha))).scalars().all()
    assert (f.total_receitas, f.fundo_eleitoral, f.total_despesas, f.situacao_candidatura) == (
        100.0, 100.0, None, "Eleito")


def test_cpf_vence_nome_e_candidatura_sem_resultado_perde_o_desempate():
    cands = tse.ler_candidatos([
        {**_cand("1", "SC", "CAROL DE TONI", cargo="5"), "NR_CPF_CANDIDATO": "12345678901"},
        _cand("2", "RJ", "CARLOS JORDY", cargo="5", sit="ELEITO"),
        _cand("3", "RJ", "CARLOS JORDY", cargo="6", sit="#NULO"),
    ])
    politicos = [
        P(id=1, nome="Caroline de Toni", estado="SC", cpf="123.456.789-01"),
        P(id=2, nome="Carlos Jordy", estado="RJ", data_nascimento=None),
    ]
    assoc = tse.associar(politicos, cands)
    assert {pid: c.sq for pid, c in assoc.items()} == {1: "1", 2: "2"}
