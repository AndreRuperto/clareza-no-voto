"""Presença da Câmara: falta só para quem estava em exercício no dia."""
from datetime import date

from sqlalchemy import select

import app.workers.sync_presenca as sp
from app.models.politico import Politico
from app.models.presenca import Presenca
from tests.conftest import TestAsyncSession


async def _deputados():
    async with TestAsyncSession() as db:
        em = Politico(nome="Em exercício", cargo_atual="deputado", id_externo_camara="1")
        lic = Politico(nome="Licenciado", cargo_atual="deputado", id_externo_camara="2")
        ex = Politico(nome="Antigo", cargo_atual="ex-deputado", id_externo_camara="3")
        sen = Politico(nome="Senador", cargo_atual="senador", id_externo_senado="9")
        db.add_all([em, lic, ex, sen])
        await db.commit()
        return em.id, lic.id, ex.id, sen.id


async def test_sync_so_marca_falta_de_quem_estava_em_exercicio(monkeypatch):
    em, lic, ex, _ = await _deputados()

    async def eventos(ini, fim):
        return [{"id": 100, "dataHoraInicio": "2026-10-07T14:00"}]

    async def presentes(evento_id):
        return []  # ninguém marcou presença

    async def exercicio(dia):
        return {"1"}

    monkeypatch.setattr(sp, "fetch_eventos_plenario", eventos)
    monkeypatch.setattr(sp, "fetch_evento_deputados", presentes)
    monkeypatch.setattr(sp, "fetch_deputados_em_exercicio", exercicio)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    assert await sp._sync_presenca_camara("2026-10-07", "2026-10-07") == 1
    async with TestAsyncSession() as db:
        rows = (await db.execute(select(Presenca.politico_id, Presenca.presente))).all()
    assert rows == [(em, False)]


async def test_sync_pula_sessao_sem_lista_de_exercicio(monkeypatch):
    await _deputados()

    async def eventos(ini, fim):
        return [{"id": 100, "dataHoraInicio": "2026-10-07T14:00"}]

    async def presentes(evento_id):
        return [{"id": 1}]

    async def fora_do_ar(dia):
        raise RuntimeError("503")

    monkeypatch.setattr(sp, "fetch_eventos_plenario", eventos)
    monkeypatch.setattr(sp, "fetch_evento_deputados", presentes)
    monkeypatch.setattr(sp, "fetch_deputados_em_exercicio", fora_do_ar)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    assert await sp._sync_presenca_camara("2026-10-07", "2026-10-07") == 0


async def test_limpeza_apaga_so_faltas_fora_do_exercicio(monkeypatch):
    em, lic, ex, sen = await _deputados()
    dia = date(2026, 10, 7)
    async with TestAsyncSession() as db:
        db.add_all([
            Presenca(politico_id=em, sessao_id="100", data=dia, presente=False),
            Presenca(politico_id=lic, sessao_id="100", data=dia, presente=False),
            Presenca(politico_id=ex, sessao_id="100", data=dia, presente=False),
            # presença registrada fica, mesmo fora da lista
            Presenca(politico_id=lic, sessao_id="101", data=dia, presente=True),
            # Senado não é tocado
            Presenca(politico_id=sen, sessao_id="sen-1", data=dia, presente=False),
        ])
        await db.commit()

    async def exercicio(d):
        assert d == dia
        return {"1"}

    monkeypatch.setattr(sp, "fetch_deputados_em_exercicio", exercicio)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    assert await sp._limpar_faltas_fora_exercicio("2026-10-01", "2026-10-31") == 2
    async with TestAsyncSession() as db:
        restantes = set((await db.execute(select(Presenca.politico_id, Presenca.presente))).all())
    assert restantes == {(em, False), (lic, True), (sen, False)}


