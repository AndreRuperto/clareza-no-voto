"""Processos: os 4 tribunais são consultados ao mesmo tempo e a falha de um não derruba os outros."""
import asyncio

_dormir = asyncio.sleep

import httpx
from sqlalchemy import select

import app.workers.sync_processos as sp
from app.models.politico import Politico
from app.models.processo import ProcessoJudicial
from tests.conftest import TestAsyncSession


async def test_tribunais_em_paralelo(monkeypatch):
    async with TestAsyncSession() as db:
        db.add(Politico(nome="Fulano de Tal", cargo_atual="deputado"))
        await db.commit()

    ativos = {"agora": 0, "max": 0}

    async def buscar(tribunal, termo, size=10):
        ativos["agora"] += 1
        ativos["max"] = max(ativos["max"], ativos["agora"])
        await _dormir(0.01)
        ativos["agora"] -= 1
        if tribunal == "tse":
            raise httpx.ConnectTimeout("lento")
        return [{"numeroProcesso": f"{tribunal}-1", "poloPassivo": [{"nome": "FULANO DE TAL"}]}]

    async def sem_espera(_):
        pass

    monkeypatch.setattr(sp.settings, "DATAJUD_API_KEY", "teste")
    monkeypatch.setattr(sp, "buscar_processos", buscar)
    monkeypatch.setattr(sp.asyncio, "sleep", sem_espera)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    assert await sp._sync_processos() == 3
    assert ativos["max"] == 4
    async with TestAsyncSession() as db:
        tribunais = set((await db.execute(select(ProcessoJudicial.tribunal))).scalars())
    assert tribunais == {"STJ", "TRF1", "TRF3"}
