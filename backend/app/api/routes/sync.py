import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from app.core.auth import get_admin_user
from app.models.usuario import Usuario

logger = logging.getLogger(__name__)


def _erro_interno() -> HTTPException:
    """Chamar dentro do except: grava o erro completo no log e devolve só uma mensagem genérica.

    A mensagem da exceção pode trazer URL de banco, caminho de arquivo ou resposta de API externa.
    """
    logger.exception("Falha numa rota de sincronização")
    return HTTPException(status_code=500, detail="Falha interna na sincronização; detalhes no log do servidor")

router = APIRouter(prefix="/sync", tags=["sync"])


@router.post("/deputados")
async def sync_deputados_now(admin: Usuario = Depends(get_admin_user)):
    from app.workers.sync_camara import _sync_deputados
    try:
        await _sync_deputados()
        return {"message": "Deputados sincronizados com sucesso"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/senadores")
async def sync_senadores_now(admin: Usuario = Depends(get_admin_user)):
    from app.workers.sync_senado import _sync_senadores
    try:
        await _sync_senadores()
        return {"message": "Senadores sincronizados com sucesso"}
    except Exception as e:
        raise _erro_interno() from e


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
        raise _erro_interno() from e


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
        raise _erro_interno() from e


@router.post("/orientacoes")
async def sync_orientacoes_now(
    limite: int = Query(200, ge=1, le=2000, description="Máximo de votações processadas por chamada"),
    admin: Usuario = Depends(get_admin_user),
):
    """Busca a orientação das bancadas nas votações da Câmara que ainda não têm nenhuma."""
    from app.workers.sync_orientacoes import _sync_orientacoes_camara
    try:
        count = await _sync_orientacoes_camara(limite=limite)
        return {"message": f"Orientacoes sincronizadas: {count}"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/etica")
async def sync_etica_now(admin: Usuario = Depends(get_admin_user)):
    """Sync ethical issues from Camara REP propositions."""
    from app.workers.sync_etica import _sync_etica_camara
    try:
        count = await _sync_etica_camara()
        return {"message": f"Etica sincronizada: {count} novos apontamentos"}
    except Exception as e:
        raise _erro_interno() from e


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
        raise _erro_interno() from e


@router.post("/gastos-senado")
async def sync_gastos_senado_now(
    ano: int = Query(None, description="Year (default: current year)"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync CEAPS expenses for senators from bulk CSV files."""
    from app.workers.sync_gastos_senado import _sync_gastos_senado
    try:
        count = await _sync_gastos_senado(ano=ano)
        return {"message": f"Gastos Senado sincronizados: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/votacoes-senado")
async def sync_votacoes_senado_now(
    data_inicio: str = Query(None, description="YYYY-MM-DD (default: 60 days ago)"),
    data_fim: str = Query(None, description="YYYY-MM-DD (default: today)"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync votacoes from Senado API with individual senator votes."""
    from app.workers.sync_votacoes_senado import _sync_votacoes_senado
    try:
        count = await _sync_votacoes_senado(data_inicio=data_inicio, data_fim=data_fim)
        return {"message": f"Votações Senado sincronizadas: {count} novas votações (de {data_inicio} a {data_fim})"}
    except Exception as e:
        raise _erro_interno() from e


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
        raise _erro_interno() from e


@router.post("/indicadores")
async def sync_indicadores_now(admin: Usuario = Depends(get_admin_user)):
    """Sync socioeconomic indicators (PIB, IDEB, etc.) from IBGE."""
    from app.workers.sync_indicadores import _sync_indicadores_ibge
    try:
        count = await _sync_indicadores_ibge()
        return {"message": f"Indicadores sincronizados: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/redes-sociais")
async def sync_redes_sociais_now(admin: Usuario = Depends(get_admin_user)):
    """Scrape follower counts from TikTok, Instagram, YouTube."""
    from app.workers.sync_redes_sociais import _sync_all_redes
    try:
        await _sync_all_redes()
        return {"message": "Redes sociais atualizadas"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/financiamento")
async def sync_financiamento_now(admin: Usuario = Depends(get_admin_user)):
    """Sync campaign finance data from TSE DivulgaCandContas."""
    from app.workers.sync_financiamento import _sync_financiamento
    try:
        count = await _sync_financiamento()
        return {"message": f"Financiamento sincronizado: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/emendas")
async def sync_emendas_now(admin: Usuario = Depends(get_admin_user)):
    """Sync parliamentary amendments from TransfereGov."""
    from app.workers.sync_emendas import _sync_emendas
    try:
        count = await _sync_emendas()
        return {"message": f"Emendas sincronizadas: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/processos")
async def sync_processos_now(admin: Usuario = Depends(get_admin_user)):
    """Sync judicial processes from DataJud/CNJ."""
    from app.workers.sync_processos import _sync_processos
    try:
        count = await _sync_processos()
        return {"message": f"Processos sincronizados: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/vereadores-tse")
async def sync_vereadores_tse_now(admin: Usuario = Depends(get_admin_user)):
    """Import elected vereadores from TSE 2024 bulk CSV data."""
    from app.workers.sync_vereadores_tse import _sync_vereadores_tse
    try:
        count = await _sync_vereadores_tse()
        return {"message": f"Vereadores TSE sincronizados: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/redes-vereadores-tse")
async def sync_redes_vereadores_tse_now(admin: Usuario = Depends(get_admin_user)):
    """Import social media links for vereadores from TSE 2024 bulk CSV data."""
    from app.workers.sync_redes_vereadores_tse import _sync_redes_vereadores_tse
    try:
        count = await _sync_redes_vereadores_tse()
        return {"message": f"Redes vereadores TSE sincronizadas: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/financiamento-vereadores-tse")
async def sync_financiamento_vereadores_tse_now(
    limit: int = Query(None, description="Max candidates to process (for testing)"),
    admin: Usuario = Depends(get_admin_user),
):
    """Import campaign finance for vereadores from TSE bulk CSV data."""
    from app.workers.sync_financiamento_vereadores_tse import (
        _sync_financiamento_vereadores_tse,
    )
    try:
        count = await _sync_financiamento_vereadores_tse(limit=limit)
        return {"message": f"Financiamento vereadores TSE sincronizado: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/noticias")
async def sync_noticias_now(
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync news from Google News RSS for politicians in batches."""
    from app.workers.sync_noticias import _sync_noticias
    try:
        count = await _sync_noticias(offset=offset, limit=limit)
        return {"message": f"Noticias sincronizadas: {count} novas (offset={offset}, limit={limit})"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/eleitos-tse", status_code=202)
async def sync_eleitos_tse_now(
    ano: int = Query(..., description="2022 para cargos estaduais; 2024 para municipais"),
    admin: Usuario = Depends(get_admin_user),
):
    """Enfileira importação grande, sem manter requisição HTTP aberta."""
    if ano not in (2022, 2024):
        raise HTTPException(status_code=422, detail="Use ano=2022 ou ano=2024")
    from app.workers.celery_app import celery_app
    if celery_app is None:
        raise HTTPException(status_code=503, detail="Celery indisponível")
    try:
        tarefa = celery_app.send_task(
            "app.workers.sync_eleitos_tse.sync_eleitos_tse", kwargs={"ano": ano}
        )
    except Exception:
        raise HTTPException(status_code=503, detail="Fila Celery/Redis indisponível")
    return {"message": "Importação enfileirada", "ano": ano, "task_id": tarefa.id}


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
        from app.workers.sync_gastos_senado import _sync_gastos_senado
        await _sync_gastos_senado()
        results["gastos_senado"] = "ok"
    except Exception as e:
        results["gastos_senado"] = f"erro: {e}"
    try:
        from app.workers.sync_votacoes_senado import _sync_votacoes_senado
        await _sync_votacoes_senado()
        results["votacoes_senado"] = "ok"
    except Exception as e:
        results["votacoes_senado"] = f"erro: {e}"
    try:
        from app.workers.sync_redes_sociais import _sync_all_redes
        await _sync_all_redes()
        results["redes_sociais"] = "ok"
    except Exception as e:
        results["redes_sociais"] = f"erro: {e}"
    try:
        from app.workers.sync_financiamento import _sync_financiamento
        await _sync_financiamento()
        results["financiamento"] = "ok"
    except Exception as e:
        results["financiamento"] = f"erro: {e}"
    try:
        from app.workers.sync_emendas import _sync_emendas
        await _sync_emendas()
        results["emendas"] = "ok"
    except Exception as e:
        results["emendas"] = f"erro: {e}"
    try:
        from app.workers.sync_processos import _sync_processos
        await _sync_processos()
        results["processos"] = "ok"
    except Exception as e:
        results["processos"] = f"erro: {e}"
    return {"message": "Sync completo", "results": results}