def test_so_sessoes_do_plenario_contam():
    plen = {"orgaos": [{"sigla": "PLEN"}], "situacao": "Encerrada"}
    final = {"orgaos": [{"sigla": "PLEN"}], "situacao": "Encerrada (Final)"}
    assert sp._eh_sessao_do_plenario(final)
    comissao = {"orgaos": [{"sigla": "CFT"}], "situacao": "Encerrada"}
    cancelada = {"orgaos": [{"sigla": "PLEN"}], "situacao": "Cancelada"}
    convocada = {"orgaos": [{"sigla": "PLEN"}], "situacao": "Convocada"}
    andamento = {"orgaos": [{"sigla": "PLEN"}], "situacao": "Em Andamento"}
    assert sp._eh_sessao_do_plenario(plen)
    assert not sp._eh_sessao_do_plenario(comissao)
    assert not sp._eh_sessao_do_plenario(cancelada)
    assert not sp._eh_sessao_do_plenario(convocada)
    assert not sp._eh_sessao_do_plenario(andamento)


async def test_limpeza_apaga_reunioes_de_comissao(monkeypatch):
    em, _, _, sen = await _deputados()
    dia = date(2026, 10, 7)
    async with TestAsyncSession() as db:
        db.add_all([
            Presenca(politico_id=em, sessao_id="100", data=dia, presente=True),   # Plenário
            Presenca(politico_id=em, sessao_id="200", data=dia, presente=True),   # comissão
            Presenca(politico_id=em, sessao_id="201", data=dia, presente=False),  # comissão
            Presenca(politico_id=sen, sessao_id="sen-1", data=dia, presente=False),
        ])
        await db.commit()

    async def eventos(ini, fim):
        return [{"id": 100}]

    monkeypatch.setattr(sp, "fetch_eventos_plenario", eventos)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    assert await sp._limpar_sessoes_fora_plenario("2026-10-01", "2026-10-31") == 2
    async with TestAsyncSession() as db:
        restantes = set((await db.execute(select(Presenca.sessao_id))).scalars())
    assert restantes == {"100", "sen-1"}


async def test_limpeza_sem_sessoes_do_plenario_nao_apaga(monkeypatch):
    em, *_ = await _deputados()
    async with TestAsyncSession() as db:
        db.add(Presenca(politico_id=em, sessao_id="200", data=date(2026, 1, 10), presente=False))
        await db.commit()

    async def vazio(ini, fim):
        return []

    monkeypatch.setattr(sp, "fetch_eventos_plenario", vazio)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    assert await sp._limpar_sessoes_fora_plenario("2026-01-01", "2026-01-31") == 0


async def test_limpezas_da_camara_nao_apagam_presencas_do_senado(monkeypatch):
    # quem já foi deputado e hoje é senador tem os dois ids; as sessões do Senado não estão na lista da Câmara
    dia = date(2026, 10, 7)
    async with TestAsyncSession() as db:
        dois = Politico(nome="Dois ids", cargo_atual="senador", id_externo_camara="5", id_externo_senado="50")
        db.add(dois)
        await db.flush()
        db.add_all([
            Presenca(politico_id=dois.id, sessao_id="senado-1", data=dia, presente=True),
            Presenca(politico_id=dois.id, sessao_id="senado-2", data=dia, presente=False),
            Presenca(politico_id=dois.id, sessao_id="200", data=dia, presente=False),  # comissão da Câmara
        ])
        await db.commit()

    async def eventos(ini, fim):
        return [{"id": 100}]

    async def exercicio(d):
        return {"1"}  # ele não está em exercício na Câmara

    monkeypatch.setattr(sp, "fetch_eventos_plenario", eventos)
    monkeypatch.setattr(sp, "fetch_deputados_em_exercicio", exercicio)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    assert await sp._limpar_sessoes_fora_plenario("2026-10-01", "2026-10-31") == 1
    assert await sp._limpar_faltas_fora_exercicio("2026-10-01", "2026-10-31") == 0
    async with TestAsyncSession() as db:
        restantes = set((await db.execute(select(Presenca.sessao_id))).scalars())
    assert restantes == {"senado-1", "senado-2"}
