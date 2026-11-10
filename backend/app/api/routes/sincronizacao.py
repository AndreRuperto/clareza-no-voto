"""Painel de sincronização: lista os jobs, dispara sob demanda e mostra o histórico."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_admin_user
from app.core.database import get_db
from app.models.sync_execution import SyncExecution
from app.models.usuario import Usuario
from app.services import sync_jobs

router = APIRouter(prefix="/admin/sincronizacao", tags=["admin", "sincronizacao"])


def _iso(d: datetime | None) -> str | None:
    if d is None:
        return None
    return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).isoformat()


def _execucao(e: SyncExecution) -> dict:
    return {
        "id": e.id,
        "job": e.source,
        "origem": e.origin,
        "executor": e.executor,
        "status": e.status,
        "progresso": e.progresso,
        "registros": e.records,
        "inicio": _iso(e.started_at),
        "fim": _iso(e.finished_at),
        "batimento": _iso(e.heartbeat_at),
        "erro": e.error_message,
    }


@router.get("")
async def painel(
    limite: int = Query(30, ge=1, le=200),
    admin: Usuario = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db),
):
    await sync_jobs.marcar_interrompidas()
    historico = (await db.execute(
        select(SyncExecution).where(SyncExecution.source.in_(list(sync_jobs.JOBS)))
        .order_by(SyncExecution.id.desc()).limit(limite)
    )).scalars().all()
    ultima_por_job: dict[str, dict] = {}
    for e in historico:
        ultima_por_job.setdefault(e.source, _execucao(e))
    ativos = {e.source: _execucao(e) for e in await sync_jobs.em_andamento()}
    return {
        "jobs": [
            {
                "chave": j.chave, "titulo": j.titulo, "descricao": j.descricao,
                "aceita_periodo": j.aceita_periodo, "periodo_padrao": j.periodo_padrao,
                "em_andamento": ativos.get(j.chave),
                "ultima": ultima_por_job.get(j.chave),
            }
            for j in sync_jobs.JOBS.values()
        ],
        "rotina_devida": await sync_jobs.rotina_devida(),
        "historico": [_execucao(e) for e in historico],
    }


@router.post("/{chave}", status_code=202)
async def rodar(
    chave: str,
    dias: int | None = Query(None, ge=1, le=1500, description="Período em dias, para jobs que aceitam"),
    admin: Usuario = Depends(get_admin_user),
):
    job = sync_jobs.JOBS.get(chave)
    if not job:
        raise HTTPException(status_code=404, detail="Job desconhecido")
    try:
        return await sync_jobs.disparar(chave, origem="painel", dias=dias if job.aceita_periodo else None)
    except sync_jobs.JaEmAndamento as e:
        raise HTTPException(status_code=409, detail={
            "mensagem": f"{job.titulo} já está rodando", "execucao": _execucao(e.execucao),
        })
