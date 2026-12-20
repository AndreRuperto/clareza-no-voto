"""Marca os gastos fora do padrão (ADR 006).

Fora do padrão = entre as 1% maiores despesas da mesma categoria, na mesma Casa e no mesmo ano.
Não quer dizer irregular: é o que vale a pena abrir primeiro. Recalcula tudo a cada rodada, porque o
limite de cada grupo muda quando entram despesas novas.
"""
from sqlalchemy import case, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.gasto import Gasto, ano_do_gasto
from app.models.politico import Politico

PERCENTIL = 0.99          # acima de 99% das despesas do grupo
MINIMO_NO_GRUPO = 100     # com menos despesas, o "1% maior" não diz nada


def _marcadas():
    casa = case((Politico.id_externo_camara.isnot(None), "camara"), else_="senado")
    grupo = (casa, Gasto.categoria, ano_do_gasto())
    ranking = (
        select(
            Gasto.id.label("id"),
            # empates ficam com o mesmo posto: um teto fixo (auxílio-moradia) não sai como fora do padrão
            func.percent_rank().over(partition_by=grupo, order_by=Gasto.valor).label("posto"),
            func.count().over(partition_by=grupo).label("n"),
        )
        .join(Politico, Politico.id == Gasto.politico_id)
        .where(Gasto.valor > 0, Gasto.categoria.isnot(None))
        .subquery()
    )
    return select(ranking.c.id).where(ranking.c.posto > PERCENTIL, ranking.c.n >= MINIMO_NO_GRUPO)


async def recalcular_atipicos(db: AsyncSession) -> int:
    """Refaz a marcação de todos os gastos numa transação; devolve quantos ficaram marcados."""
    ids = set((await db.execute(_marcadas())).scalars().all())
    atuais = set((await db.execute(
        select(Gasto.id).where(Gasto.flag_atipico.is_(True))
    )).scalars().all())
    # Só regrava o que mudou: evita gerar versões mortas e WAL a cada rodada.
    for valor, alterados in ((False, atuais - ids), (True, ids - atuais)):
        lote = sorted(alterados)
        for i in range(0, len(lote), 5000):
            await db.execute(
                update(Gasto).where(Gasto.id.in_(lote[i:i + 5000])).values(flag_atipico=valor)
            )
    await db.commit()
    return len(ids)


async def marcar_atipicos() -> int:
    from app.core.database import async_session

    async with async_session() as db:
        return await recalcular_atipicos(db)
