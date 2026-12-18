"""Datas digitadas errado no Senado: a despesa conta no ano que o Senado informa."""
from datetime import date

import pytest
from sqlalchemy import select

from app.models.gasto import Gasto
from app.models.politico import Politico
from app.schemas.gasto import GastoResponse
from app.services.gastos_atipicos import recalcular_atipicos
from app.services.politico_detail_service import get_gastos
from tests.conftest import TestAsyncSession


def _resposta(data, ano):
    return GastoResponse(id=1, politico_id=1, data=data, valor=10.0, ano_competencia=ano)


def test_data_suspeita_so_quando_nao_combina_com_o_ano():
    assert _resposta(date(202, 2, 24), 2025).data_suspeita
    assert _resposta(date(1965, 10, 19), 2026).data_suspeita
    assert _resposta(date(2099, 1, 1), 2099).data_suspeita            # data que ainda não chegou
    assert not _resposta(date(2024, 12, 16), 2025).data_suspeita      # dezembro reembolsado no ano seguinte
    assert not _resposta(date(2025, 3, 1), 2025).data_suspeita
    assert not _resposta(date(202, 2, 24), None).data_suspeita        # sem competência não há com o que comparar


class _Resposta:
    status_code = 200

    def __init__(self, dados):
        self._dados = dados

    def json(self):
        return self._dados


class _Cliente:
    dados: list = []

    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get(self, url):
        return _Resposta(self.dados)


@pytest.mark.asyncio
async def test_carga_do_senado_guarda_e_completa_o_ano_informado(monkeypatch):
    import app.core.database as database
    from app.workers import sync_gastos_senado as carga

    async with TestAsyncSession() as db:
        sen = Politico(nome="Marcos Teste", cargo_atual="senador", id_externo_senado="99")
        db.add(sen)
        await db.flush()
        # gravada antes da correção, sem ano de competência
        db.add(Gasto(politico_id=sen.id, data=date(202, 2, 24), valor=6000.0, fornecedor="ESDRAS", categoria="Aluguel"))
        await db.commit()
        sen_id = sen.id

    _Cliente.dados = [
        {"codSenador": 99, "nomeSenador": "MARCOS TESTE", "data": "0202-02-24", "ano": 2025, "mes": 2,
         "fornecedor": "ESDRAS", "valorReembolsado": 6000, "tipoDespesa": "Aluguel"},
        {"codSenador": 99, "nomeSenador": "MARCOS TESTE", "data": "1965-10-19", "ano": 2025, "mes": 10,
         "fornecedor": "POSTO", "valorReembolsado": 139.38, "tipoDespesa": "Combustível"},
    ]
    monkeypatch.setattr(carga.httpx, "AsyncClient", _Cliente)
    monkeypatch.setattr(database, "async_session", TestAsyncSession)

    assert await carga._sync_gastos_senado(ano=2025) == 1

    async with TestAsyncSession() as db:
        gastos = (await db.execute(select(Gasto).where(Gasto.politico_id == sen_id))).scalars().all()
        assert sorted((g.data.year, g.ano_competencia) for g in gastos) == [(202, 2025), (1965, 2025)]
        # filtro de ano da ficha: as duas contam em 2025, nenhuma no ano da data
        assert (await get_gastos(db, sen_id, ano=2025))["resumo"]["quantidade"] == 2
        assert (await get_gastos(db, sen_id, ano=1965))["resumo"]["quantidade"] == 0


@pytest.mark.asyncio
async def test_despesas_iguais_no_mesmo_dia_contam_separadas(monkeypatch):
    import app.core.database as database
    from app.workers import sync_gastos_senado as carga

    async with TestAsyncSession() as db:
        sen = Politico(nome="Taxi Teste", cargo_atual="senador", id_externo_senado="98")
        db.add(sen)
        await db.flush()
        # um dos três táxis já estava gravado de uma carga anterior
        db.add(Gasto(politico_id=sen.id, data=date(2025, 5, 2), valor=50.0, fornecedor="TAXI", categoria="Táxi",
                     ano_competencia=2025))
        await db.commit()
        sen_id = sen.id

    taxi = {"codSenador": 98, "nomeSenador": "TAXI TESTE", "data": "2025-05-02", "ano": 2025, "mes": 5,
            "fornecedor": "TAXI", "valorReembolsado": 50, "tipoDespesa": "Táxi"}
    _Cliente.dados = [dict(taxi), dict(taxi), dict(taxi)]
    monkeypatch.setattr(carga.httpx, "AsyncClient", _Cliente)
    monkeypatch.setattr(database, "async_session", TestAsyncSession)

    assert await carga._sync_gastos_senado(ano=2025) == 2
    # rodar de novo não duplica
    assert await carga._sync_gastos_senado(ano=2025) == 0
    async with TestAsyncSession() as db:
        valores = (await db.execute(select(Gasto.valor).where(Gasto.politico_id == sen_id))).scalars().all()
    assert sorted(valores) == [50.0, 50.0, 50.0]


