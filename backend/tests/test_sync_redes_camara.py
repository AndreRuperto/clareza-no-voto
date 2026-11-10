"""Perfis de redes sociais vindos da Câmara, notícias só de parlamentares e jobs novos do painel."""
import pytest
from sqlalchemy import select

import app.workers.sync_redes_sociais as sr
from app.models.politico import Politico
from app.models.rede_social import RedeSocial
from app.services import sync_jobs
from tests.conftest import TestAsyncSession


@pytest.mark.parametrize("url, esperado", [
    ("https://www.instagram.com/fulano/", ("instagram", "fulano")),
    ("https://twitter.com/fulano", ("twitter", "fulano")),
    ("https://x.com/@fulano?lang=pt", ("twitter", "fulano")),
    ("https://www.youtube.com/channel/UC123", ("youtube", "UC123")),
    ("https://www.youtube.com/@fulano", ("youtube", "fulano")),
    ("www.facebook.com/fulano.oficial", ("facebook", "fulano.oficial")),
    ("https://m.facebook.com/pg/fulano", ("facebook", "fulano")),
    ("https://www.tiktok.com/@fulano", ("tiktok", "fulano")),
    ("https://www.camara.leg.br/deputados/1", None),
    ("https://www.instagram.com/", None),
    ("", None),
])
def test_perfil_de_url(url, esperado):
    assert sr.perfil_de_url(url) == esperado


async def test_importa_perfis_da_camara_sem_duplicar(monkeypatch):
    async with TestAsyncSession() as db:
        a = Politico(nome="Dep A", cargo_atual="deputado", id_externo_camara="1")
        b = Politico(nome="Dep B", cargo_atual="deputado", id_externo_camara="2")
        db.add_all([a, b, Politico(nome="Sen", cargo_atual="senador")])
        await db.flush()
        db.add(RedeSocial(politico_id=a.id, plataforma="instagram", username="antigo"))
        await db.commit()

    respostas = {
        "1": {"redeSocial": ["https://instagram.com/deputadoa", "https://twitter.com/deputadoa"]},
        "2": {"redeSocial": ["https://www.youtube.com/@depb", "https://site-pessoal.com.br"]},
    }

    async def fake_get(client, url, tentativas=3):
        return respostas[url.rsplit("/", 1)[1]]

    monkeypatch.setattr("app.workers.sync_votacoes._get_dados", fake_get)
    monkeypatch.setattr(sr, "async_session", TestAsyncSession)

    assert await sr._importar_redes_camara() == 2  # instagram de A já existia
    assert await sr._importar_redes_camara() == 0

    async with TestAsyncSession() as db:
        perfis = {(r.plataforma, r.username) for r in (await db.execute(select(RedeSocial))).scalars()}
    assert perfis == {("instagram", "antigo"), ("twitter", "deputadoa"), ("youtube", "depb")}


async def test_importacao_falha_quando_a_camara_nao_responde(monkeypatch):
    async with TestAsyncSession() as db:
        db.add(Politico(nome="Dep A", cargo_atual="deputado", id_externo_camara="1"))
        await db.commit()

    async def fora_do_ar(client, url, tentativas=3):
        raise RuntimeError("503")

    monkeypatch.setattr("app.workers.sync_votacoes._get_dados", fora_do_ar)
    monkeypatch.setattr(sr, "async_session", TestAsyncSession)
    with pytest.raises(RuntimeError, match="não respondeu"):
        await sr._importar_redes_camara()


async def test_noticias_percorrem_so_parlamentares(monkeypatch):
    import app.workers.sync_noticias as sn

    async with TestAsyncSession() as db:
        db.add_all([
            Politico(nome="Ex", cargo_atual="ex-deputado"),
            Politico(nome="Dep", cargo_atual="deputado"),
            Politico(nome="Sen", cargo_atual="senador"),
        ])
        await db.commit()

    vistos = []

    async def fake_fetch(client, nome, cargo):
        vistos.append(nome)
        return []

    async def sem_pausa(_):
        return None

    monkeypatch.setattr(sn, "_fetch_news_for_politician", fake_fetch)
    monkeypatch.setattr(sn.asyncio, "sleep", sem_pausa)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    await sn._sync_noticias(offset=0, limit=50, cargos=sync_jobs.PARLAMENTARES)
    assert vistos == ["Dep", "Sen"]


async def test_job_processos_sem_chave_registra_erro(monkeypatch):
    monkeypatch.setattr("app.core.config.settings.DATAJUD_API_KEY", "")
    progresso = []

    async def prog(msg):
        progresso.append(msg)

    r = await sync_jobs.job_processos(prog)
    assert r["passos_ok"] == 0
    assert "DATAJUD_API_KEY" in r["erros"][0]


def test_jobs_novos_no_painel():
    assert {"processos", "redes", "noticias", "emendas"} <= set(sync_jobs.JOBS)
    assert "notícias" in sync_jobs.JOBS["rotina_diaria"].descricao
