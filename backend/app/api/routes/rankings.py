from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.ranking_service import get_destaques, ranking_presenca, top_gastadores
from app.services.rankings_extras import (
    ranking_emendas,
    ranking_fidelidade,
    ranking_financiamento,
    ranking_processos,
    universo_dos_rankings,
)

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


@router.get("/rankings/universo")
async def get_universo_dos_rankings(
    casa: str | None = None,
    cargo: str | None = None,
    uf: str | None = None,
    partido: str | None = None,
    nome: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """Deputados e senadores em exercício com estes filtros, para contar quem não tem dado num ranking."""
    return await universo_dos_rankings(db, casa, uf, partido, nome, cargo)


def _rota_extra(caminho: str, funcao):
    async def rota(
        limit: int = Query(1000, ge=1, le=1000),
        casa: str | None = None,
        cargo: str | None = None,
        uf: str | None = None,
        partido: str | None = None,
        nome: str | None = None,
        db: AsyncSession = Depends(get_db),
    ):
        return await funcao(db, limit, casa, uf, partido, nome, cargo)

    rota.__name__ = f"get_ranking_{caminho}"
    router.add_api_route(f"/rankings/{caminho}", rota, methods=["GET"], name=rota.__name__)


for _caminho, _funcao in (
    ("fidelidade", ranking_fidelidade),
    ("emendas", ranking_emendas),
    ("processos", ranking_processos),
    ("financiamento", ranking_financiamento),
):
    _rota_extra(_caminho, _funcao)


@router.get("/destaques")
async def get_destaques_endpoint(db: AsyncSession = Depends(get_db)):
    return await get_destaques(db)
