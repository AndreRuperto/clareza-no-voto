"""Campanha de 2026: código descoberto no TSE, lotes e regravação."""
from sqlalchemy import select

import app.workers.sync_financiamento as sf
from app.models.financiamento import FinanciamentoCampanha
from app.models.politico import Politico
from tests.conftest import TestAsyncSession


class _Resp:
    def __init__(self, data, status=200):
        self._data, self.status_code, self.text = data, status, "x"

    def json(self):
        return self._data

    def raise_for_status(self):
        pass


class _Client:
    def __init__(self, ordinarias):
        self.ordinarias = ordinarias

    async def get(self, url):
        assert url.endswith("/eleicao/ordinarias")
        return _Resp(self.ordinarias)


async def test_codigo_da_eleicao_geral_vem_do_tse():
    lista = [
        {"id": 2045202024, "ano": 2024, "tipoAbrangencia": "M", "dataEleicao": "2024-10-06"},
        {"id": 999, "ano": 2026, "tipoAbrangencia": "F", "dataEleicao": "2026-10-25"},
        {"id": 888, "ano": 2026, "tipoAbrangencia": "F", "dataEleicao": "2026-10-04"},
    ]
    assert await sf._codigo_eleicao(_Client(lista), 2026) == "888"
    assert await sf._codigo_eleicao(_Client([]), 2026) is None
    assert await sf._codigo_eleicao(None, 2022) == "2040602022"


async def test_sync_2026_regrava_e_respeita_lote(monkeypatch):
    async with TestAsyncSession() as db:
        a = Politico(nome="Ana", cargo_atual="deputado", estado="SP")
        b = Politico(nome="Bia", cargo_atual="deputado", estado="SP")
        db.add_all([a, b])
        await db.commit()
        db.add(FinanciamentoCampanha(politico_id=a.id, ano_eleicao=2026, total_receitas=10))
        await db.commit()
        a_id, b_id = a.id, b.id

    async def codigo(client, ano):
        return "888"

    async def candidatos(client, ano, eleicao_id, cargo_code, uf):
        assert eleicao_id == "888"
        return [{"id": 1, "nomeUrna": "ANA"}, {"id": 2, "nomeUrna": "BIA"}]

    async def detalhe(client, ano, uf, eleicao_id, cand_id):
        return {"id": cand_id, "totalReceitas": "1.500,00", "totalDespesas": 900}

    async def sem_espera(_):
        pass

    monkeypatch.setattr(sf, "_codigo_eleicao", codigo)
    monkeypatch.setattr(sf, "_fetch_candidatos_uf", candidatos)
    monkeypatch.setattr(sf, "_fetch_candidato_detail", detalhe)
    monkeypatch.setattr(sf.asyncio, "sleep", sem_espera)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    assert await sf._sync_financiamento([2026], offset=0, limit=1, atualizar=True) == 1
    async with TestAsyncSession() as db:
        rows = (await db.execute(select(FinanciamentoCampanha.politico_id, FinanciamentoCampanha.total_receitas))).all()
    assert rows == [(a_id, 1500.0)]  # Ana regravada; Bia fora do lote

    assert await sf._sync_financiamento([2026], offset=1, limit=1, atualizar=True) == 1
    async with TestAsyncSession() as db:
        ids = set((await db.execute(select(FinanciamentoCampanha.politico_id))).scalars())
    assert ids == {a_id, b_id}


async def test_sync_falha_se_tse_nao_publicou(monkeypatch):
    async def nada(client, ano):
        return None

    monkeypatch.setattr(sf, "_codigo_eleicao", nada)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    try:
        await sf._sync_financiamento([2026])
    except RuntimeError as e:
        assert "2026" in str(e)
    else:
        raise AssertionError("devia falhar")
