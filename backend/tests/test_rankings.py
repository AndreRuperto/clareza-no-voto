from datetime import date

import pytest
from httpx import AsyncClient

from app.models.gasto import Gasto
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.votacao import Votacao


@pytest.mark.asyncio
async def test_ranking_gastos_empty(async_client: AsyncClient):
    response = await async_client.get("/rankings/gastos")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_ranking_gastos_with_data(async_client: AsyncClient, db_session):
    p1 = Politico(nome="Gastador", cargo_atual="deputado", partido="PT", estado="SP")
    p2 = Politico(nome="Economico", cargo_atual="deputado", partido="PSDB", estado="MG")
    db_session.add_all([p1, p2])
    await db_session.commit()
    await db_session.refresh(p1)
    await db_session.refresh(p2)

    db_session.add_all([
        Gasto(politico_id=p1.id, data=date(2024, 1, 1), valor=10000.0),
        Gasto(politico_id=p1.id, data=date(2024, 2, 1), valor=5000.0),
        Gasto(politico_id=p2.id, data=date(2024, 1, 1), valor=3000.0),
    ])
    await db_session.commit()

    response = await async_client.get("/rankings/gastos")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["nome"] == "Gastador"
    assert data[0]["total_gastos"] == 15000.0


@pytest.mark.asyncio
async def test_ranking_presenca_ordena_por_percentual(async_client: AsyncClient, db_session):
    muitas = Politico(nome="Muitas sessoes", cargo_atual="deputado", partido="PT", estado="SP")
    poucas = Politico(nome="Poucas sessoes", cargo_atual="deputado", partido="PL", estado="RJ")
    db_session.add_all([muitas, poucas])
    await db_session.commit()
    await db_session.refresh(muitas)
    await db_session.refresh(poucas)
    # muitas: 10 de 20 (50%); poucas: 5 de 5 (100%)
    for i in range(20):
        db_session.add(Presenca(politico_id=muitas.id, sessao_id=f"m{i}", data=date(2024, 1, 1), presente=i < 10))
    for i in range(5):
        db_session.add(Presenca(politico_id=poucas.id, sessao_id=f"p{i}", data=date(2024, 1, 1), presente=True))
    await db_session.commit()

    data = (await async_client.get("/rankings/presenca")).json()
    assert [d["nome"] for d in data] == ["Poucas sessoes", "Muitas sessoes"]


@pytest.mark.asyncio
async def test_ranking_presenca_empty(async_client: AsyncClient):
    response = await async_client.get("/rankings/presenca")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_ranking_presenca_with_data(async_client: AsyncClient, db_session):
    p = Politico(nome="Presente", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    db_session.add_all([
        Presenca(politico_id=p.id, data=date(2024, 1, 1), presente=True),
        Presenca(politico_id=p.id, data=date(2024, 1, 2), presente=True),
        Presenca(politico_id=p.id, data=date(2024, 1, 3), presente=False),
    ])
    await db_session.commit()

    response = await async_client.get("/rankings/presenca")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["total_sessoes"] == 3
    assert data[0]["presencas"] == 2
    assert data[0]["percentual"] == 66.7


@pytest.mark.asyncio
async def test_destaques_empty(async_client: AsyncClient):
    response = await async_client.get("/destaques")
    assert response.status_code == 200
    data = response.json()
    assert data["top_gastador"] is None
    assert data["mais_faltoso"] is None
    assert data["votacao_recente"] is None


@pytest.mark.asyncio
async def test_destaques_with_data(async_client: AsyncClient, db_session):
    p = Politico(nome="Destaque", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    db_session.add(Gasto(politico_id=p.id, data=date(2024, 1, 1), valor=50000.0))
    db_session.add(Presenca(politico_id=p.id, data=date(2024, 1, 1), presente=False))
    db_session.add(Votacao(data=date(2024, 1, 15), descricao="PL importante", casa="camara", resultado="aprovado"))
    await db_session.commit()

    response = await async_client.get("/destaques")
    assert response.status_code == 200
    data = response.json()
    assert data["top_gastador"] is not None
    assert data["mais_faltoso"] is not None
    assert data["votacao_recente"] is not None


@pytest.mark.asyncio
async def test_ranking_presenca_conta_faltas_justificadas(async_client: AsyncClient, db_session):
    p = Politico(nome="Justifica", cargo_atual="senador", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    db_session.add_all([
        Presenca(politico_id=p.id, sessao_id="a", data=date(2024, 1, 1), presente=True),
        Presenca(politico_id=p.id, sessao_id="b", data=date(2024, 1, 2), presente=False, justificativa="LS"),
        Presenca(politico_id=p.id, sessao_id="c", data=date(2024, 1, 3), presente=False),
    ])
    await db_session.commit()

    data = (await async_client.get("/rankings/presenca?limit=1000")).json()
    assert data[0]["faltas_justificadas"] == 1
    assert data[0]["presencas"] == 1


@pytest.mark.asyncio
async def test_ranking_presenca_omite_ex_deputados(async_client: AsyncClient, db_session):
    atual = Politico(nome="Atual", cargo_atual="deputado", partido="PT", estado="SP")
    antigo = Politico(nome="Antigo", cargo_atual="ex-deputado", partido="PL", estado="RJ")
    db_session.add_all([atual, antigo])
    await db_session.commit()
    for p in (atual, antigo):
        await db_session.refresh(p)
        db_session.add(Presenca(politico_id=p.id, sessao_id="s1", data=date(2024, 1, 1), presente=p is atual))
    await db_session.commit()

    nomes = [d["nome"] for d in (await async_client.get("/rankings/presenca")).json()]
    assert nomes == ["Atual"]
    filtrado = (await async_client.get("/rankings/presenca?cargo=ex-deputado")).json()
    assert [d["nome"] for d in filtrado] == ["Antigo"]
