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
    total = lambda url: async_client.get(url)  # noqa: E731
    assert (await total("/politicos/total")).json()["total"] == 4
    assert (await total("/politicos/total?estado=SP")).json() == {
        "total": 3, "por_cargo": {"deputado": 2, "vereador": 1},
    }
    assert (await total("/politicos/total?estado=SP&partido=PT")).json()["total"] == 1
    assert (await total("/politicos/total?nome=dias")).json() == {"total": 1, "por_cargo": {"senador": 1}}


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
    # senadores, depois deputados, depois os demais; alfabética dentro de cada grupo
    assert nomes == ["Carla Dias", "Ana Souza", "Bruno Lima", "Davi Rocha"]


async def test_lista_sem_cargo_traz_congresso_antes_dos_vereadores(async_client, make_politico):
    await make_politico(nome="Ana Vereadora Bahia", cargo_atual="vereador", estado="BA")
    await make_politico(nome="Zeca Deputado", cargo_atual="deputado", estado="BA")
    await make_politico(nome="Bia Senadora", cargo_atual="senador", estado="BA")
    nomes = [p["nome"] for p in (await async_client.get("/politicos", params={"estado": "BA"})).json()]
    assert nomes == ["Bia Senadora", "Zeca Deputado", "Ana Vereadora Bahia"]
