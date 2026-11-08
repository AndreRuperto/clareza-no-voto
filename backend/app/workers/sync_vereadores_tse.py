"""Compatibilidade: a carga de vereadores agora usa o importador TSE unificado."""
from app.workers.sync_eleitos_tse import _sync_eleitos_tse


async def _sync_vereadores_tse() -> int:
    return await _sync_eleitos_tse(ano=2024, cargos={"vereador"})
