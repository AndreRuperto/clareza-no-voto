import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.workers.sync_camara import fetch_deputados, parse_deputado


def test_parse_deputado():
    raw = {
        "id": 204554,
        "nome": "DEPUTADO TESTE",
        "siglaPartido": "PT",
        "siglaUf": "SP",
        "urlFoto": "https://example.com/foto.jpg",
        "idLegislatura": 57,
    }
    result = parse_deputado(raw)
    assert result["nome"] == "DEPUTADO TESTE"
    assert result["partido"] == "PT"
    assert result["estado"] == "SP"
    assert result["cargo_atual"] == "deputado"
    assert result["id_externo_camara"] == "204554"
    assert result["legislatura"] == 57


def test_parse_deputado_missing_fields():
    raw = {"id": 1, "nome": "TESTE"}
    result = parse_deputado(raw)
    assert result["nome"] == "TESTE"
    assert result["partido"] is None
    assert result["estado"] is None
    assert result["cargo_atual"] == "deputado"


@pytest.mark.asyncio
async def test_fetch_deputados():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "dados": [
            {"id": 1, "nome": "DEP 1", "siglaPartido": "PT", "siglaUf": "SP"},
            {"id": 2, "nome": "DEP 2", "siglaPartido": "PSDB", "siglaUf": "MG"},
        ],
        "links": [],
    }

    with patch("app.workers.sync_camara.httpx.AsyncClient") as mock_client:
        mock_instance = AsyncMock()
        mock_instance.get.return_value = mock_response
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)

        result = await fetch_deputados()
        assert len(result) == 2
        assert result[0]["nome"] == "DEP 1"
        assert result[1]["nome"] == "DEP 2"
