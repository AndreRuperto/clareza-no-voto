import pytest
from httpx import AsyncClient

from app.models.politico import Politico


@pytest.mark.asyncio
async def test_list_politicos_empty(async_client: AsyncClient):
    response = await async_client.get("/politicos")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_list_politicos_with_data(async_client: AsyncClient, db_session):
    p = Politico(nome="Maria Silva", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()

    response = await async_client.get("/politicos")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["nome"] == "Maria Silva"


@pytest.mark.asyncio
async def test_get_politico_detail(async_client: AsyncClient, db_session):
    p = Politico(nome="Joao Santos", cargo_atual="senador", partido="PSDB", estado="MG")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    response = await async_client.get(f"/politicos/{p.id}")
    assert response.status_code == 200
    assert response.json()["nome"] == "Joao Santos"


@pytest.mark.asyncio
async def test_get_politico_not_found(async_client: AsyncClient):
    response = await async_client.get("/politicos/9999")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_search_politicos(async_client: AsyncClient, db_session):
    p = Politico(nome="Ana Oliveira", cargo_atual="deputado", partido="MDB", estado="RJ")
    db_session.add(p)
    await db_session.commit()

    response = await async_client.get("/busca?q=Ana")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["nome"] == "Ana Oliveira"


@pytest.mark.asyncio
async def test_filter_politicos_by_partido(async_client: AsyncClient, db_session):
    p1 = Politico(nome="Dep 1", cargo_atual="deputado", partido="PT", estado="SP")
    p2 = Politico(nome="Dep 2", cargo_atual="deputado", partido="PSDB", estado="MG")
    db_session.add_all([p1, p2])
    await db_session.commit()

    response = await async_client.get("/politicos?partido=PT")
    assert response.status_code == 200
    data = response.json()
    assert all(p["partido"] == "PT" for p in data)


@pytest.mark.asyncio
async def test_search_too_short(async_client: AsyncClient):
    response = await async_client.get("/busca?q=t")
    assert response.status_code == 422
