"""Rankings das abas extras: fidelidade, emendas, processos e financiamento."""
from datetime import date

import pytest
from httpx import AsyncClient

from app.models.emenda import EmendaParlamentar
from app.models.financiamento import FinanciamentoCampanha
from app.models.orientacao import OrientacaoVotacao
from app.models.politico import Politico
from app.models.processo import ProcessoJudicial
from app.models.votacao import Votacao, VotoPolitico


async def _politicos(db, *dados):
    ps = [Politico(nome=n, cargo_atual=c, partido=pt, estado="SP") for n, c, pt in dados]
    db.add_all(ps)
    await db.commit()
    for p in ps:
        await db.refresh(p)
    return ps


@pytest.mark.asyncio
async def test_fidelidade_conta_orientacao_da_federacao(async_client: AsyncClient, db_session):
    (pcdob,) = await _politicos(db_session, ("Federada", "deputado", "PCdoB"))
    for i in range(10):
        v = Votacao(id_externo=f"f{i}", data=date(2026, 3, 1), casa="camara")
        db_session.add(v)
        await db_session.flush()
        db_session.add_all([
            OrientacaoVotacao(votacao_id=v.id, sigla_bancada="FDR PT-PCDOB-PV", orientacao="Sim"),
            # PT sozinho não casa com PCdoB; bloco abreviado não entra
            OrientacaoVotacao(votacao_id=v.id, sigla_bancada="BL PLFDRPTUNIPP...", orientacao="Não"),
            VotoPolitico(politico_id=pcdob.id, votacao_id=v.id, voto="Sim" if i < 8 else "Não"),
        ])
    await db_session.commit()

    data = (await async_client.get("/rankings/fidelidade")).json()
    assert [(d["nome"], d["votos_iguais"], d["votos_comparaveis"]) for d in data] == [("Federada", 8, 10)]


@pytest.mark.asyncio
async def test_fidelidade_compara_com_o_proprio_partido(async_client: AsyncClient, db_session):
    fiel, rebelde, poucos = await _politicos(
        db_session, ("Fiel", "deputado", "PT"), ("Rebelde", "deputado", "PL"), ("Poucos", "deputado", "PT"))
    for i in range(12):
        v = Votacao(id_externo=f"v{i}", data=date(2026, 3, 1), casa="camara")
        db_session.add(v)
        await db_session.flush()
        db_session.add_all([
            OrientacaoVotacao(votacao_id=v.id, sigla_bancada="PT", orientacao="Sim"),
            OrientacaoVotacao(votacao_id=v.id, sigla_bancada="PL", orientacao="Não"),
            OrientacaoVotacao(votacao_id=v.id, sigla_bancada="GOVERNO", orientacao="Sim"),
            VotoPolitico(politico_id=fiel.id, votacao_id=v.id, voto="Sim"),
            # Rebelde segue o partido só em 3 de 12; 1 obstrução não entra na conta
            VotoPolitico(politico_id=rebelde.id, votacao_id=v.id,
                         voto="Não" if i < 3 else ("Obstrução" if i == 3 else "Sim")),
        ])
        if i < 5:
            db_session.add(VotoPolitico(politico_id=poucos.id, votacao_id=v.id, voto="Sim"))
    await db_session.commit()

    data = (await async_client.get("/rankings/fidelidade")).json()
    assert [(d["nome"], d["votos_iguais"], d["votos_comparaveis"]) for d in data] == [
        ("Fiel", 12, 12), ("Rebelde", 3, 11)]  # "Poucos" tem menos que o mínimo de votos
    assert data[1]["fidelidade"] == 27.3


