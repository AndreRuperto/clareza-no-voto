from sqlalchemy import String, cast, delete, insert, literal, select, union_all
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.gasto import Gasto
from app.models.politico import Politico
from app.models.usuario import usuario_politico_seguido
from app.models.etica import ApontamentoEtico
from app.models.votacao import Votacao, VotoPolitico


async def follow_politico(db: AsyncSession, user_id: int, politico_id: int) -> None:
    stmt = insert(usuario_politico_seguido).values(
        usuario_id=user_id, politico_id=politico_id
    )
    await db.execute(stmt)
    await db.commit()


async def unfollow_politico(db: AsyncSession, user_id: int, politico_id: int) -> None:
    stmt = delete(usuario_politico_seguido).where(
        usuario_politico_seguido.c.usuario_id == user_id,
        usuario_politico_seguido.c.politico_id == politico_id,
    )
    await db.execute(stmt)
    await db.commit()


async def get_seguidos(db: AsyncSession, user_id: int) -> list[int]:
    stmt = select(usuario_politico_seguido.c.politico_id).where(
        usuario_politico_seguido.c.usuario_id == user_id
    )
    result = await db.execute(stmt)
    return [row[0] for row in result.all()]


async def get_feed(
    db: AsyncSession, user_id: int, page: int = 1, per_page: int = 20
) -> list[dict]:
    seguidos = await get_seguidos(db, user_id)
    if not seguidos:
        return []

    # Recent gastos from followed politicos
    gastos_stmt = (
        select(
            literal("gasto").label("tipo"),
            Gasto.data.label("data"),
            Politico.nome.label("politico_nome"),
            Politico.id.label("politico_id"),
            cast(Gasto.valor, String).label("valor"),
            Gasto.categoria.label("descricao"),
            literal("").label("casa"),
        )
        .join(Politico, Politico.id == Gasto.politico_id)
        .where(Gasto.politico_id.in_(seguidos))
    )

    # Recent votacoes from followed politicos
    votacoes_stmt = (
        select(
            literal("votacao").label("tipo"),
            Votacao.data.label("data"),
            Politico.nome.label("politico_nome"),
            Politico.id.label("politico_id"),
            VotoPolitico.voto.label("valor"),
            Votacao.descricao.label("descricao"),
            Votacao.casa.label("casa"),
        )
        .join(VotoPolitico, VotoPolitico.votacao_id == Votacao.id)
        .join(Politico, Politico.id == VotoPolitico.politico_id)
        .where(VotoPolitico.politico_id.in_(seguidos))
    )

    # Recent etica entries from followed politicos
    etica_stmt = (
        select(
            literal("etica").label("tipo"),
            ApontamentoEtico.data.label("data"),
            Politico.nome.label("politico_nome"),
            Politico.id.label("politico_id"),
            cast(ApontamentoEtico.status, String).label("valor"),
            ApontamentoEtico.descricao.label("descricao"),
            ApontamentoEtico.tipo.label("casa"),
        )
        .join(Politico, Politico.id == ApontamentoEtico.politico_id)
        .where(ApontamentoEtico.politico_id.in_(seguidos))
    )

    combined = union_all(gastos_stmt, votacoes_stmt, etica_stmt).subquery()
    final = (
        select(combined)
        .order_by(combined.c.data.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    result = await db.execute(final)
    return [
        {
            "tipo": row.tipo,
            "data": str(row.data),
            "politico_nome": row.politico_nome,
            "politico_id": row.politico_id,
            "valor": str(row.valor),
            "descricao": row.descricao,
            "casa": row.casa,
        }
        for row in result.all()
    ]
