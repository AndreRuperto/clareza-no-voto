from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_admin_user
from app.core.database import get_db
from app.models.etica import ApontamentoEtico
from app.models.promessa import Promessa
from app.models.usuario import Usuario

router = APIRouter(prefix="/admin", tags=["admin"])


class PromessaCreate(BaseModel):
    politico_id: int
    texto: str
    categoria: str | None = None
    fonte_url: str | None = None
    data_promessa: date | None = None
    status: str = "impossivel_avaliar"


class PromessaUpdate(BaseModel):
    texto: str | None = None
    categoria: str | None = None
    fonte_url: str | None = None
    status: str | None = None
    verificado_por: str | None = None


class EticaCreate(BaseModel):
    politico_id: int
    tipo: str
    descricao: str | None = None
    fonte_url: str | None = None
    data: date | None = None
    status: str = "em_andamento"


class EticaUpdate(BaseModel):
    tipo: str | None = None
    descricao: str | None = None
    fonte_url: str | None = None
    status: str | None = None
    verificado_por: str | None = None


@router.post("/promessas", status_code=status.HTTP_201_CREATED)
async def create_promessa(
    data: PromessaCreate,
    admin: Usuario = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    values = data.model_dump()
    values["verificado_por"] = admin.nome
    values["data_verificacao"] = date.today()
    promessa = Promessa(**values)
    db.add(promessa)
    await db.commit()
    await db.refresh(promessa)
    return {"id": promessa.id, "texto": promessa.texto}


@router.put("/promessas/{promessa_id}")
async def update_promessa(
    promessa_id: int,
    data: PromessaUpdate,
    admin: Usuario = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Promessa).where(Promessa.id == promessa_id))
    promessa = result.scalar_one_or_none()
    if not promessa:
        raise HTTPException(status_code=404, detail="Promessa não encontrada")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(promessa, key, value)
    promessa.verificado_por = admin.nome
    promessa.data_verificacao = date.today()
    await db.commit()
    await db.refresh(promessa)
    return {"id": promessa.id, "texto": promessa.texto, "status": promessa.status}


@router.post("/etica", status_code=status.HTTP_201_CREATED)
async def create_etica(
    data: EticaCreate,
    admin: Usuario = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    values = data.model_dump()
    values["verificado_por"] = admin.nome
    values["data_verificacao"] = date.today()
    apontamento = ApontamentoEtico(**values)
    db.add(apontamento)
    await db.commit()
    await db.refresh(apontamento)
    return {"id": apontamento.id, "tipo": apontamento.tipo}


@router.put("/etica/{etica_id}")
async def update_etica(
    etica_id: int,
    data: EticaUpdate,
    admin: Usuario = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ApontamentoEtico).where(ApontamentoEtico.id == etica_id)
    )
    apontamento = result.scalar_one_or_none()
    if not apontamento:
        raise HTTPException(status_code=404, detail="Apontamento não encontrado")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(apontamento, key, value)
    apontamento.verificado_por = admin.nome
    apontamento.data_verificacao = date.today()
    await db.commit()
    await db.refresh(apontamento)
    return {"id": apontamento.id, "tipo": apontamento.tipo, "status": apontamento.status}
