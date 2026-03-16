from fastapi import APIRouter, Depends, HTTPException, Query
from app.core.auth import get_admin_user
from app.models.usuario import Usuario

router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("/deputados")
async def sync_deputados_now(admin: Usuario = Depends(get_admin_user)):
    from app.workers.sync_camara import _sync_deputados
    try:
        await _sync_deputados()
        return {"message": "Deputados sincronizados com sucesso"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/senadores")
async def sync_senadores_now(admin: Usuario = Depends(get_admin_user)):
    from app.workers.sync_senado import _sync_senadores
    try:
        await _sync_senadores()
        return {"message": "Senadores sincronizados com sucesso"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/gastos")
async def sync_gastos_now(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync gastos in batches. Use offset/limit to paginate through deputados."""
    from app.workers.sync_gastos import _sync_gastos_batch
    try:
        count = await _sync_gastos_batch(offset=offset, limit=limit)
        return {"message": f"Gastos sincronizados para {count} deputados (offset={offset}, limit={limit})"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/votacoes")
async def sync_votacoes_now(
    data_inicio: str = Query(None, description="YYYY-MM-DD, default 2025-02-01"),
    data_fim: str = Query(None, description="YYYY-MM-DD, default 2025-12-31"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync votacoes in 90-day chunks. Optionally specify date range."""
    from app.workers.sync_votacoes import _sync_votacoes_batch
    try:
        total = await _sync_votacoes_batch(data_inicio=data_inicio, data_fim=data_fim)
        return {"message": f"Votacoes sincronizadas ({total} processadas)"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/all")
async def sync_all_now(admin: Usuario = Depends(get_admin_user)):
    from app.workers.sync_camara import _sync_deputados
    from app.workers.sync_senado import _sync_senadores
    from app.workers.sync_gastos import _sync_gastos_camara
    from app.workers.sync_votacoes import _sync_votacoes_camara
    results = {}
    try:
        await _sync_deputados()
        results["deputados"] = "ok"
    except Exception as e:
        results["deputados"] = f"erro: {e}"
    try:
        await _sync_senadores()
        results["senadores"] = "ok"
    except Exception as e:
        results["senadores"] = f"erro: {e}"
    try:
        await _sync_gastos_camara()
        results["gastos"] = "ok"
    except Exception as e:
        results["gastos"] = f"erro: {e}"
    try:
        await _sync_votacoes_camara()
        results["votacoes"] = "ok"
    except Exception as e:
        results["votacoes"] = f"erro: {e}"
    return {"message": "Sync completo", "results": results}
