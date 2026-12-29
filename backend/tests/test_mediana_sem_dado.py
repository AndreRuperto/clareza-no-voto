"""Quem não tem dado fica fora da mediana, não entra como zero, e é contado (ADR 003)."""
from datetime import date

from app.models.gasto import Gasto
from app.models.orientacao import TetoCota
from app.models.politico import Politico
from app.models.presenca import Presenca


async def _politicos(db, *dados):
    ps = [Politico(nome=n, cargo_atual=c, partido="PT", estado=uf) for n, c, uf in dados]
    db.add_all(ps)
    await db.commit()
    return ps


def _sessoes(politico, n, presente=True):
    return [Presenca(politico_id=politico.id, sessao_id=f"s{i}", data=date(2025, 3, 1 + i), presente=presente)
            for i in range(n)]


async def _indicadores(client, politico):
    r = await client.get(f"/politicos/{politico.id}/indicadores-mandato?periodo=ano:2025")
    return {i["chave"]: i for i in r.json()["indicadores"]}


async def test_ficha_conta_quem_ficou_fora_da_mediana(async_client, db_session):
    a, b, pouco, so_falta = await _politicos(
        db_session, *((n, "deputado", "SP") for n in ("A", "B", "Pouco", "SoFalta")))
    db_session.add_all([
        *_sessoes(a, 12), *_sessoes(b, 12), *_sessoes(pouco, 3), *_sessoes(so_falta, 12, presente=False),
        TetoCota(uf="SP", ano=2025, valor_mensal=1000.0),
        Gasto(politico_id=a.id, data=date(2025, 5, 1), valor=6000.0, flag_atipico=False),
    ])
    await db_session.commit()

    ind = await _indicadores(async_client, a)
    # "Pouco" tem 3 sessões; quem só tem falta gravada não estava em exercício e não é colega
    assert (ind["presenca"]["n_pares"], ind["presenca"]["n_sem_dado"]) == (2, 1)
    # B e "Pouco" não têm despesa: a mediana é a de quem tem, não a metade
    assert (ind["uso_cota"]["mediana"], ind["uso_cota"]["n_sem_dado"]) == (50.0, 2)
    # Zero de verdade (tem despesas, nenhuma atípica) continua sendo zero
    assert (ind["gastos_atipicos"]["mediana"], ind["gastos_atipicos"]["n_sem_dado"]) == (0.0, 2)


async def test_sem_despesa_gravada_nao_vira_zero_da_cota(async_client, db_session):
    a, b = await _politicos(db_session, ("A", "deputado", "SP"), ("B", "deputado", "SP"))
    db_session.add_all([TetoCota(uf="SP", ano=2025, valor_mensal=1000.0),
                        Gasto(politico_id=b.id, data=date(2025, 5, 1), valor=10.0)])
    await db_session.commit()
    cota = (await _indicadores(async_client, a))["uso_cota"]
    assert (cota["status"], cota["valor"]) == ("insuficiente", None)


async def test_universo_so_conta_quem_esta_em_exercicio_e_segue_os_filtros(async_client, db_session):
    await _politicos(db_session, ("Ana", "deputado", "SP"), ("Bia", "deputado", "BA"), ("Caio", "senador", "SP"),
                     ("Ex", "ex-deputado", "SP"), ("ExS", "ex-senador", "SP"), ("Vera", "vereador", "SP"))
    url = "/rankings/universo"
    assert (await async_client.get(url)).json() == {"deputado": 2, "senador": 1}
    assert (await async_client.get(f"{url}?uf=SP")).json() == {"deputado": 1, "senador": 1}
    assert (await async_client.get(f"{url}?cargo=senador")).json() == {"deputado": 0, "senador": 1}
    assert (await async_client.get(f"{url}?nome=bi")).json() == {"deputado": 1, "senador": 0}
