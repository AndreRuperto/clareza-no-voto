from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.politico import Politico


async def list_politicos(
    db: AsyncSession,
    cargo: str | None = None,
    partido: str | None = None,
    estado: str | None = None,
    nome: str | None = None,
    municipio: str | None = None,
    page: int = 1,
    per_page: int = 20,
) -> list[Politico]:
    query = select(Politico)
    if cargo:
        query = query.where(Politico.cargo_atual == cargo)
    if partido:
        query = query.where(Politico.partido == partido)
    if estado:
        query = query.where(Politico.estado == estado)
    if municipio:
        query = query.where(Politico.municipio == municipio)
    if nome:
        query = query.where(Politico.nome.ilike(f"%{nome}%"))
    query = query.order_by(Politico.nome).offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    return list(result.scalars().all())


async def list_municipios(db: AsyncSession, uf: str) -> list[str]:
    from sqlalchemy import func
    stmt = (
        select(Politico.municipio)
        .where(Politico.cargo_atual == "vereador", Politico.estado == uf, Politico.municipio.isnot(None))
        .group_by(Politico.municipio)
        .order_by(Politico.municipio)
    )
    result = await db.execute(stmt)
    return [row[0] for row in result.all()]


async def get_politico(db: AsyncSession, politico_id: int) -> Politico | None:
    result = await db.execute(select(Politico).where(Politico.id == politico_id))
    return result.scalar_one_or_none()


async def count_vereadores_by_state(db: AsyncSession) -> dict[str, int]:
    """Return {uf: count} for all states with vereadores."""
    from sqlalchemy import func

    stmt = (
        select(Politico.estado, func.count(Politico.id))
        .where(Politico.cargo_atual == "vereador", Politico.estado.isnot(None))
        .group_by(Politico.estado)
    )
    result = await db.execute(stmt)
    return {row[0]: row[1] for row in result.all()}


async def search_politicos(db: AsyncSession, query: str) -> list[Politico]:
    stmt = select(Politico).where(Politico.nome.ilike(f"%{query}%")).limit(20)
    result = await db.execute(stmt)
    return list(result.scalars().all())
