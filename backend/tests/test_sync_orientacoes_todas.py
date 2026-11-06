"""O sync de orientações percorre todas as pendentes, mesmo quando as mais recentes não têm orientação."""
from datetime import date, timedelta

from sqlalchemy import func, select

import app.workers.sync_orientacoes as so
from app.models.orientacao import OrientacaoVotacao
from app.models.votacao import Votacao
from tests.conftest import TestAsyncSession


async def test_percorre_todas_as_pendentes(monkeypatch):
    async with TestAsyncSession() as db:
        for i in range(450):  # mais que um lote; só as 5 mais antigas têm orientação
            db.add(Votacao(id_externo=f"V{i}", data=date(2026, 1, 1) + timedelta(days=i), casa="camara"))
        await db.commit()

    chamadas = []

    async def fake(client, ext):
        chamadas.append(ext)
        if int(ext[1:]) < 5:
            return [{"siglaPartidoBloco": "pt", "orientacaoVoto": "Sim", "codTipoLideranca": "P"},
                    {"siglaPartidoBloco": "PL", "orientacaoVoto": "Não", "codTipoLideranca": "P"}]
        return []

    monkeypatch.setattr(so, "fetch_orientacoes", fake)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    progresso = []

    assert await so._sync_orientacoes_camara(progresso=lambda f, t: progresso.append((f, t))) == 10
    assert len(chamadas) == 450
    assert progresso[-1] == (450, 450)
    async with TestAsyncSession() as db:
        assert await db.scalar(select(func.count()).select_from(OrientacaoVotacao)) == 10
