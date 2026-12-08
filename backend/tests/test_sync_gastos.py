from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.workers.sync_gastos import fetch_gastos_deputado, parse_gasto


def test_parse_gasto():
    raw = {
        "dataDocumento": "2024-06-15",
        "valorLiquido": 1500.50,
        "tipoDespesa": "ALIMENTACAO",
        "nomeFornecedor": "Restaurante X",
        "cnpjCpfFornecedor": "12345678000199",
        "urlDocumento": "https://example.com/doc.pdf",
    }
    result = parse_gasto(raw, politico_id=42)
    assert result["politico_id"] == 42
    assert result["data"] == date(2024, 6, 15)
    assert result["valor"] == 1500.50
    assert result["categoria"] == "ALIMENTACAO"
    assert result["fornecedor"] == "Restaurante X"


def test_parse_gasto_missing_fields():
    raw = {"valorLiquido": 0}
    result = parse_gasto(raw, politico_id=1)
    assert result["valor"] == 0.0
    assert result["data"] is None
    assert result["categoria"] is None


@pytest.mark.asyncio
async def test_fetch_gastos_deputado():
    mock_response = MagicMock()
    mock_response.raise_for_status = MagicMock()
    mock_response.json.return_value = {
        "dados": [
            {
                "dataDocumento": "2024-01-15",
                "valorLiquido": 500.0,
                "tipoDespesa": "TRANSPORTE",
            },
        ],
        "links": [],
    }

    with patch("app.workers.sync_gastos.httpx.AsyncClient") as mock_client:
        mock_instance = AsyncMock()
        mock_instance.get.return_value = mock_response
        mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
        mock_client.return_value.__aexit__ = AsyncMock(return_value=False)

        result = await fetch_gastos_deputado("12345", 2024)
        assert len(result) == 1
        assert result[0]["valorLiquido"] == 500.0
