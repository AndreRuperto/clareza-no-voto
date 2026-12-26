"""A rotina diária da Câmara relê o ano anterior de janeiro a março (banca de 26/12/2026, ADR 009).

Antes, só o ano corrente era relido: nota de dezembro lançada em janeiro nunca entrava,
e o total do ano fechado ficava diferente do da Câmara.
"""
from datetime import date

import pytest
from sqlalchemy import select

import app.workers.sync_gastos as sg
from app.models.gasto import Gasto
from app.models.politico import Politico
from tests.conftest import TestAsyncSession


def _raw(doc, dia):
    return {
        "dataDocumento": f"{dia}T00:00:00",
        "valorDocumento": doc,
        "valorLiquido": doc,
        "valorGlosa": 0.0,
        "tipoDespesa": "COMBUSTÍVEIS E LUBRIFICANTES.",
        "nomeFornecedor": "POSTO TREVO",
        "cnpjCpfFornecedor": "33210337000182",
        "urlDocumento": f"http://www.camara.leg.br/cota-parlamentar/nota-fiscal-eletronica?ideDocumentoFiscal={dia}",
        "ano": int(dia[:4]),
        "mes": int(dia[5:7]),
    }


async def _deputado() -> int:
    async with TestAsyncSession() as db:
        dep = Politico(nome="Deputado", cargo_atual="deputado", id_externo_camara="220544")
        db.add(dep)
        await db.commit()
        return dep.id


def _camara(monkeypatch, hoje: date, por_ano: dict[int, list[dict]]) -> list[int]:
    pedidos: list[int] = []

    async def fetch(id_externo, ano):
        pedidos.append(ano)
        return por_ano.get(ano, [])

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    monkeypatch.setattr(sg, "_hoje", lambda: hoje)
    return pedidos


async def _gastos():
    async with TestAsyncSession() as db:
        return sorted((await db.execute(select(Gasto.data, Gasto.valor))).all())


@pytest.mark.parametrize("hoje, anos", [
    (date(2027, 1, 1), [2026, 2027]),
    (date(2027, 3, 31), [2026, 2027]),
    (date(2027, 4, 1), [2027]),
    (date(2026, 12, 31), [2026]),
])
def test_anos_a_reler(monkeypatch, hoje, anos):
    monkeypatch.setattr(sg, "_hoje", lambda: hoje)
    assert sg._anos_a_reler() == anos


async def test_em_janeiro_a_nota_de_dezembro_do_ano_anterior_entra(monkeypatch):
    await _deputado()
    pedidos = _camara(monkeypatch, date(2027, 1, 15), {
        2026: [_raw(450.0, "2026-12-20")],
        2027: [_raw(100.0, "2027-01-05")],
    })

    await sg._sync_gastos_camara()

    assert pedidos == [2026, 2027]
    assert await _gastos() == [(date(2026, 12, 20), 450.0), (date(2027, 1, 5), 100.0)]


async def test_em_lotes_o_ano_anterior_tambem_entra(monkeypatch):
    await _deputado()
    _camara(monkeypatch, date(2027, 1, 15), {2026: [_raw(450.0, "2026-12-20")]})

    await sg._sync_gastos_batch(offset=0, limit=50)

    assert await _gastos() == [(date(2026, 12, 20), 450.0)]


async def test_em_julho_so_o_ano_corrente_e_relido(monkeypatch):
    await _deputado()
    pedidos = _camara(monkeypatch, date(2027, 7, 10), {2026: [_raw(450.0, "2026-12-20")]})

    await sg._sync_gastos_camara()

    assert pedidos == [2027]
    assert await _gastos() == []


async def test_falha_no_ano_anterior_nao_impede_o_ano_corrente(monkeypatch):
    import httpx

    await _deputado()
    pedidos: list[int] = []

    async def fetch(id_externo, ano):
        pedidos.append(ano)
        if ano == 2026:
            raise httpx.ConnectError("fora do ar")
        return [_raw(100.0, "2027-01-05")]

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    monkeypatch.setattr(sg, "_hoje", lambda: date(2027, 1, 15))

    with pytest.raises(sg.ConsultasFalharam):
        await sg._sync_gastos_camara()

    assert pedidos == [2026, 2027]
    assert await _gastos() == [(date(2027, 1, 5), 100.0)]
