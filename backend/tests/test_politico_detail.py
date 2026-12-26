from datetime import date

import pytest

from app.models.etica import ApontamentoEtico
from app.models.gasto import Gasto
from app.models.indicador import IndicadorImpacto
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.promessa import Promessa
from app.models.votacao import Votacao, VotoPolitico


@pytest.mark.asyncio
async def test_get_votacoes(async_client, db_session):
    p = Politico(nome="Test Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    v = Votacao(data=date(2024, 1, 15), descricao="PL 123", casa="camara")
    db_session.add(v)
    await db_session.commit()
    await db_session.refresh(v)

    vp = VotoPolitico(politico_id=p.id, votacao_id=v.id, voto="sim")
    db_session.add(vp)
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/votacoes")
    assert response.status_code == 200
    data = response.json()["itens"]
    assert len(data) == 1
    assert data[0]["descricao"] == "PL 123"
    assert data[0]["casa"] == "camara"


@pytest.mark.asyncio
async def test_get_votacoes_multiple(async_client, db_session):
    p = Politico(nome="Multi Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    v1 = Votacao(data=date(2024, 1, 10), descricao="PL A", casa="camara")
    v2 = Votacao(data=date(2024, 2, 20), descricao="PL B", casa="senado")
    db_session.add_all([v1, v2])
    await db_session.commit()
    await db_session.refresh(v1)
    await db_session.refresh(v2)

    db_session.add_all([
        VotoPolitico(politico_id=p.id, votacao_id=v1.id, voto="sim"),
        VotoPolitico(politico_id=p.id, votacao_id=v2.id, voto="nao"),
    ])
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/votacoes")
    assert response.status_code == 200
    data = response.json()["itens"]
    assert len(data) == 2
    # Ordered by date desc
    assert data[0]["descricao"] == "PL B"
    assert data[1]["descricao"] == "PL A"


@pytest.mark.asyncio
async def test_get_gastos(async_client, db_session):
    p = Politico(nome="Test Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    g = Gasto(politico_id=p.id, data=date(2024, 3, 1), valor=1500.50, categoria="alimentacao")
    db_session.add(g)
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/gastos")
    assert response.status_code == 200
    data = response.json()["itens"]
    assert len(data) == 1
    assert data[0]["valor"] == 1500.50
    assert data[0]["categoria"] == "alimentacao"


@pytest.mark.asyncio
async def test_get_gastos_filter_categoria(async_client, db_session):
    p = Politico(nome="Filter Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    db_session.add_all([
        Gasto(politico_id=p.id, data=date(2024, 1, 1), valor=100.0, categoria="alimentacao"),
        Gasto(politico_id=p.id, data=date(2024, 2, 1), valor=200.0, categoria="transporte"),
    ])
    await db_session.commit()

    response = await async_client.get(
        f"/politicos/{p.id}/gastos", params={"categoria": "alimentacao"}
    )
    assert response.status_code == 200
    data = response.json()["itens"]
    assert len(data) == 1
    assert data[0]["categoria"] == "alimentacao"


@pytest.mark.asyncio
async def test_get_gastos_filter_data(async_client, db_session):
    p = Politico(nome="Date Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    db_session.add_all([
        Gasto(politico_id=p.id, data=date(2024, 1, 15), valor=100.0),
        Gasto(politico_id=p.id, data=date(2024, 3, 15), valor=200.0),
        Gasto(politico_id=p.id, data=date(2024, 6, 15), valor=300.0),
    ])
    await db_session.commit()

    response = await async_client.get(
        f"/politicos/{p.id}/gastos",
        params={"data_inicio": "2024-02-01", "data_fim": "2024-05-01"},
    )
    assert response.status_code == 200
    data = response.json()["itens"]
    assert len(data) == 1
    assert data[0]["valor"] == 200.0


@pytest.mark.asyncio
async def test_get_presenca(async_client, db_session):
    p = Politico(nome="Test Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    pr = Presenca(politico_id=p.id, data=date(2024, 2, 10), presente=True)
    db_session.add(pr)
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/presenca")
    assert response.status_code == 200
    data = response.json()["itens"]
    assert len(data) == 1
    assert data[0]["presente"] is True


@pytest.mark.asyncio
async def test_get_presenca_ordered_by_date(async_client, db_session):
    p = Politico(nome="Order Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    db_session.add_all([
        Presenca(politico_id=p.id, data=date(2024, 1, 5), presente=True),
        Presenca(politico_id=p.id, data=date(2024, 3, 10), presente=False),
    ])
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/presenca")
    assert response.status_code == 200
    data = response.json()["itens"]
    assert len(data) == 2
    # Ordered by date desc
    assert data[0]["data"] == "2024-03-10"
    assert data[1]["data"] == "2024-01-05"


@pytest.mark.asyncio
async def test_get_promessas(async_client, db_session):
    p = Politico(nome="Test Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    pm = Promessa(politico_id=p.id, texto="Reduzir impostos", categoria="economia")
    db_session.add(pm)
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/promessas")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["texto"] == "Reduzir impostos"
    assert data[0]["status"] == "impossivel_avaliar"


@pytest.mark.asyncio
async def test_get_etica(async_client, db_session):
    p = Politico(nome="Test Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    ae = ApontamentoEtico(politico_id=p.id, tipo="investigacao", descricao="Investigacao X")
    db_session.add(ae)
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/etica")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["tipo"] == "investigacao"
    assert data[0]["status"] == "em_andamento"
    assert data[0]["conferido"] is True


@pytest.mark.asyncio
async def test_etica_de_curadoria_em_massa_sai_rotulada_como_nao_conferida(async_client, db_session):
    """Banca de 26/12/2026: registro de carga em massa não pode sair igual a um conferido (ADR 008)."""
    p = Politico(nome="Test Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    db_session.add_all([
        ApontamentoEtico(politico_id=p.id, tipo="a", verificado_por="curadoria_em_massa"),
        ApontamentoEtico(politico_id=p.id, tipo="b", verificado_por="curadoria_manual"),
        ApontamentoEtico(politico_id=p.id, tipo="c", verificado_por="sync_etica_camara"),
        ApontamentoEtico(politico_id=p.id, tipo="d", verificado_por="Fulano Admin"),
        ApontamentoEtico(politico_id=p.id, tipo="e"),
    ])
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/etica")

    assert response.status_code == 200
    assert {r["tipo"]: r["conferido"] for r in response.json()} == {
        "a": False, "b": True, "c": True, "d": True, "e": True,
    }


@pytest.mark.asyncio
async def test_get_indicadores(async_client, db_session):
    p = Politico(nome="Test Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    ind = IndicadorImpacto(nome="IDEB", valor=5.5, ano=2023, uf="SP")
    db_session.add(ind)
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/indicadores")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["nome"] == "IDEB"
    assert data[0]["valor"] == 5.5


@pytest.mark.asyncio
async def test_get_indicadores_filters_by_uf(async_client, db_session):
    p = Politico(nome="SP Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    db_session.add_all([
        IndicadorImpacto(nome="IDEB", valor=5.5, ano=2023, uf="SP"),
        IndicadorImpacto(nome="IDEB", valor=4.0, ano=2023, uf="RJ"),
    ])
    await db_session.commit()

    response = await async_client.get(f"/politicos/{p.id}/indicadores")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["uf"] == "SP"


@pytest.mark.asyncio
async def test_get_indicadores_nonexistent_politico(async_client, db_session):
    response = await async_client.get("/politicos/9999/indicadores")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_empty_sub_resources(async_client, db_session):
    p = Politico(nome="Empty Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)

    for endpoint in ["votacoes", "gastos", "presenca", "promessas", "etica", "indicadores"]:
        response = await async_client.get(f"/politicos/{p.id}/{endpoint}")
        assert response.status_code == 200
        corpo = response.json()
        if endpoint in ("votacoes", "gastos", "presenca"):
            assert corpo["itens"] == [] and corpo["total"] == 0
        else:
            assert corpo == []


@pytest.mark.asyncio
async def test_gastos_paginados_com_resumo_do_filtro_inteiro(async_client, db_session):
    p = Politico(nome="Pag Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    db_session.add_all([
        Gasto(politico_id=p.id, data=date(2024, 1, d), valor=float(d * 10), categoria="a" if d % 2 else "b")
        for d in range(1, 6)
    ])
    await db_session.commit()

    r = await async_client.get(f"/politicos/{p.id}/gastos", params={"page": 2, "per_page": 2})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total"] == 5
    assert [g["valor"] for g in corpo["itens"]] == [30.0, 20.0]
    assert corpo["resumo"]["quantidade"] == 5
    assert corpo["resumo"]["valor_total"] == 150.0
    assert corpo["resumo"]["mediana"] == 30.0
    assert corpo["resumo"]["meses_com_gasto"] == 1
    assert corpo["resumo"]["por_categoria"][0] == {"categoria": "a", "valor": 90.0}


@pytest.mark.asyncio
async def test_votacoes_paginadas_com_contagem_de_todos(async_client, db_session):
    p = Politico(nome="Vot Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    vs = [Votacao(data=date(2024, 1, d), descricao=f"PL {d}", casa="camara") for d in range(1, 4)]
    db_session.add_all(vs)
    await db_session.commit()
    for v, voto in zip(vs, ["Sim", "Não", "Obstrução"], strict=False):
        db_session.add(VotoPolitico(politico_id=p.id, votacao_id=v.id, voto=voto))
    await db_session.commit()

    corpo = (await async_client.get(f"/politicos/{p.id}/votacoes", params={"per_page": 1})).json()
    assert corpo["total"] == 3
    assert len(corpo["itens"]) == 1
    assert corpo["itens"][0]["descricao"] == "PL 3"
    assert corpo["resumo"]["por_voto"] == {"sim": 1, "nao": 1, "abstencao": 0, "outro": 1}


@pytest.mark.asyncio
async def test_presenca_resumo(async_client, db_session):
    p = Politico(nome="Pres Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    db_session.add_all([
        Presenca(politico_id=p.id, data=date(2024, 1, d), presente=d != 2) for d in range(1, 4)
    ])
    await db_session.commit()
    corpo = (await async_client.get(f"/politicos/{p.id}/presenca", params={"per_page": 2})).json()
    assert corpo["total"] == 3
    assert len(corpo["itens"]) == 2
    assert corpo["resumo"] == {"presentes": 2, "faltas": 1}


@pytest.mark.asyncio
@pytest.mark.parametrize("recurso", [
    "gastos", "votacoes", "presenca", "noticias", "promessas", "etica", "indicadores",
    "indicadores-mandato", "financiamento", "emendas", "processos", "redes-sociais",
])
async def test_subrecurso_de_politico_inexistente_da_404(async_client, recurso):
    r = await async_client.get(f"/politicos/999999/{recurso}")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_per_page_acima_do_limite_da_422(async_client, db_session):
    p = Politico(nome="Lim Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    r = await async_client.get(f"/politicos/{p.id}/gastos", params={"per_page": 5000})
    assert r.status_code == 422


async def test_toda_rota_da_ficha_tem_404():
    """Rota nova em /politicos/{id}/... sem a checagem de 404 quebra este teste."""
    from app.api.routes.politicos import FICHA, router

    ficha = [r for r in router.routes if r.path.startswith("/politicos/{politico_id}/")]
    assert len(ficha) >= 12
    assert all(set(map(id, FICHA)) <= {id(d) for d in r.dependencies} for r in ficha)


async def test_parametro_desconhecido_da_422(async_client, db_session):
    p = Politico(nome="Param", cargo_atual="deputado")
    db_session.add(p)
    await db_session.commit()
    r = await async_client.get(f"/politicos/{p.id}/noticias?ano=2024")
    assert r.status_code == 422
    assert "ano" in r.json()["detail"]
    assert (await async_client.get(f"/politicos/{p.id}/noticias?page=1")).status_code == 200


async def test_gastos_por_ano_e_resumo_do_banco(async_client, db_session):
    p = Politico(nome="Ano", cargo_atual="deputado")
    db_session.add(p)
    await db_session.flush()
    db_session.add_all([
        # competência 2024 lançada em janeiro de 2025 (conta em 2024)
        Gasto(politico_id=p.id, data=date(2025, 1, 10), valor=100.0, categoria="A", ano_competencia=2024),
        Gasto(politico_id=p.id, data=date(2024, 3, 1), valor=50.0, categoria="B", ano_competencia=2024),
        Gasto(politico_id=p.id, data=date(2024, 3, 9), valor=-20.0, categoria="A", ano_competencia=2024),
        Gasto(politico_id=p.id, data=date(2025, 2, 1), valor=999.0, categoria="A", ano_competencia=2025),
        # Senado: sem competência, vale o ano da data
        Gasto(politico_id=p.id, data=date(2024, 7, 1), valor=10.0, categoria="C"),
    ])
    await db_session.commit()
    r = await async_client.get(f"/politicos/{p.id}/gastos?ano=2024")
    assert r.status_code == 200
    corpo = r.json()
    resumo = corpo["resumo"]
    assert corpo["total"] == 4
    assert resumo["valor_total"] == 140.0
    assert resumo["mediana"] == 30.0  # (10 + 50) / 2
    assert resumo["meses_com_gasto"] == 3  # 2025-01, 2024-03, 2024-07
    assert resumo["por_categoria"] == [
        {"categoria": "A", "valor": 80.0}, {"categoria": "B", "valor": 50.0}, {"categoria": "C", "valor": 10.0},
    ]
