"""Compactação do banco (VACUUM FULL) pelo painel."""
import pytest

from app.services.manutencao import _comando_vacuum, compactar_banco
from app.services.sync_jobs import JOBS
from tests.conftest import TEST_DATABASE_URL


def test_nome_da_tabela_vai_entre_aspas():
    assert _comando_vacuum("votos_politicos") == 'VACUUM (FULL, ANALYZE) "votos_politicos"'
    assert _comando_vacuum('x"y') == 'VACUUM (FULL, ANALYZE) "x""y"'


@pytest.mark.skipif(not TEST_DATABASE_URL.startswith("sqlite"), reason="precisa de um banco que não seja Postgres")
@pytest.mark.asyncio
async def test_compactar_recusa_banco_que_nao_e_postgres():
    from tests.conftest import test_engine

    async def prog(_):
        pass

    with pytest.raises(RuntimeError, match="Postgres"):
        await compactar_banco(prog, engine=test_engine)


def test_jobs_novos_no_painel():
    assert {"compactar", "fidelidade"} <= set(JOBS)
    assert "compactar" not in __import__("app.services.sync_jobs", fromlist=["x"]).SEQUENCIA_TUDO
