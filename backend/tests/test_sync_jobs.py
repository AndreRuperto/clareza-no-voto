"""Jobs do painel de sincronização: disparo, fallback para a API, trava, interrupção e rotas."""
import asyncio
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import select

from app.core.auth import create_access_token, hash_password
from app.models.sync_execution import SyncExecution
from app.models.usuario import Usuario
from app.services import sync_jobs
from tests.conftest import TestAsyncSession


@pytest.fixture
def jobs_falsos(monkeypatch):
    """Troca os jobs reais por falsos controláveis e desliga o Celery."""
    liberar = asyncio.Event()

    async def ok(progresso, dias=None):
        p = sync_jobs.Passos(progresso)

        async def passo():
            return 7

        await p("passo único", passo)
        return p.resultado()

    async def metade(progresso, dias=None):
        p = sync_jobs.Passos(progresso)

        async def bom():
            return 3

        async def ruim():
            raise RuntimeError("API fora do ar")

        await p("bom", bom)
        await p("ruim", ruim)
        return p.resultado()

    async def lento(progresso, dias=None):
        await liberar.wait()
        return {"registros": 0, "erros": [], "passos_ok": 1}

    jobs = {
        "ok": sync_jobs.Job("ok", "Ok", "", ok),
        "metade": sync_jobs.Job("metade", "Metade", "", metade),
        "lento": sync_jobs.Job("lento", "Lento", "", lento),
        "rotina_diaria": sync_jobs.Job("rotina_diaria", "Rotina", "", ok),
    }
    monkeypatch.setattr(sync_jobs, "JOBS", jobs)
    monkeypatch.setattr(sync_jobs, "_worker_celery_disponivel", lambda: False)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    return liberar


async def _execucao(id_):
    async with TestAsyncSession() as db:
        return await db.get(SyncExecution, id_)


async def _esperar_fim(id_, limite=15.0):
    """Espera a tarefa do job (roda na API) terminar, em vez de dar um prazo fixo curto.

    Antes eram 100 consultas de 20 ms (2 s): em máquina carregada o job às vezes passava disso
    e o teste falhava sem bug nenhum.
    """
    tarefas = list(sync_jobs._tarefas_locais)
    if tarefas:
        await asyncio.wait_for(asyncio.gather(*tarefas, return_exceptions=True), timeout=limite)
    fim = asyncio.get_running_loop().time() + limite
    while asyncio.get_running_loop().time() < fim:
        e = await _execucao(id_)
        if e.status not in sync_jobs.ATIVOS:
            return e
        await asyncio.sleep(0.02)
    raise AssertionError("job não terminou")


async def test_sem_worker_roda_na_api_e_registra(jobs_falsos):
    r = await sync_jobs.disparar("ok")
    assert r["executor"] == "api"
    assert "worker" in r["aviso"]
    e = await _esperar_fim(r["execucao_id"])
    assert (e.status, e.records, e.executor, e.origin) == ("sucesso", 7, "api", "painel")
    assert e.finished_at is not None


async def test_passo_com_erro_nao_derruba_os_outros(jobs_falsos):
    r = await sync_jobs.disparar("metade")
    e = await _esperar_fim(r["execucao_id"])
    assert e.status == "parcial"
    assert e.records == 3
    assert "ruim: RuntimeError: API fora do ar" in e.error_message


async def test_nao_roda_o_mesmo_job_duas_vezes(jobs_falsos):
    r = await sync_jobs.disparar("lento")
    with pytest.raises(sync_jobs.JaEmAndamento):
        await sync_jobs.disparar("lento")
    jobs_falsos.set()
    assert (await _esperar_fim(r["execucao_id"])).status == "sucesso"
    # depois de terminar, pode rodar de novo
    r2 = await sync_jobs.disparar("lento")
    assert (await _esperar_fim(r2["execucao_id"])).status == "sucesso"


