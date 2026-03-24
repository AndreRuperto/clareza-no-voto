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
    data_inicio: str = Query("2025-02-01", description="YYYY-MM-DD"),
    data_fim: str = Query("2025-03-31", description="YYYY-MM-DD"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync votacoes for a single date range. Keep range small (e.g. 60 days) to avoid timeout."""
    from app.workers.sync_votacoes import _sync_votacoes_chunk
    try:
        count = await _sync_votacoes_chunk(data_inicio, data_fim)
        return {"message": f"Votacoes sincronizadas: {count} (de {data_inicio} a {data_fim})"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/etica")
async def sync_etica_now(admin: Usuario = Depends(get_admin_user)):
    """Sync ethical issues from Camara REP propositions."""
    from app.workers.sync_etica import _sync_etica_camara
    try:
        count = await _sync_etica_camara()
        return {"message": f"Etica sincronizada: {count} novos apontamentos"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/presenca")
async def sync_presenca_now(
    data_inicio: str = Query(None, description="YYYY-MM-DD (default: 90 days ago)"),
    data_fim: str = Query(None, description="YYYY-MM-DD (default: today)"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync plenary attendance for deputados from Câmara eventos API."""
    from app.workers.sync_presenca import _sync_presenca_camara
    try:
        count = await _sync_presenca_camara(data_inicio=data_inicio, data_fim=data_fim)
        return {"message": f"Presença Câmara sincronizada: {count} registros"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/presenca-senado")
async def sync_presenca_senado_now(
    data_inicio: str = Query(None, description="YYYY-MM-DD (default: 60 days ago)"),
    data_fim: str = Query(None, description="YYYY-MM-DD (default: today)"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync plenary attendance for senators from Senado voting records."""
    from app.workers.sync_presenca_senado import _sync_presenca_senado
    try:
        count = await _sync_presenca_senado(data_inicio=data_inicio, data_fim=data_fim)
        return {"message": f"Presença Senado sincronizada: {count} registros"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/indicadores")
async def sync_indicadores_now(admin: Usuario = Depends(get_admin_user)):
    """Sync socioeconomic indicators (PIB, IDEB, etc.) from IBGE."""
    from app.workers.sync_indicadores import _sync_indicadores_ibge
    try:
        count = await _sync_indicadores_ibge()
        return {"message": f"Indicadores sincronizados: {count} novos registros"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/redes-sociais")
async def sync_redes_sociais_now(admin: Usuario = Depends(get_admin_user)):
    """Scrape follower counts from TikTok, Instagram, YouTube."""
    from app.workers.sync_redes_sociais import _sync_all_redes
    try:
        await _sync_all_redes()
        return {"message": "Redes sociais atualizadas"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/all")
async def sync_all_now(admin: Usuario = Depends(get_admin_user)):
    from app.workers.sync_camara import _sync_deputados
    from app.workers.sync_senado import _sync_senadores
    from app.workers.sync_gastos import _sync_gastos_camara
    from app.workers.sync_votacoes import _sync_votacoes_camara
    from app.workers.sync_etica import _sync_etica_camara
    from app.workers.sync_presenca import _sync_presenca_camara
    from app.workers.sync_presenca_senado import _sync_presenca_senado
    from app.workers.sync_indicadores import _sync_indicadores_ibge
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
    try:
        await _sync_etica_camara()
        results["etica"] = "ok"
    except Exception as e:
        results["etica"] = f"erro: {e}"
    try:
        await _sync_presenca_camara()
        results["presenca_camara"] = "ok"
    except Exception as e:
        results["presenca_camara"] = f"erro: {e}"
    try:
        await _sync_presenca_senado()
        results["presenca_senado"] = "ok"
    except Exception as e:
        results["presenca_senado"] = f"erro: {e}"
    try:
        await _sync_indicadores_ibge()
        results["indicadores"] = "ok"
    except Exception as e:
        results["indicadores"] = f"erro: {e}"
    try:
        from app.workers.sync_redes_sociais import _sync_all_redes
        await _sync_all_redes()
        results["redes_sociais"] = "ok"
    except Exception as e:
        results["redes_sociais"] = f"erro: {e}"
    return {"message": "Sync completo", "results": results}
