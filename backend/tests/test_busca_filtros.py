import pytest

from app.models.politico import Politico


async def _semear(db_session):
    db_session.add_all([
        Politico(nome="Ana Souza", cargo_atual="deputado", partido="PT", estado="SP"),
        Politico(nome="Bruno Lima", cargo_atual="deputado", partido="PL", estado="SP"),
        Politico(nome="Carla Dias", cargo_atual="senador", partido="PT", estado="BA"),
        Politico(nome="Davi Rocha", cargo_atual="vereador", partido="MDB", estado="SP", municipio="Campinas"),
    ])
    await db_session.commit()


@pytest.mark.asyncio
async def test_total_segue_os_filtros(async_client, db_session):
    await _semear(db_session)
    assert (await async_client.get("/politicos/total")).json() == {"total": 4}
    assert (await async_client.get("/politicos/total?estado=SP")).json() == {"total": 3}
    assert (await async_client.get("/politicos/total?estado=SP&partido=PT")).json() == {"total": 1}
    assert (await async_client.get("/politicos/total?nome=dias")).json() == {"total": 1}


@pytest.mark.asyncio
async def test_opcoes_traz_cargos_e_partidos_com_contagem(async_client, db_session):
    await _semear(db_session)
    r = await async_client.get("/politicos/opcoes")
    assert r.status_code == 200
    dados = r.json()
    assert {"valor": "deputado", "total": 2} in dados["cargos"]
    assert dados["partidos"][0] == {"valor": "PT", "total": 2}


@pytest.mark.asyncio
async def test_paginas_nao_repetem_ninguem(async_client, db_session):
    await _semear(db_session)
    p1 = (await async_client.get("/politicos?per_page=2&page=1")).json()
    p2 = (await async_client.get("/politicos?per_page=2&page=2")).json()
    nomes = [p["nome"] for p in p1 + p2]
    assert nomes == ["Ana Souza", "Bruno Lima", "Carla Dias", "Davi Rocha"]
