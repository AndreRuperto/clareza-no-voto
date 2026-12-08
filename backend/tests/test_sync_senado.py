from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.workers.sync_senado import fetch_senadores, parse_senador


def test_parse_senador():
    raw = {
        "IdentificacaoParlamentar": {
            "CodigoParlamentar": "4981",
            "NomeParlamentar": "SENADOR TESTE",
            "SiglaPartidoParlamentar": "MDB",
            "UfParlamentar": "RJ",
            "UrlFotoParlamentar": "https://example.com/foto.jpg",
        },
    }
    result = parse_senador(raw)
    assert result["nome"] == "SENADOR TESTE"
    assert result["partido"] == "MDB"
    assert result["estado"] == "RJ"
    assert result["cargo_atual"] == "senador"
    assert result["id_externo_senado"] == "4981"


def test_parse_senador_missing_fields():
    raw = {
        "IdentificacaoParlamentar": {
            "CodigoParlamentar": "123",
            "NomeCompletoParlamentar": "NOME COMPLETO",
        },
    }
    result = parse_senador(raw)
    assert result["nome"] == "NOME COMPLETO"
    assert result["partido"] is None
    assert result["cargo_atual"] == "senador"


@pytest.mark.asyncio
async def test_fetch_senadores():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "ListaParlamentarEmExercicio": {
            "Parlamentares": {
                "Parlamentar": [
                    {
                        "IdentificacaoParlamentar": {
                            "CodigoParlamentar": "1",
                            "NomeParlamentar": "SEN 1",
                            "SiglaPartidoParlamentar": "PT",
                            "UfParlamentar": "SP",
                        },
                    },
                ]
            }
        }
    }

    with patch("app.workers.sync_senado.httpx.AsyncClient") as mock_client:
        mock_instance = AsyncMock()
        mock_instance.get.return_value = mock_response
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)

        result = await fetch_senadores()
        assert len(result) == 1
        assert result[0]["nome"] == "SEN 1"
        assert result[0]["cargo_atual"] == "senador"
