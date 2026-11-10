from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.gasto import Gasto
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.votacao import Votacao


async def top_gastadores(
    db: AsyncSession,
    limit: int = 10,
    casa: str | None = None,
    uf: str | None = None,
    partido: str | None = None,
    nome: str | None = None,
    cargo: str | None = None,
) -> list[dict]:
    stmt = (
        select(
            Politico.id,
            Politico.nome,
            Politico.partido,
            Politico.estado,
            Politico.cargo_atual,
            Politico.foto_url,
            func.sum(Gasto.valor).label("total_gastos"),
        )
        .join(Gasto, Gasto.politico_id == Politico.id)
        .group_by(Politico.id, Politico.nome, Politico.partido, Politico.estado, Politico.cargo_atual, Politico.foto_url)
        .order_by(func.sum(Gasto.valor).desc())
        .limit(limit)
    )
    if casa:
        cargo = "deputado" if casa == "camara" else "senador"
        stmt = stmt.where(Politico.cargo_atual == cargo)
    if uf:
        stmt = stmt.where(Politico.estado == uf)
    if partido:
        stmt = stmt.where(Politico.partido == partido)
    if nome:
        stmt = stmt.where(Politico.nome.ilike(f"%{nome}%"))
    if cargo:
        stmt = stmt.where(Politico.cargo_atual == cargo)
    result = await db.execute(stmt)
    return [
        {
            "id": row.id,
            "nome": row.nome,
            "partido": row.partido,
            "estado": row.estado,
            "cargo_atual": row.cargo_atual,
            "foto_url": row.foto_url,
            "total_gastos": float(row.total_gastos),
        }
        for row in result.all()
    ]


async def ranking_presenca(
    db: AsyncSession,
    limit: int = 10,
    casa: str | None = None,
    uf: str | None = None,
    partido: str | None = None,
    nome: str | None = None,
    cargo: str | None = None,
) -> list[dict]:
    total = func.count(Presenca.id).label("total")
    presentes = func.count(
        func.nullif(Presenca.presente, False)
    ).label("presentes")
    justificadas = func.sum(
        case((and_(Presenca.presente == False, Presenca.justificativa.isnot(None)), 1), else_=0)  # noqa: E712
    ).label("justificadas")

    stmt = (
        select(
            Politico.id,
            Politico.nome,
            Politico.partido,
            Politico.estado,
            Politico.cargo_atual,
            Politico.foto_url,
            total,
            presentes,
            justificadas,
        )
        .join(Presenca, Presenca.politico_id == Politico.id)
        .group_by(Politico.id, Politico.nome, Politico.partido, Politico.estado, Politico.cargo_atual, Politico.foto_url)
        # Ordena pelo percentual, não pelo número absoluto, para não favorecer quem teve mais sessões
        .order_by((presentes * 1.0 / total).desc(), total.desc())
        .limit(limit)
    )
    if casa:
        cargo = "deputado" if casa == "camara" else "senador"
        stmt = stmt.where(Politico.cargo_atual == cargo)
    if uf:
        stmt = stmt.where(Politico.estado == uf)
    if partido:
        stmt = stmt.where(Politico.partido == partido)
    if nome:
        stmt = stmt.where(Politico.nome.ilike(f"%{nome}%"))
    if cargo:
        stmt = stmt.where(Politico.cargo_atual == cargo)
    else:
        # Ex-deputados de legislaturas passadas têm faltas gravadas em sessões fora do mandato
        # (a sincronização marcava ausente todo deputado conhecido); sem cargo explícito, ficam fora.
        stmt = stmt.where(Politico.cargo_atual != "ex-deputado")
    result = await db.execute(stmt)
    return [
        {
            "id": row.id,
            "nome": row.nome,
            "partido": row.partido,
            "estado": row.estado,
            "cargo_atual": row.cargo_atual,
            "foto_url": row.foto_url,
            "total_sessoes": row.total,
            "presencas": row.presentes,
            "percentual": round(row.presentes / row.total * 100, 1) if row.total > 0 else 0,
            "faltas_justificadas": int(row.justificadas or 0),
        }
        for row in result.all()
    ]


async def get_destaques(db: AsyncSession) -> dict:
    # Top gastador
    top_gasto = await top_gastadores(db, limit=1)

    # Most absent politician
    faltas_expr = func.sum(case((Presenca.presente == False, 1), else_=0)).label("faltas")  # noqa: E712
    mais_faltoso_stmt = (
        select(
            Politico.id,
            Politico.nome,
            Politico.partido,
            Politico.estado,
            func.count(Presenca.id).label("total_sessoes"),
            faltas_expr,
        )
        .join(Presenca, Presenca.politico_id == Politico.id)
        .group_by(Politico.id, Politico.nome, Politico.partido, Politico.estado)
        .order_by(faltas_expr.desc())
        .limit(1)
    )
    result = await db.execute(mais_faltoso_stmt)
    mais_faltoso_rows = [
        {
            "id": row.id,
            "nome": row.nome,
            "partido": row.partido,
            "estado": row.estado,
            "total_sessoes": row.total_sessoes,
            "faltas": row.faltas,
        }
        for row in result.all()
    ]

    # Latest votacao
    votacao_result = await db.execute(
        select(Votacao).order_by(Votacao.data.desc()).limit(1)
    )
    votacao_recente = votacao_result.scalar_one_or_none()

    return {
        "top_gastador": top_gasto[0] if top_gasto else None,
        "mais_faltoso": mais_faltoso_rows[0] if mais_faltoso_rows else None,
        "votacao_recente": {
            "id": votacao_recente.id,
            "descricao": votacao_recente.descricao,
            "data": str(votacao_recente.data),
            "resultado": votacao_recente.resultado,
        } if votacao_recente else None,
    }