async def test_corrida_entre_dois_agendadores_registra_uma_vez_so(jobs_falsos, monkeypatch):
    """A API e o beat conferem ao mesmo tempo, os dois veem a fila vazia: o banco deixa entrar só um."""
    async def ninguem_rodando(chave=None):
        return []

    monkeypatch.setattr(sync_jobs, "em_andamento", ninguem_rodando)
    primeiro = await sync_jobs.registrar("lento", "agendado")
    with pytest.raises(sync_jobs.JaEmAndamento) as erro:
        await sync_jobs.registrar("lento", "cron")
    assert erro.value.execucao.id == primeiro
    async with TestAsyncSession() as db:
        ativas = (await db.execute(select(SyncExecution).where(
            SyncExecution.source == "lento", SyncExecution.status.in_(sync_jobs.ATIVOS)))).scalars().all()
    assert [e.id for e in ativas] == [primeiro]


async def test_trava_vale_so_para_execucoes_ativas_do_painel(jobs_falsos):
    """Execuções terminadas e as linhas de auditoria das tarefas do Celery não bloqueiam o job."""
    async with TestAsyncSession() as db:
        db.add_all([
            SyncExecution(source="ok", origin="painel", status="sucesso"),
            SyncExecution(source="ok", origin="painel", status="interrompido"),
            SyncExecution(source="ok", origin="celery", status="executando"),
            SyncExecution(source="ok", origin="celery", status="executando"),
        ])
        await db.commit()
    assert await sync_jobs.registrar("ok", "painel")


async def test_execucao_sem_sinal_de_vida_vira_interrompida(jobs_falsos):
    velho = datetime.now(UTC) - timedelta(minutes=30)
    async with TestAsyncSession() as db:
        db.add(SyncExecution(source="ok", origin="painel", status="executando",
                             started_at=velho, heartbeat_at=velho))
        await db.commit()
    assert await sync_jobs.marcar_interrompidas() == 1
    # e não bloqueia um disparo novo
    r = await sync_jobs.disparar("ok")
    assert (await _esperar_fim(r["execucao_id"])).status == "sucesso"


async def test_tarefa_antiga_da_fila_nao_ressuscita_execucao_interrompida(jobs_falsos, monkeypatch):
    """O worker pega tarde uma tarefa cuja execução já virou 'interrompido': ela não roda."""
    rodou = []

    async def espiao(progresso, dias=None):
        rodou.append(True)
        return {"registros": 1, "erros": [], "passos_ok": 1}

    sync_jobs.JOBS["ok"] = sync_jobs.Job("ok", "Ok", "", espiao)
    velho = datetime.now(UTC) - timedelta(minutes=30)
    async with TestAsyncSession() as db:
        antiga = SyncExecution(source="ok", origin="painel", status="na_fila", started_at=velho, heartbeat_at=velho)
        db.add(antiga)
        await db.commit()
        antiga_id = antiga.id
    assert await sync_jobs.marcar_interrompidas() == 1
    nova_id = await sync_jobs.registrar("ok", "painel")  # o disparo novo é aceito

    assert await sync_jobs.executar(antiga_id, "ok", executor="celery") is None
    assert rodou == []
    assert (await _execucao(antiga_id)).status == "interrompido"
    assert (await _execucao(nova_id)).status == "na_fila"


async def test_celery_disponivel_envia_para_a_fila(jobs_falsos, monkeypatch):
    enviados = []

    class FakeCelery:
        def send_task(self, nome, kwargs):
            enviados.append((nome, kwargs))

    monkeypatch.setattr(sync_jobs, "_worker_celery_disponivel", lambda: True)
    monkeypatch.setattr("app.workers.celery_app.celery_app", FakeCelery())
    r = await sync_jobs.disparar("ok", dias=10)
    assert r["executor"] == "celery"
    assert enviados == [("app.workers.painel_jobs.executar_job",
                         {"execucao_id": r["execucao_id"], "chave": "ok", "dias": 10})]
    assert (await _execucao(r["execucao_id"])).status == "na_fila"


