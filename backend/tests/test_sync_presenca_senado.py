"""Presença do Senado a partir do formato atual da API (ListaVotacoes, voto em "Voto")."""
import pytest
from sqlalchemy import select

import app.workers.sync_presenca_senado as sp
from app.models.politico import Politico
from app.models.presenca import Presenca
from tests.conftest import TestAsyncSession


def _votacao(sessao, dia, votos):
    return {
        "CodigoSessao": sessao,
        "DataSessao": dia,
        "Votos": {"VotoParlamentar": [
            {"CodigoParlamentar": cod, "NomeParlamentar": f"Sen {cod}", "Voto": v} for cod, v in votos
        ]},
    }


def test_extrai_formato_atual():
    codigo, sens = sp._extract_senadores_from_votacao(_votacao("591267", "2026-10-14", [("22", "Sim")]))
    assert codigo == "591267"
    assert sens == [{"codigo": "22", "nome": "Sen 22", "voto": "Sim"}]


@pytest.mark.parametrize("voto,esperado", [
    ("Sim", True), ("Não", True), ("Votou", True), ("P-NRV", True), ("Abstenção", True),
    ("Presidente (art. 51 RISF)", True), ("AP", False), ("LS", False), ("NCom", False), ("", False),
])
def test_codigos_de_presenca(voto, esperado):
    assert sp._presente(voto) is esperado


async def test_grava_presenca_por_sessao(monkeypatch):
    async def fake_fetch(ini, fim):
        return [
            _votacao("1", "2026-10-14", [("10", "AP"), ("11", "Sim"), ("12", "LS")]),
            _votacao("1", "2026-10-14", [("10", "Votou"), ("11", "Sim"), ("12", "LS")]),
        ]

    monkeypatch.setattr(sp, "fetch_votacoes_senado", fake_fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    async with TestAsyncSession() as db:
        for cod in ("10", "11", "12"):
            db.add(Politico(nome=f"Sen {cod}", cargo_atual="senador", id_externo_senado=cod))
        db.add(Politico(nome="Fora", cargo_atual="senador", id_externo_senado="99"))
        await db.commit()

    assert await sp._sync_presenca_senado("2026-10-01", "2026-10-31") == 3
    # rodar de novo não duplica
    assert await sp._sync_presenca_senado("2026-10-01", "2026-10-31") == 0

    async with TestAsyncSession() as db:
        rows = (await db.execute(
            select(Politico.id_externo_senado, Presenca.presente, Presenca.justificativa, Presenca.sessao_id)
            .join(Politico, Politico.id == Presenca.politico_id)
        )).all()
    por_sen = {r[0]: (r[1], r[2], r[3]) for r in rows}
    assert por_sen == {
        "10": (True, None, "senado-1"),   # ausente na 1ª votação, presente na 2ª: presente na sessão
        "11": (True, None, "senado-1"),
        "12": (False, "Licença saúde", "senado-1"),
    }  # o "99" não consta na lista da votação, então não ganha registro
