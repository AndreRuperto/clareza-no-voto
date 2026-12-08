"""Indicadores operacionais acessíveis apenas a administradores."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_admin_user
from app.core.database import get_db
from app.models.usuario import Usuario
from app.services.data_quality import calcular_cobertura

router = APIRouter(prefix="/admin/dados", tags=["admin", "qualidade"])


@router.get("/cobertura")
async def cobertura(
    uf: str | None = Query(None, min_length=2, max_length=2),
    admin: Usuario = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    return await calcular_cobertura(db, uf=uf.upper() if uf else None)

# Contadores públicos da página inicial, provenientes do banco.
public_router = APIRouter(tags=["dados"])


@public_router.get("/dados/resumo")
async def resumo_publico(db: AsyncSession = Depends(get_db)):
    from sqlalchemy import func, select

    from app.models.gasto import Gasto
    from app.models.politico import Politico

    rows = (await db.execute(
        select(Politico.cargo_atual, func.count(Politico.id))
        .group_by(Politico.cargo_atual)
    )).all()
    counts = dict(rows)
    gastos = (await db.scalar(select(func.count(Gasto.id)))) or 0
    return {
        "deputados": counts.get("deputado", 0),
        "senadores": counts.get("senador", 0),
        "gastos": gastos,
        "total_politicos": sum(counts.values()),
    }
