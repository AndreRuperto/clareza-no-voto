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
