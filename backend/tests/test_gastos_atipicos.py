"""Gastos fora do padrão (ADR 006): entre as 1% maiores da categoria, na mesma Casa e no mesmo ano."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.sql.dml import Update

from app.models.gasto import Gasto
from app.models.politico import Politico
from app.services.gastos_atipicos import recalcular_atipicos
from tests.conftest import TestAsyncSession


async def _politicos(db):
    dep = Politico(nome="Dep", cargo_atual="deputado", id_externo_camara="1")
    sen = Politico(nome="Sen", cargo_atual="senador", id_externo_senado="2")
    db.add_all([dep, sen])
    await db.flush()
    return dep, sen


async def _marcados(db):
    return sorted((g.politico_id, g.categoria, g.data.year, g.valor) for g in
                  (await db.execute(select(Gasto).where(Gasto.flag_atipico.is_(True)))).scalars())


async def test_marca_o_1_por_cento_maior_da_categoria_no_ano():
    async with TestAsyncSession() as db:
        dep, sen = await _politicos(db)
        # 200 abastecimentos de R$ 100 a R$ 299 em 2025: os 2 maiores passam de 99%
        db.add_all([Gasto(politico_id=dep.id, data=date(2025, 3, 1), valor=100.0 + i, categoria="COMBUSTÍVEIS")
                    for i in range(200)])
        # mesmo valor alto noutra categoria com poucas despesas: grupo pequeno, ninguém marcado
        db.add_all([Gasto(politico_id=dep.id, data=date(2025, 3, 1), valor=50000.0, categoria="DIVULGAÇÃO")
                    for _ in range(5)])
        # outra Casa e outro ano não se misturam com o grupo
        db.add(Gasto(politico_id=sen.id, data=date(2025, 3, 1), valor=10000.0, categoria="COMBUSTÍVEIS"))
        db.add(Gasto(politico_id=dep.id, data=date(2024, 3, 1), valor=10000.0, categoria="COMBUSTÍVEIS"))
        await db.commit()
        assert await recalcular_atipicos(db) == 2
        assert await _marcados(db) == [(dep.id, "COMBUSTÍVEIS", 2025, 298.0), (dep.id, "COMBUSTÍVEIS", 2025, 299.0)]


async def test_teto_fixo_empatado_nao_marca_e_negativo_nao_entra():
    async with TestAsyncSession() as db:
        dep, _ = await _politicos(db)
        db.add_all([Gasto(politico_id=dep.id, data=date(2025, 1, 1), valor=4149.0, categoria="AUXÍLIO-MORADIA")
                    for _ in range(150)])
        db.add_all([Gasto(politico_id=dep.id, data=date(2025, 1, 1), valor=-900.0 - i, categoria="PASSAGEM")
                    for i in range(150)])
        await db.commit()
        assert await recalcular_atipicos(db) == 0


async def test_recalcular_tira_a_marcacao_que_nao_vale_mais():
    async with TestAsyncSession() as db:
        dep, _ = await _politicos(db)
        db.add(Gasto(politico_id=dep.id, data=date(2025, 1, 1), valor=1.0, categoria="X", flag_atipico=True))
        await db.commit()
        assert await recalcular_atipicos(db) == 0
        assert await _marcados(db) == []


async def test_indicador_da_ficha_conta_as_marcadas(async_client):
    async with TestAsyncSession() as db:
        dep, _ = await _politicos(db)
        dep.estado = "SP"
        outro = Politico(nome="Outro", cargo_atual="deputado", id_externo_camara="3", estado="SP")
        db.add(outro)
        await db.flush()
        db.add_all([Gasto(politico_id=outro.id, data=date(2026, 3, 1), valor=100.0 + i, categoria="C")
                    for i in range(198)])
        db.add_all([Gasto(politico_id=dep.id, data=date(2026, 3, 2), valor=v, categoria="C") for v in (900.0, 950.0)])
        await db.commit()
        await recalcular_atipicos(db)
        dep_id = dep.id
    r = await async_client.get(f"/politicos/{dep_id}/indicadores-mandato?periodo=ano:2026")
    ind = {i["chave"]: i for i in r.json()["indicadores"]}["gastos_atipicos"]
    assert ind["valor"] == 2.0 and ind["detalhe"]["valor_total"] == 1850.0


async def test_recalcular_sem_mudanca_nao_regrava_gastos(monkeypatch):
    async with TestAsyncSession() as db:
        dep, _ = await _politicos(db)
        db.add_all([
            Gasto(politico_id=dep.id, data=date(2025, 3, 1), valor=100.0 + i, categoria="X")
            for i in range(200)
        ])
        await db.commit()
        assert await recalcular_atipicos(db) == 2
        antes = await _marcados(db)

        executar = db.execute
        atualizacoes = []

        async def observar(stmt, *args, **kwargs):
            if isinstance(stmt, Update):
                atualizacoes.append(stmt)
            return await executar(stmt, *args, **kwargs)

        monkeypatch.setattr(db, "execute", observar)
        assert await recalcular_atipicos(db) == 2
        assert await _marcados(db) == antes
        assert atualizacoes == []
