"""Consulta à Câmara que falha não pode sumir em silêncio.

Em 01/12/2026, 20 de 40 deputados da amostra estavam sem nenhum gasto de 2025 em produção, embora a
API da Câmara tivesse de 300 a 600 lançamentos de 2025 para cada um: o job pulava o deputado
cuja consulta falhava e terminava "ok".
"""
from datetime import date

import httpx
import pytest
from sqlalchemy import select

import app.workers.sync_gastos as sg
from app.models.gasto import Gasto
from app.models.politico import Politico
from tests.conftest import TestAsyncSession
from tests.test_gastos_sinal import _raw


class _Resposta:
    def __init__(self, dados, proxima=False):
        self._json = {"dados": dados, "links": [{"rel": "next", "href": "x"}] if proxima else []}

    def raise_for_status(self):
        pass

    def json(self):
        return self._json


def _cliente_falso(roteiro):
    """Cliente httpx falso: cada chamada a get() consome o próximo item do roteiro (resposta ou exceção)."""
    chamadas = []

    class Cliente:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, params=None):
            chamadas.append(dict(params or {}))
            item = roteiro.pop(0)
            if isinstance(item, Exception):
                raise item
            return item

    return Cliente, chamadas


async def _sem_espera(_):
    return None


async def test_consulta_tenta_de_novo_depois_de_erro_passageiro(monkeypatch):
    Cliente, chamadas = _cliente_falso([
        httpx.ReadTimeout("lento"),
        _Resposta([_raw(10.0, 10.0)], proxima=True),
        httpx.ConnectError("caiu"),
        _Resposta([_raw(20.0, 20.0)]),
    ])
    monkeypatch.setattr(sg.httpx, "AsyncClient", Cliente)
    monkeypatch.setattr(sg.asyncio, "sleep", _sem_espera)

    gastos = await sg.fetch_gastos_deputado("220544", 2025)

    assert [g["valorDocumento"] for g in gastos] == [10.0, 20.0]
    assert [c["pagina"] for c in chamadas] == [1, 1, 2, 2]


async def test_consulta_desiste_depois_de_tres_tentativas(monkeypatch):
    Cliente, chamadas = _cliente_falso([httpx.ReadTimeout("lento")] * 3)
    monkeypatch.setattr(sg.httpx, "AsyncClient", Cliente)
    monkeypatch.setattr(sg.asyncio, "sleep", _sem_espera)

    with pytest.raises(httpx.ReadTimeout):
        await sg.fetch_gastos_deputado("220544", 2025)
    assert len(chamadas) == 3


async def test_falha_grava_os_outros_e_avisa_quem_ficou_de_fora(monkeypatch):
    async with TestAsyncSession() as db:
        ok = Politico(nome="Consegue", cargo_atual="deputado", id_externo_camara="1")
        falha = Politico(nome="Falha", cargo_atual="deputado", id_externo_camara="2")
        db.add_all([ok, falha])
        await db.commit()
        ok_id = ok.id

    async def fetch(id_externo, ano):
        if id_externo == "2":
            raise httpx.ReadTimeout("lento")
        return [_raw(589.0, 589.0, dia="2025-01-05")]

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    with pytest.raises(sg.ConsultasFalharam) as erro:
        await sg._corrigir_sinal_gastos_camara(2025, offset=0, limit=50)

    assert erro.value.ids == ["2"]
    assert "2025" in str(erro.value) and "1 de 2" in str(erro.value)
    async with TestAsyncSession() as db:
        gravados = (await db.execute(select(Gasto.politico_id, Gasto.data, Gasto.valor))).all()
    assert gravados == [(ok_id, date(2025, 1, 5), 589.0)]
