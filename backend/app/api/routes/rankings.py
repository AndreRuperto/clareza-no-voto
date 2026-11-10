from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.ranking_service import get_destaques, ranking_presenca, top_gastadores

router = APIRouter(tags=["rankings"])


@router.get("/rankings/gastos")
async def get_ranking_gastos(
    limit: int = Query(10, ge=1, le=1000),
    casa: str | None = None,
    cargo: str | None = None,
    uf: str | None = None,
    partido: str | None = None,
    nome: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await top_gastadores(db, limit, casa, uf, partido, nome, cargo)


@router.get("/rankings/presenca")
async def get_ranking_presenca(
    limit: int = Query(10, ge=1, le=1000),
    casa: str | None = None,
    cargo: str | None = None,
    uf: str | None = None,
    partido: str | None = None,
    nome: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await ranking_presenca(db, limit, casa, uf, partido, nome, cargo)


@router.get("/destaques")
async def get_destaques_endpoint(db: AsyncSession = Depends(get_db)):
    return await get_destaques(db)
