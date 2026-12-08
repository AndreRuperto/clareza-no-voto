from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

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

        result = await fetch_deputados(57)
        assert len(result) == 2
        assert result[0]["nome"] == "DEP 1"
        assert result[1]["nome"] == "DEP 2"
        params = mock_instance.get.call_args.kwargs["params"]
        assert params["idLegislatura"] == 57
        assert "dataInicio" not in params and "dataFim" not in params


@pytest.mark.asyncio
async def test_current_deputies_request_exact_exercise_day():
    response = MagicMock()
    response.json.return_value = {"dados": [], "links": []}
    with patch("app.workers.sync_camara.httpx.AsyncClient") as client:
        instance = AsyncMock()
        instance.get.return_value = response
        client.return_value.__aenter__.return_value = instance
        await fetch_deputados(57, em_exercicio=date(2026, 11, 11))
        params = instance.get.call_args.kwargs["params"]
        assert params["dataInicio"] == params["dataFim"] == "2026-11-11"
        # A API ignora o recorte diário quando há idLegislatura na consulta.
        assert "idLegislatura" not in params


@pytest.mark.asyncio
@pytest.mark.parametrize("ids", [[], list(range(512)), list(range(514)), [1] * 513])
async def test_sync_refuses_incomplete_current_roll_before_writes(ids):
    from app.workers.sync_camara import _sync_deputados
    roll = [parse_deputado({"id":n,"nome":f"Pessoa {n}"}) for n in ids]
    with patch("app.workers.sync_camara.fetch_deputados", new_callable=AsyncMock, return_value=roll), \
         patch("app.core.database.async_session") as session:
        with pytest.raises(ValueError, match="exercício"):
            await _sync_deputados()
        session.assert_not_called()


@pytest.mark.asyncio
async def test_sync_demotes_absent_deputy_preserving_history(db_session):
    from sqlalchemy import select

    from app.models.politico import Politico
    from app.workers.sync_camara import _sync_deputados
    from tests.conftest import TestAsyncSession
    former = Politico(nome="Licenciado", cargo_atual="deputado", id_externo_camara="99999")
    db_session.add(former)
    await db_session.commit()
    current = [parse_deputado({"id": n, "nome": f"Atual {n}", "idLegislatura":57}) for n in range(1,514)]
    async def fetch(leg, *, em_exercicio=None):
        if em_exercicio:
            assert em_exercicio == date.today()
            return current
        return [parse_deputado({"id":99999,"nome":"Nome antigo","idLegislatura":57}),
                parse_deputado({"id":88888,"nome":"Suplente histórico","idLegislatura":57})] if leg==57 else []
    with patch("app.workers.sync_camara.fetch_deputados", side_effect=fetch), \
         patch("app.core.database.async_session", TestAsyncSession):
        await _sync_deputados()
    await db_session.refresh(former)
    assert former.cargo_atual == "ex-deputado"
    assert former.nome == "Licenciado"
    assert former.data_fim_mandato is None
    historic = await db_session.scalar(select(Politico).where(Politico.id_externo_camara=="88888"))
    assert historic is not None and historic.cargo_atual == "ex-deputado"
    assert historic.nome == "Suplente histórico"
