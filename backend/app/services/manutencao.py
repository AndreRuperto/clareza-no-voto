"""Manutenção do banco: compactação (VACUUM FULL) das tabelas.

Depois de apagar muitas linhas, o Postgres guarda o espaço vazio dentro dos arquivos das
tabelas e dos índices; o VACUUM FULL reescreve cada tabela sem esse espaço. Cada tabela
fica travada enquanto é reescrita (segundos a poucos minutos nas maiores).
"""
import logging
from collections.abc import Awaitable, Callable

from sqlalchemy import text

logger = logging.getLogger(__name__)

_TABELAS = text(
    "SELECT relname FROM pg_stat_user_tables "
    "ORDER BY pg_total_relation_size(relid) DESC"
)
_TAMANHO = text("SELECT pg_database_size(current_database())")


def _mb(n: int) -> str:
    return f"{n / 1024 / 1024:,.0f} MB".replace(",", ".")


def _comando_vacuum(tabela: str) -> str:
    return 'VACUUM (FULL, ANALYZE) "' + tabela.replace('"', '""') + '"'


async def compactar_banco(progresso: Callable[[str], Awaitable[None]], engine=None) -> dict:
    """Compacta tabela por tabela (maiores primeiro). Devolve tamanhos antes/depois em bytes."""
    if engine is None:
        from app.core.database import engine
    if engine.dialect.name != "postgresql":
        raise RuntimeError("A compactação só existe no Postgres")

    async with engine.connect() as conn:
        # VACUUM não roda dentro de transação
        conn = await conn.execution_options(isolation_level="AUTOCOMMIT")
        antes = await conn.scalar(_TAMANHO)
        tabelas = [r[0] for r in (await conn.execute(_TABELAS)).all()]
        erros = []
        for i, tabela in enumerate(tabelas, 1):
            await progresso(f"Compactando {tabela} ({i} de {len(tabelas)})")
            try:
                await conn.execute(text(_comando_vacuum(tabela)))
            except Exception as e:  # noqa: BLE001 — uma tabela não impede as outras
                logger.exception("VACUUM FULL falhou em %s", tabela)
                erros.append(f"{tabela}: {type(e).__name__}: {e}"[:300])
        depois = await conn.scalar(_TAMANHO)

    logger.info("Banco compactado: %s -> %s", _mb(antes), _mb(depois))
    await progresso(f"Banco compactado: {_mb(antes)} → {_mb(depois)}")
    return {"antes": antes, "depois": depois, "tabelas": len(tabelas), "erros": erros}