async def test_fila_com_erro_cai_para_a_api(jobs_falsos, monkeypatch):
    class Quebrado:
        def send_task(self, *a, **k):
            raise ConnectionError("redis")

    monkeypatch.setattr(sync_jobs, "_worker_celery_disponivel", lambda: True)
    monkeypatch.setattr("app.workers.celery_app.celery_app", Quebrado())
    r = await sync_jobs.disparar("ok")
    assert r["executor"] == "api"
    assert "Celery falhou" in r["aviso"]
    assert (await _esperar_fim(r["execucao_id"])).status == "sucesso"


async def test_rotina_devida(jobs_falsos):
    assert await sync_jobs.rotina_devida()
    r = await sync_jobs.disparar("rotina_diaria", origem="agendado")
    await _esperar_fim(r["execucao_id"])
    assert not await sync_jobs.rotina_devida()


def test_meses_respeitam_a_virada_do_ano():
    assert list(sync_jobs.meses(date(2025, 12, 20), date(2026, 1, 10))) == [
        ("2025-12-20", "2025-12-31"), ("2026-01-01", "2026-01-10"),
    ]


async def test_votacoes_padrao_pega_o_ano_corrente(monkeypatch):
    import app.workers.sync_votacoes as sv

    blocos = []

    async def chunk(a, b, progresso=None):
        blocos.append((a, b))
        return 0

    monkeypatch.setattr(sv, "_sync_votacoes_chunk", chunk)
    await sv._sync_votacoes_batch()
    hoje = date.today()
    assert blocos[-1][1] == hoje.isoformat()
    assert all(a[:4] == b[:4] for a, b in blocos)  # nunca atravessa o ano


@pytest.fixture
async def admin_headers(db_session):
    u = Usuario(email="adm@x.org", senha_hash=hash_password("x"), nome="Adm", is_admin=True)
    db_session.add(u)
    await db_session.commit()
    await db_session.refresh(u)
    return {"Authorization": f"Bearer {create_access_token(u.id)}"}


async def test_rotas_do_painel(client, admin_headers, jobs_falsos):
    assert (await client.get("/admin/sincronizacao")).status_code in (401, 403)

    r = await client.post("/admin/sincronizacao/ok", headers=admin_headers)
    assert r.status_code == 202
    await _esperar_fim(r.json()["execucao_id"])

    assert (await client.post("/admin/sincronizacao/nao-existe", headers=admin_headers)).status_code == 404

    jobs_falsos.clear()
    r = await client.post("/admin/sincronizacao/lento", headers=admin_headers)
    conflito = await client.post("/admin/sincronizacao/lento", headers=admin_headers)
    assert conflito.status_code == 409
    jobs_falsos.set()
    await _esperar_fim(r.json()["execucao_id"])

    painel = (await client.get("/admin/sincronizacao", headers=admin_headers)).json()
    assert {j["chave"] for j in painel["jobs"]} == {"ok", "metade", "lento", "rotina_diaria"}
    ok = next(j for j in painel["jobs"] if j["chave"] == "ok")
    assert ok["ultima"]["status"] == "sucesso" and ok["em_andamento"] is None
    assert painel["rotina_devida"] is True
    async with TestAsyncSession() as db:
        assert len((await db.execute(select(SyncExecution))).scalars().all()) == 2  # o 409 não cria registro


