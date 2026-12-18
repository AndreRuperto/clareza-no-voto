"""_sync_votacoes_chunk: grava em lote, não busca de novo o que já está completo
e não junta votações distintas que têm a mesma descrição no mesmo dia."""
from datetime import date

import pytest
from sqlalchemy import func, select

import app.workers.sync_votacoes as sv
from app.models.politico import Politico
from app.models.votacao import Votacao, VotoPolitico
from tests.conftest import TestAsyncSession


def _raw(id_, descricao="Aprovado o Requerimento", dia="2026-03-10"):
    return {"id": id_, "data": f"{dia}T10:00:00", "descricao": descricao, "aprovacao": 1}


def _voto(dep_id, tipo="Sim"):
    return {"deputado_": {"id": dep_id}, "tipoVoto": tipo}


@pytest.fixture
def api(monkeypatch):
    """API da Câmara falsa: registra quais votações tiveram detalhe/votos buscados."""
    estado = {"lista": [], "votos": {}, "buscadas": []}

    async def lista(ini, fim):
        return estado["lista"]

    async def detalhe(client, ext_id):
        estado["buscadas"].append(ext_id)
        return {"proposicoesAfetadas": [{"siglaTipo": "REQ", "numero": 1, "ano": 2026, "ementa": "x"}]}

    async def votos(ext_id, client=None):
        return estado["votos"].get(ext_id, [])

    monkeypatch.setattr(sv, "fetch_votacoes_camara", lista)
    monkeypatch.setattr(sv, "fetch_votacao_detalhe", detalhe)
    monkeypatch.setattr(sv, "fetch_votos", votos)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    return estado


async def _deputados(n=3):
    async with TestAsyncSession() as db:
        for i in range(n):
            db.add(Politico(nome=f"Dep {i}", cargo_atual="deputado", id_externo_camara=str(100 + i)))
        await db.commit()


async def _contar(modelo):
    async with TestAsyncSession() as db:
        return await db.scalar(select(func.count()).select_from(modelo))


async def test_grava_votacoes_e_votos_sem_duplicar(api):
    await _deputados()
    api["lista"] = [_raw("A"), _raw("B", descricao="Outra")]
    api["votos"] = {"A": [_voto(100), _voto(101, "Não")], "B": [_voto(102)]}

    assert await sv._sync_votacoes_chunk("2026-03-01", "2026-03-31") == 2
    assert await _contar(Votacao) == 2
    assert await _contar(VotoPolitico) == 3

    # Rodar de novo não duplica nada
    await sv._sync_votacoes_chunk("2026-03-01", "2026-03-31")
    assert await _contar(Votacao) == 2
    assert await _contar(VotoPolitico) == 3


async def test_nao_busca_de_novo_votacao_completa(api):
    await _deputados()
    api["lista"] = [_raw("A")]
    api["votos"] = {"A": [_voto(100)]}
    await sv._sync_votacoes_chunk("2026-03-01", "2026-03-31")
    api["buscadas"].clear()

    await sv._sync_votacoes_chunk("2026-03-01", "2026-03-31")
    assert api["buscadas"] == []


async def test_mesma_descricao_no_mesmo_dia_sao_votacoes_distintas(api):
    await _deputados()
    api["lista"] = [_raw("A"), _raw("B")]  # mesma descrição e data, ids diferentes
    api["votos"] = {"A": [_voto(100)], "B": [_voto(100, "Não")]}

    await sv._sync_votacoes_chunk("2026-03-01", "2026-03-31")
    async with TestAsyncSession() as db:
        ids = sorted((await db.execute(select(Votacao.id_externo))).scalars())
    assert ids == ["A", "B"]
    assert await _contar(VotoPolitico) == 2


async def test_registro_antigo_sem_id_externo_e_reaproveitado(api):
    await _deputados()
    async with TestAsyncSession() as db:
        db.add(Votacao(descricao="Aprovado o Requerimento", data=date(2026, 3, 10), casa="camara"))
        await db.commit()
    api["lista"] = [_raw("A")]
    api["votos"] = {"A": [_voto(100)]}

    await sv._sync_votacoes_chunk("2026-03-01", "2026-03-31")
    async with TestAsyncSession() as db:
        votacoes = (await db.execute(select(Votacao))).scalars().all()
    assert [v.id_externo for v in votacoes] == ["A"]


async def test_informa_progresso_por_lote(api, monkeypatch):
    await _deputados()
    monkeypatch.setattr(sv, "LOTE", 2)
    api["lista"] = [_raw(str(i), descricao=f"V{i}") for i in range(5)]
    chamadas = []
    await sv._sync_votacoes_chunk("2026-03-01", "2026-03-31", progresso=lambda f, t: chamadas.append((f, t)))
    assert chamadas == [(2, 5), (4, 5), (5, 5)]


async def test_voto_sem_tipo_e_ignorado_sem_quebrar_o_bloco(api):
    # A API devolveu tipoVoto null em set/2026 e o bloco inteiro do mês quebrava
    await _deputados()
    api["lista"] = [_raw("A")]
    api["votos"] = {"A": [_voto(100), {"deputado_": {"id": 101}, "tipoVoto": None}]}
    assert await sv._sync_votacoes_chunk("2026-09-01", "2026-09-30") == 1
    assert await _contar(VotoPolitico) == 1


async def test_falha_ao_listar_votacoes_levanta_erro(api, monkeypatch):
    # devolver 0 fazia o passo do job "camara" terminar "sucesso" sem dado novo
    import httpx

    async def fora_do_ar(ini, fim):
        raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(sv, "fetch_votacoes_camara", fora_do_ar)
    with pytest.raises(httpx.ReadTimeout):
        await sv._sync_votacoes_chunk("2026-09-01", "2026-09-30")


async def test_falha_ao_listar_eventos_da_presenca_levanta_erro(monkeypatch):
    import httpx

    import app.workers.sync_presenca as sp

    async def fora_do_ar(ini, fim):
        raise httpx.ReadTimeout("timeout")

    monkeypatch.setattr(sp, "fetch_eventos_plenario", fora_do_ar)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    with pytest.raises(httpx.ReadTimeout):
        await sp._sync_presenca_camara("2026-09-01", "2026-09-30")
