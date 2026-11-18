from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.database import get_db
from app.models.usuario import Usuario
from app.services.feed_service import follow_politico, get_feed, get_seguidos, unfollow_politico
from app.services.politico_service import get_politico

router = APIRouter(tags=["feed"])


@router.get("/feed")
async def feed(
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await get_feed(db, user.id, page, per_page)


@router.get("/seguindo/{politico_id}")
async def check_seguindo(
    politico_id: int,
    user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    seguidos = await get_seguidos(db, user.id)
    return {"seguindo": politico_id in seguidos}


@router.post("/seguir/{politico_id}", status_code=201)
async def seguir(
    politico_id: int,
    user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    politico = await get_politico(db, politico_id)
    if not politico:
        raise HTTPException(status_code=404, detail="Político não encontrado")
    seguidos = await get_seguidos(db, user.id)
    if politico_id in seguidos:
        raise HTTPException(status_code=400, detail="Você já segue este político")
    await follow_politico(db, user.id, politico_id)
    return {"detail": "Seguindo"}


@router.delete("/seguir/{politico_id}")
async def deixar_de_seguir(
    politico_id: int,
    user: Usuario = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await unfollow_politico(db, user.id, politico_id)
    return {"detail": "Deixou de seguir"}
