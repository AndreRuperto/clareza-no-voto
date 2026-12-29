"""Emendas baixadas no PC e enviadas ao servidor (ADR 012)."""
import importlib.util
import inspect
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.models.emenda import EmendaParlamentar
from app.models.politico import Politico
from app.models.sync_execution import SyncExecution
from app.services import sync_jobs
from app.services.data_quality import conferir_frescor
from app.workers import importar_emendas as imp
from app.workers.sync_emendas import parse_emenda
from tests.conftest import TestAsyncSession

_spec = importlib.util.spec_from_file_location(
    "coletar_emendas", Path(__file__).resolve().parents[2] / "scripts" / "coletar_emendas.py")
coletor = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(coletor)


def _emenda(i, autor, ano=2026):
    return {"id_plano_acao": i, "ano_plano_acao": ano, "nome_parlamentar_emenda_plano_acao": autor,
            "valor_custeio_plano_acao": 10, "valor_investimento_plano_acao": None}


def _pacote(*emendas, anos=(2026,)):
    return {"anos": list(anos), "emendas": list(emendas)}


@pytest.fixture(autouse=True)
async def banco(monkeypatch):
    """Marcon tem as emendas 1 e 2; a 2 é de Mauricio Marcon."""
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    async with TestAsyncSession() as db:
        marcon = Politico(nome="Marcon", cargo_atual="deputado")
        db.add_all([marcon, Politico(nome="Mauricio Marcon", cargo_atual="deputado")])
        await db.flush()
        db.add_all([EmendaParlamentar(id_plano_acao=i, ano=2026, politico_id=marcon.id) for i in (1, 2)])
        await db.commit()


async def _donos():
    async with TestAsyncSession() as db:
        r = await db.execute(select(EmendaParlamentar.id_plano_acao, Politico.nome).join(
            Politico, Politico.id == EmendaParlamentar.politico_id))
        return dict(r.all())


async def _execucoes():
    async with TestAsyncSession() as db:
        return list((await db.execute(select(SyncExecution))).scalars())


PACOTE = _pacote(_emenda(1, "Marcon"), _emenda(2, "Mauricio Marcon"), _emenda(3, "Mauricio Marcon"),
                 _emenda(4, "Fora do Cadastro"))


async def test_simulacao_conta_e_nao_grava():
    r = await imp.importar(PACOTE)
    assert (r["gravado"], r["novas"], r["trocas"], r["sem_dono"]) == (False, 1, 1, 1)
    assert r["trocas_por_dono"] == {"Marcon -> Mauricio Marcon": 1}
    assert await _donos() == {1: "Marcon", 2: "Marcon"}
    assert await _execucoes() == []


async def test_gravar_insere_corrige_e_registra_no_painel():
    await imp.importar(PACOTE, gravar=True)
    assert await _donos() == {1: "Marcon", 2: "Mauricio Marcon", 3: "Mauricio Marcon"}
    [ex] = await _execucoes()
    assert (ex.source, ex.origin, ex.status, ex.records) == ("emendas", "pc", "sucesso", 2)
    # De novo: nada muda
    r = await imp.importar(PACOTE, gravar=True)
    assert (r["novas"], r["trocas"]) == (0, 0)


@pytest.mark.parametrize("pacote, max_trocas, motivo", [
    (_pacote(), 20, "sem emendas"),
    (_pacote(_emenda(1, "Marcon")), 20, "o banco já tem 2"),
    (_pacote(_emenda(9, "Marcon", ano=2020)), 20, "anos fora do pedido"),
    (PACOTE, 0, "mudariam de dono"),
])
async def test_travas_recusam_sem_gravar(pacote, max_trocas, motivo):
    with pytest.raises(imp.ImportacaoRecusada, match=motivo):
        await imp.importar(pacote, gravar=True, max_trocas=max_trocas)
    assert await _donos() == {1: "Marcon", 2: "Marcon"}
    assert await _execucoes() == []


def test_pacote_do_coletor_chega_inteiro_e_cortado_e_recusado():
    emendas = [_emenda(i, "João Ação") for i in range(500)]
    linhas = coletor.empacotar([2026], emendas).decode().splitlines()
    assert imp.ler_pacote(linhas) == {"anos": [2026], "emendas": emendas}
    with pytest.raises(imp.ImportacaoRecusada, match="antes do fim"):
        imp.ler_pacote(linhas[:-1])


def test_coletor_pede_todos_os_campos_que_o_servidor_usa():
    pedidos = set()

    class Espiao(dict):
        def get(self, chave, padrao=None):
            pedidos.add(chave)
            return padrao

    parse_emenda(Espiao(), 1)
    assert pedidos <= set(coletor.CAMPOS)


def test_rotina_diaria_nao_busca_emendas():
    assert "_emendas(" not in inspect.getsource(sync_jobs.job_rotina_diaria)


@pytest.mark.parametrize("hoje, avisa", [(date(2027, 1, 22), False), (date(2027, 1, 23), True)])
async def test_frescor_avisa_quando_a_coleta_para(hoje, avisa):
    async with TestAsyncSession() as db:
        assert not any(p.startswith("emendas") for p in await conferir_frescor(db, hoje))  # nunca rodou: não cobra
        db.add(SyncExecution(source="emendas", origin="pc", status="sucesso",
                             finished_at=datetime(2027, 1, 1, 12, tzinfo=UTC)))
        await db.commit()
        assert any(p.startswith("emendas") for p in await conferir_frescor(db, hoje)) is avisa
        assert await db.scalar(select(func.count()).select_from(SyncExecution)) == 1