async def test_rodar_tudo_segue_mesmo_com_parte_quebrada(monkeypatch):
    chamadas, mensagens = [], []

    def parte(nome, registros=0, erro=None, explode=False):
        async def executar(progresso, dias=None):
            chamadas.append(nome)
            await progresso("andando")
            if explode:
                raise RuntimeError("caiu")
            return {"registros": registros, "erros": [erro] if erro else [], "passos_ok": 1}
        return sync_jobs.Job(nome, nome.title(), "", executar)

    monkeypatch.setattr(sync_jobs, "JOBS", {
        "rotina_diaria": parte("rotina_diaria", 10),
        "processos": parte("processos", explode=True),
        "redes": parte("redes", 2, erro="perfil x: 404"),
        "campanha": parte("campanha", 3),
        "indicadores": parte("indicadores", 1),
    })

    async def prog(msg):
        mensagens.append(msg)

    r = await sync_jobs.job_tudo(prog)
    assert chamadas == ["rotina_diaria", "processos", "redes", "campanha", "indicadores"]
    assert r["registros"] == 16 and r["passos_ok"] == 4
    assert r["erros"] == ["Processos: RuntimeError: caiu", "Redes · perfil x: 404"]
    assert mensagens[0] == "1/5 Rotina_Diaria: andando"


async def test_rodar_tudo_conta_como_rotina_do_dia(jobs_falsos):
    jobs = dict(sync_jobs.JOBS)
    jobs["tudo"] = sync_jobs.Job("tudo", "Tudo", "", jobs["ok"].executar)
    sync_jobs.JOBS = jobs  # monkeypatch do fixture restaura no fim
    r = await sync_jobs.disparar("tudo")
    await _esperar_fim(r["execucao_id"])
    assert not await sync_jobs.rotina_devida()


def test_erros_guardados_inteiros_e_corte_avisado():
    erros = [f"Passo {i}: DadosInconsistentes: REVISAR " + "x" * 100 for i in range(41)]
    assert sync_jobs.juntar_erros(erros).count("\n") == 40  # os 41, não só os primeiros 2.000 caracteres
    cortado = sync_jobs.juntar_erros(erros, limite=500)  # cabem 3 linhas de ~144
    assert cortado.endswith("… e mais 38 erro(s) que não couberam aqui (ver o log do worker)")
    assert sync_jobs.juntar_erros([]) is None


async def test_execucao_grava_todos_os_erros(jobs_falsos):
    """A execução 51 tinha 41 erros e o painel mostrava só 10 (corte em 2.000 caracteres)."""
    async def muitos(progresso, dias=None):
        p = sync_jobs.Passos(progresso)
        for i in range(41):
            async def ruim(i=i):
                raise RuntimeError(f"REVISAR lote {i} " + "x" * 100)
            await p(f"lote {i}", ruim)
        return p.resultado()

    sync_jobs.JOBS["muitos"] = sync_jobs.Job("muitos", "Muitos", "", muitos)
    r = await sync_jobs.disparar("muitos")
    e = await _esperar_fim(r["execucao_id"])
    assert e.status == "erro"
    assert len(e.error_message) > 2000
    assert e.error_message.count("REVISAR lote") == 41


async def test_sync_gastos_vai_para_a_fila_com_trava(client, admin_headers, jobs_falsos, monkeypatch):
    """Banca 08/12/2026 (r134): /sync/gastos usa a fila e a trava do painel, como as rotas vizinhas."""
    jobs = dict(sync_jobs.JOBS)
    jobs["gastos"] = sync_jobs.Job("gastos", "Gastos", "", jobs["lento"].executar)
    monkeypatch.setattr(sync_jobs, "JOBS", jobs)

    jobs_falsos.clear()
    primeiro = await client.post("/sync/gastos", headers=admin_headers)
    segundo = await client.post("/sync/gastos", headers=admin_headers)
    assert primeiro.status_code == 202
    assert segundo.status_code == 409
    jobs_falsos.set()
    await _esperar_fim(primeiro.json()["execucao_id"])