@pytest.mark.asyncio
async def test_fidelidade_le_a_tabela_pre_calculada(async_client: AsyncClient, db_session):
    from sqlalchemy import delete

    from app.services.rankings_extras import recalcular_fidelidade

    fiel, poucos = await _politicos(db_session, ("Fiel", "deputado", "PT"), ("Poucos", "deputado", "PT"))
    for i in range(10):
        v = Votacao(id_externo=f"p{i}", data=date(2026, 3, 1), casa="camara")
        db_session.add(v)
        await db_session.flush()
        db_session.add_all([
            OrientacaoVotacao(votacao_id=v.id, sigla_bancada="PT", orientacao="Sim"),
            VotoPolitico(politico_id=fiel.id, votacao_id=v.id, voto="Sim" if i < 9 else "Não"),
        ])
        if i < 3:
            db_session.add(VotoPolitico(politico_id=poucos.id, votacao_id=v.id, voto="Sim"))
    await db_session.commit()

    assert await recalcular_fidelidade(db_session) == 2
    # Votos apagados depois do cálculo: o ranking continua vindo da tabela
    await db_session.execute(delete(VotoPolitico))
    await db_session.commit()

    data = (await async_client.get("/rankings/fidelidade")).json()
    assert [(d["nome"], d["votos_iguais"], d["votos_comparaveis"], d["fidelidade"]) for d in data] == [
        ("Fiel", 9, 10, 90.0)]
    # Recalcular de novo substitui as linhas antigas
    assert await recalcular_fidelidade(db_session) == 0
    assert (await async_client.get("/rankings/fidelidade")).json() == []


@pytest.mark.asyncio
async def test_emendas_somam_custeio_e_investimento(async_client: AsyncClient, db_session):
    a, b, ex = await _politicos(
        db_session, ("A", "deputado", "PT"), ("B", "senador", "PL"), ("Ex", "ex-deputado", "PL"))
    db_session.add_all([
        EmendaParlamentar(politico_id=a.id, ano=2025, valor_custeio=100, valor_investimento=50),
        EmendaParlamentar(politico_id=a.id, ano=2026, valor_custeio=None, valor_investimento=10),
        EmendaParlamentar(politico_id=b.id, ano=2026, valor_custeio=500, valor_investimento=0),
        EmendaParlamentar(politico_id=ex.id, ano=2023, valor_custeio=999, valor_investimento=0),
    ])
    await db_session.commit()

    data = (await async_client.get("/rankings/emendas")).json()
    assert [(d["nome"], d["total_emendas"], d["qtd_emendas"]) for d in data] == [("B", 500, 1), ("A", 160, 2)]
    so_camara = (await async_client.get("/rankings/emendas?casa=camara")).json()
    assert [d["nome"] for d in so_camara] == ["A"]


@pytest.mark.asyncio
async def test_processos_contam_e_tribunais(async_client: AsyncClient, db_session):
    a, b = await _politicos(db_session, ("A", "deputado", "PT"), ("B", "deputado", "PL"))
    db_session.add_all([
        ProcessoJudicial(politico_id=a.id, numero_processo="1", tribunal="stj", vinculo_status="confirmado"),
        ProcessoJudicial(politico_id=a.id, numero_processo="2", tribunal="tse", vinculo_status="confirmado"),
        ProcessoJudicial(politico_id=a.id, numero_processo="3", tribunal="tse", vinculo_status="confirmado"),
        ProcessoJudicial(politico_id=b.id, numero_processo="4", tribunal="trf1", vinculo_status="confirmado"),
        # Sem identidade confirmada: não entram no ranking
        ProcessoJudicial(politico_id=b.id, numero_processo="5", tribunal="stj", vinculo_status="nome_apenas"),
        ProcessoJudicial(politico_id=b.id, numero_processo="6", tribunal="stj"),
    ])
    await db_session.commit()

    data = (await async_client.get("/rankings/processos")).json()
    assert [(d["nome"], d["total_processos"], d["tribunais"]) for d in data] == [("A", 3, 2), ("B", 1, 1)]


@pytest.mark.asyncio
async def test_financiamento_usa_a_campanha_mais_recente(async_client: AsyncClient, db_session):
    a, b = await _politicos(db_session, ("A", "deputado", "PT"), ("B", "deputado", "PL"))
    db_session.add_all([
        FinanciamentoCampanha(politico_id=a.id, ano_eleicao=2018, total_receitas=9_000_000),
        FinanciamentoCampanha(politico_id=a.id, ano_eleicao=2022, total_receitas=1_000_000, total_despesas=900_000),
        FinanciamentoCampanha(politico_id=b.id, ano_eleicao=2022, total_receitas=2_000_000),
        # 2026 ainda sem contas entregues não esconde a campanha de 2022
        FinanciamentoCampanha(politico_id=b.id, ano_eleicao=2026, total_receitas=None),
    ])
    await db_session.commit()

    data = (await async_client.get("/rankings/financiamento")).json()
    assert [(d["nome"], d["ano_eleicao"], d["total_receitas"], d["total_despesas"]) for d in data] == [
        ("B", 2022, 2_000_000, None), ("A", 2022, 1_000_000, 900_000)]
