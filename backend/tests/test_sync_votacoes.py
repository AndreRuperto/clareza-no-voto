from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.workers.sync_votacoes import (
    fetch_votacoes_camara,
    parse_votacao_camara,
    parse_voto,
)


def test_parse_votacao_camara():
    raw = {
        "id": "12345",
        "proposicao": {"id": "PL-100-2024"},
        "data": "2024-06-15T14:30:00",
        "descricao": "Votacao do PL 100/2024",
        "aprovacao": 1,
    }
    detalhe = {
        "proposicoesAfetadas": [
            {"siglaTipo": "PL", "numero": 100, "ano": 2024, "ementa": "Altera regras de aposentadoria"}
        ],
    }
    result = parse_votacao_camara(raw, detalhe)
    assert result["data"] == date(2024, 6, 15)
    assert result["descricao"] == "Votacao do PL 100/2024"
    assert result["resumo_simples"] == "PL 100/2024: Altera regras de aposentadoria"
    assert result["resultado"] == "aprovado"
    assert result["casa"] == "camara"


def test_parse_votacao_camara_no_proposicao():
    raw = {"id": "1", "data": "2024-01-01T00:00:00"}
    result = parse_votacao_camara(raw)
    assert result["proposicao_id"] is None
    assert result["data"] == date(2024, 1, 1)
    assert result["resumo_simples"] is None


def test_parse_votacao_camara_with_desc_abertura():
    raw = {"id": "2", "data": "2024-03-10T10:00:00", "aprovacao": 0}
    detalhe = {
        "proposicoesAfetadas": [],
        "descUltimaAberturaVotacao": "Votação em turno único.",
    }
    result = parse_votacao_camara(raw, detalhe)
    assert result["resumo_simples"] == "Votação em turno único."
    assert result["resultado"] == "rejeitado"


def test_parse_voto():
    raw = {
        "deputado_": {"id": 204554, "nome": "DEP TESTE"},
        "tipoVoto": "Sim",
    }
    result = parse_voto(raw)
    assert result["id_externo_camara"] == "204554"
    assert result["voto"] == "sim"


def test_parse_voto_empty():
    raw = {"deputado_": {}, "tipoVoto": ""}
    result = parse_voto(raw)
    assert result["id_externo_camara"] == ""
    assert result["voto"] == ""


@pytest.mark.asyncio
async def test_fetch_votacoes_camara():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "dados": [
            {
                "id": "1",
                "data": "2024-06-15T10:00:00",
                "descricao": "Test Vote",
                "aprovacao": True,
            },
        ],
        "links": [],
    }

    with patch("app.workers.sync_votacoes.httpx.AsyncClient") as mock_client:
        mock_instance = AsyncMock()
        mock_instance.get.return_value = mock_response
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)

        result = await fetch_votacoes_camara("2024-06-01", "2024-06-30")
        assert len(result) == 1
        assert result[0]["descricao"] == "Test Vote"


def test_parse_voto_com_campos_nulos():
    # A API da Câmara devolveu tipoVoto null em set/2026 e o sync do mês inteiro quebrava
    assert parse_voto({"deputado_": {"id": 1}, "tipoVoto": None}) == {"id_externo_camara": "1", "voto": ""}
    assert parse_voto({"deputado_": None, "tipoVoto": "Sim"})["id_externo_camara"] == ""