@pytest.mark.parametrize("rota,chave", [
    ("/sync/votacoes", "camara"),
    ("/sync/presenca", "camara"),
    ("/sync/votacoes-senado", "senado"),
    ("/sync/presenca-senado", "senado"),
    ("/sync/orientacoes", "orientacoes"),
])
async def test_rotas_de_periodo_vao_para_a_fila(client, admin_headers, jobs_falsos, monkeypatch, rota, chave):
    """Banca 08/12/2026 rodada 2 (r155): votações, presença e orientações passam pela fila, com 202 e 409."""
    jobs = dict(sync_jobs.JOBS)
    jobs[chave] = sync_jobs.Job(chave, chave, "", jobs["lento"].executar, aceita_periodo=True, periodo_padrao=30)
    monkeypatch.setattr(sync_jobs, "JOBS", jobs)

    jobs_falsos.clear()
    primeiro = await client.post(f"{rota}?dias=15", headers=admin_headers)
    segundo = await client.post(rota, headers=admin_headers)
    assert primeiro.status_code == 202
    assert segundo.status_code == 409
    execucao = await _esperar_fim_depois_de(jobs_falsos, primeiro.json()["execucao_id"])
    assert execucao.source == chave  # aparece no painel com a chave do job


async def _esperar_fim_depois_de(liberar, execucao_id):
    liberar.set()
    return await _esperar_fim(execucao_id)


async def test_rota_de_fila_recusa_o_periodo_antigo(client, admin_headers, jobs_falsos):
    r = await client.post("/sync/votacoes?data_inicio=2025-02-01&data_fim=2025-03-31", headers=admin_headers)
    assert r.status_code == 422
    assert "data_inicio" in r.json()["detail"]


async def _gravar(chave, ha, status="sucesso"):
    quando = datetime.now(UTC) - ha
    async with TestAsyncSession() as db:
        db.add(SyncExecution(source=chave, origin="agendado", status=status, started_at=quando, heartbeat_at=quando))
        await db.commit()


async def _rodadas(chave):
    async with TestAsyncSession() as db:
        return list((await db.execute(select(SyncExecution).where(SyncExecution.source == chave))).scalars())


@pytest.fixture
def com_indicadores(jobs_falsos):
    sync_jobs.JOBS["indicadores"] = sync_jobs.Job("indicadores", "Indicadores", "", sync_jobs.JOBS["ok"].executar)


async def test_agendados_roda_so_o_que_esta_devido(com_indicadores):
    await _gravar("rotina_diaria", timedelta(hours=2))
    await _gravar("indicadores", timedelta(days=8))
    assert await sync_jobs.rodar_agendados()
    assert len(await _rodadas("rotina_diaria")) == 1
    assert [e.executor for e in await _rodadas("indicadores")][-1] == "cron"
    assert await sync_jobs.rodar_agendados()
    assert len(await _rodadas("indicadores")) == 2


async def test_agendados_retoma_rotina_de_um_cron_derrubado(com_indicadores):
    await _gravar("rotina_diaria", timedelta(hours=1), status="executando")
    assert await sync_jobs.rodar_agendados()
    assert sorted(e.status for e in await _rodadas("rotina_diaria")) == ["interrompido", "sucesso"]


async def test_falha_da_rotina_nao_impede_os_indicadores(com_indicadores):
    async def quebra(progresso, dias=None):
        raise RuntimeError("fora do ar")

    sync_jobs.JOBS["rotina_diaria"] = sync_jobs.Job("rotina_diaria", "Rotina", "", quebra)
    assert not await sync_jobs.rodar_agendados()
    assert [e.status for e in await _rodadas("indicadores")] == ["sucesso"]


async def test_api_so_assume_a_rotina_se_o_cron_atrasar(jobs_falsos):
    await _gravar("rotina_diaria", timedelta(hours=25))
    assert await sync_jobs.rotina_devida()
    assert not await sync_jobs.rotina_devida(sync_jobs.FOLGA_DA_API)


async def test_importacao_do_tse_sem_worker_avisa_em_vez_de_enfileirar(client, admin_headers, jobs_falsos):
    r = await client.post("/sync/eleitos-tse?ano=2022", headers=admin_headers)
    assert r.status_code == 503
    assert "sync_eleitos_tse 2022" in r.json()["detail"]