@pytest.mark.asyncio
async def test_falha_da_api_do_senado_levanta_erro(monkeypatch):
    # devolver 0 fazia o passo contar como ok e a rotina terminar "sucesso" sem os gastos do Senado
    import app.core.database as database
    from app.workers import sync_gastos_senado as carga

    class _Fora(_Resposta):
        status_code = 503

    class _ClienteFora(_Cliente):
        async def get(self, url):
            return _Fora([])

    monkeypatch.setattr(carga.httpx, "AsyncClient", _ClienteFora)
    monkeypatch.setattr(database, "async_session", TestAsyncSession)
    with pytest.raises(RuntimeError, match="503"):
        await carga._sync_gastos_senado(ano=2025)


@pytest.mark.asyncio
async def test_marcacao_compara_pelo_ano_informado():
    async with TestAsyncSession() as db:
        sen = Politico(nome="Sen", cargo_atual="senador", id_externo_senado="7")
        db.add(sen)
        await db.flush()
        db.add_all([Gasto(politico_id=sen.id, data=date(2025, 3, 1), valor=100.0 + i, categoria="C",
                          ano_competencia=2025) for i in range(199)])
        # data errada (0202), mas a despesa é de 2025: entra no grupo de 2025 e é a maior dele
        db.add(Gasto(politico_id=sen.id, data=date(202, 2, 24), valor=9000.0, categoria="C", ano_competencia=2025))
        await db.commit()
        assert await recalcular_atipicos(db) == 2
        marcadas = (await db.execute(select(Gasto.valor).where(Gasto.flag_atipico.is_(True)))).scalars().all()
        assert sorted(marcadas) == [298.0, 9000.0]


async def test_indicador_conta_data_errada_pelo_ano_informado(async_client):
    async with TestAsyncSession() as db:
        sen = Politico(nome="Sen A", cargo_atual="senador", id_externo_senado="11", estado="RO")
        outro = Politico(nome="Sen B", cargo_atual="senador", id_externo_senado="12", estado="RO")
        db.add_all([sen, outro])
        await db.flush()
        db.add_all([Gasto(politico_id=outro.id, data=date(2025, 3, 1), valor=100.0 + i, categoria="C",
                          ano_competencia=2025) for i in range(199)])
        # data digitada errada (0202): só entra no período de 2025 pelo ano informado
        db.add(Gasto(politico_id=sen.id, data=date(202, 2, 24), valor=9000.0, categoria="C", ano_competencia=2025))
        # dezembro de 2024 reembolsado em 2025: data plausível, continua valendo a data
        db.add(Gasto(politico_id=sen.id, data=date(2024, 12, 20), valor=50.0, categoria="C", ano_competencia=2025))
        await db.commit()
        await recalcular_atipicos(db)
        sen_id = sen.id

    async def atipicos(periodo):
        r = await async_client.get(f"/politicos/{sen_id}/indicadores-mandato?periodo={periodo}")
        return {i["chave"]: i for i in r.json()["indicadores"]}["gastos_atipicos"]

    ind = await atipicos("ano:2025")
    assert ind["valor"] == 1.0 and ind["detalhe"]["valor_total"] == 9000.0
    assert (await atipicos("ano:2024"))["detalhe"]["valor_total"] == 0.0     # só o de dezembro, não marcado
    assert (await atipicos("mandato"))["valor"] == 1.0


async def test_rotina_diaria_rele_todos_os_anos_do_senado(monkeypatch):
    from datetime import date as d

    from app.services import sync_jobs
    from app.workers import sync_gastos, sync_gastos_senado

    anos = []

    async def senado(ano):
        anos.append(ano)
        return 0

    async def nada(*a, **k):
        return 0

    async def passo(nome, fn):
        await fn()

    monkeypatch.setattr(sync_gastos_senado, "_sync_gastos_senado", senado)
    monkeypatch.setattr(sync_gastos, "_sync_gastos_batch", nada)
    monkeypatch.setattr(sync_jobs, "_marcar_atipicos", nada)
    import app.core.database as database
    monkeypatch.setattr(database, "async_session", TestAsyncSession)
    await sync_jobs._gastos(passo)
    assert anos == list(range(2023, d.today().year + 1))
