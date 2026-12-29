"""Emenda só entra na ficha de quem tem o nome igual ao do autor. Os nomes são casos reais de 2023 e 2024."""
import pytest
from sqlalchemy import select

from app.models.emenda import EmendaParlamentar
from app.models.politico import Politico
from app.workers import sync_emendas as se
from tests.conftest import TestAsyncSession


async def _rodar(monkeypatch, nomes, planos, gravadas=()):
    """Roda a sincronização com `planos` {id: autor}; `gravadas` já estão no banco como (id, nome do dono)."""
    async with TestAsyncSession() as db:
        politicos = {n: Politico(nome=n, cargo_atual="deputado") for n in nomes}
        db.add_all(politicos.values())
        await db.flush()
        db.add_all([EmendaParlamentar(id_plano_acao=i, ano=2024, politico_id=politicos[n].id) for i, n in gravadas])
        await db.commit()

    async def fetch(nome, ano, pagina=1):  # como o ilike da API: contém o nome, sem ligar para maiúsculas
        return [{"id_plano_acao": i, "ano_plano_acao": ano, "nome_parlamentar_emenda_plano_acao": autor}
                for i, autor in planos.items() if autor and nome.upper() in autor.upper()]

    async def sem_espera(_):
        return None

    monkeypatch.setattr(se, "fetch_emendas_por_autor", fetch)
    monkeypatch.setattr(se.asyncio, "sleep", sem_espera)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    mudou = await se._sync_emendas([2024])
    async with TestAsyncSession() as db:
        linhas = await db.execute(select(EmendaParlamentar.id_plano_acao, Politico.nome).join(
            Politico, Politico.id == EmendaParlamentar.politico_id))
        return mudou, {i: n for i, n in linhas.all()}


@pytest.mark.parametrize("parcial, autor", [
    ("Marcon", "Mauricio Marcon"),
    ("Bacelar", "João Carlos Bacelar"),
    ("Duarte", "Roberto Duarte"),
    ("Albuquerque", "Aj Albuquerque"),
    ("Otto Alencar", "Otto Alencar Filho"),
])
async def test_emenda_vai_para_o_nome_inteiro(monkeypatch, parcial, autor):
    # O nome parcial vem primeiro no cadastro: na regra antiga ele ficava com a emenda do outro
    _, donos = await _rodar(monkeypatch, [parcial, autor], {1: autor, 2: parcial})
    assert donos == {1: autor, 2: parcial}


async def test_autor_fora_do_cadastro_nao_vai_para_o_nome_parecido(monkeypatch):
    assert await _rodar(monkeypatch, ["Vavá"], {1: "Vavá Martins", 2: None}) == (0, {})


async def test_emenda_ja_gravada_na_pessoa_errada_e_corrigida(monkeypatch):
    mudou, donos = await _rodar(monkeypatch, ["Marcon", "Mauricio Marcon"], {1: "Mauricio Marcon", 2: "Marcon"},
                                gravadas=[(1, "Marcon"), (2, "Marcon")])
    assert donos == {1: "Mauricio Marcon", 2: "Marcon"}
    assert mudou == 1


def test_achar_dono():
    ids = {"ROSEANA SARNEY": {1}, "DR ALLAN GARCES": {2}, "ALLAN GARCES": {3}, "ANA SILVA": {4, 5}}
    assert se.achar_dono("Dep. Roseana Sarney", ids) == 1
    assert se.achar_dono("Dr. Allan Garcês", ids) == 2  # o nome igual vence o nome sem tratamento
    assert se.achar_dono("Ana Silva", ids) is None  # dois cadastros com o mesmo nome: não escolhe
    assert se.achar_dono(None, ids) is None
