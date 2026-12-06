from sqlalchemy import case, select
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
    query = _filtrar(select(Politico), cargo, partido, estado, nome, municipio)
    # Sem filtro de cargo, quem representa o estado no Congresso vem antes dos vereadores:
    # buscar "Bahia" (ou filtrar BA) não pode abrir com milhares de vereadores
    prioridade = case((Politico.cargo_atual == "senador", 0), (Politico.cargo_atual == "deputado", 1), else_=2)
    query = query.order_by(prioridade, Politico.nome, Politico.id).offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    return list(result.scalars().all())


def _filtrar(query, cargo, partido, estado, nome, municipio):
    """Mesmos filtros para a lista e para a contagem."""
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
    return query


async def count_politicos(
    db: AsyncSession,
    cargo: str | None = None,
    partido: str | None = None,
    estado: str | None = None,
    nome: str | None = None,
    municipio: str | None = None,
) -> int:
    from sqlalchemy import func
    query = _filtrar(select(func.count(Politico.id)), cargo, partido, estado, nome, municipio)
    return (await db.execute(query)).scalar_one()


async def count_por_cargo(
    db: AsyncSession,
    cargo: str | None = None,
    partido: str | None = None,
    estado: str | None = None,
    nome: str | None = None,
    municipio: str | None = None,
) -> dict[str, int]:
    """Mesmo filtro do total, separado por cargo (a busca por estado mostra senadores e deputados à parte)."""
    from sqlalchemy import func
    query = _filtrar(select(Politico.cargo_atual, func.count(Politico.id)), cargo, partido, estado, nome, municipio)
    linhas = (await db.execute(query.group_by(Politico.cargo_atual))).all()
    return {c or "outro": n for c, n in linhas}


async def opcoes_filtro(db: AsyncSession) -> dict[str, list[dict]]:
    """Cargos e partidos que existem na base, com quantos parlamentares cada um tem."""
    from sqlalchemy import func
    saida: dict[str, list[dict]] = {}
    for chave, coluna in (("cargos", Politico.cargo_atual), ("partidos", Politico.partido)):
        stmt = (
            select(coluna, func.count(Politico.id))
            .where(coluna.isnot(None), coluna != "")
            .group_by(coluna)
            .order_by(func.count(Politico.id).desc())
        )
        saida[chave] = [{"valor": v, "total": t} for v, t in (await db.execute(stmt)).all()]
    return saida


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
