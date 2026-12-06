"""Nenhuma transação fica aberta enquanto o sync espera a API da Câmara.

Antes, o lote inteiro (até 50 deputados) rodava numa transação só: depois do primeiro deputado gravado, a
conexão ficava presa, com locks, durante cada chamada HTTP dos seguintes.
"""
from sqlalchemy import select

import app.workers.sync_gastos as sg
from app.models.gasto import Gasto
from app.models.politico import Politico
from tests.conftest import TestAsyncSession
from tests.test_gastos_sinal import _raw


async def test_nenhuma_transacao_aberta_durante_a_chamada_externa(monkeypatch):
    async with TestAsyncSession() as db:
        deps = [Politico(nome=f"D{i}", cargo_atual="deputado", id_externo_camara=str(i)) for i in range(1, 4)]
        db.add_all(deps)
        await db.commit()

    sessoes = []

    def fabrica():
        s = TestAsyncSession()
        sessoes.append(s)
        return s

    abertas_na_chamada = []

    async def fetch(id_externo, ano):
        abertas_na_chamada.append(any(s.in_transaction() for s in sessoes))
        return [_raw(100.0, 100.0, dia="2025-01-05")]

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr("app.core.database.async_session", fabrica)

    await sg._sincronizar([(d.id, d.id_externo_camara) for d in deps], 2025)

    assert abertas_na_chamada == [False, False, False]
    async with TestAsyncSession() as db:
        assert len((await db.execute(select(Gasto.id))).all()) == 3
