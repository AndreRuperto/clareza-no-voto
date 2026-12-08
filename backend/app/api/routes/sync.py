import logging
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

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


def _iso(d: date | None) -> str | None:
    """Os workers recebem a data como texto YYYY-MM-DD; a rota já validou o formato."""
    return d.isoformat() if d else None


async def _enfileirar(chave: str) -> JSONResponse:
    """Passa a sincronização para a fila do painel (Celery, ou tarefa na própria API) e responde 202 na hora.

    Assim a requisição não fica aberta enquanto a coleta roda, e a execução aparece no painel de sincronização.
    """
    from app.services import sync_jobs

    try:
        r = await sync_jobs.disparar(chave, origem="manual")
    except sync_jobs.JaEmAndamento as e:
        raise HTTPException(status_code=409, detail=f"Já há uma execução de '{chave}' na fila ou rodando (id {e.execucao.id})") from e
    return JSONResponse(status_code=202, content={
        "message": "Sincronização enfileirada; acompanhe no painel de sincronização",
        **r,
    })


@router.post("/deputados", status_code=202)
async def sync_deputados_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira o cadastro de parlamentares (deputados e senadores, o mesmo job do painel)."""
    return await _enfileirar("cadastro")


@router.post("/senadores", status_code=202)
async def sync_senadores_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira o cadastro de parlamentares (deputados e senadores, o mesmo job do painel)."""
    return await _enfileirar("cadastro")


@router.post("/gastos", status_code=202)
async def sync_gastos_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira os gastos da cota (deputados e senadores), o mesmo job do painel, com a trava de execução única.

    Antes rodava um lote (offset/limit) dentro da requisição, fora da fila: duas chamadas seguidas disputavam
    os mesmos deputados e a execução não aparecia no painel.
    """
    return await _enfileirar("gastos")


@router.post("/votacoes")
async def sync_votacoes_now(
    data_inicio: date = Query(date(2025, 2, 1), description="YYYY-MM-DD"),
    data_fim: date = Query(date(2025, 3, 31), description="YYYY-MM-DD"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync votacoes for a single date range. Keep range small (e.g. 60 days) to avoid timeout."""
    from app.workers.sync_votacoes import _sync_votacoes_chunk
    try:
        count = await _sync_votacoes_chunk(data_inicio.isoformat(), data_fim.isoformat())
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


@router.post("/etica", status_code=202)
async def sync_etica_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira a busca de representações no Conselho de Ética da Câmara."""
    return await _enfileirar("etica")


@router.post("/presenca")
async def sync_presenca_now(
    data_inicio: date | None = Query(None, description="YYYY-MM-DD (default: 90 days ago)"),
    data_fim: date | None = Query(None, description="YYYY-MM-DD (default: today)"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync plenary attendance for deputados from Câmara eventos API."""
    from app.workers.sync_presenca import _sync_presenca_camara
    try:
        count = await _sync_presenca_camara(data_inicio=_iso(data_inicio), data_fim=_iso(data_fim))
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
    data_inicio: date | None = Query(None, description="YYYY-MM-DD (default: 60 days ago)"),
    data_fim: date | None = Query(None, description="YYYY-MM-DD (default: today)"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync votacoes from Senado API with individual senator votes."""
    from app.workers.sync_votacoes_senado import _sync_votacoes_senado
    try:
        count = await _sync_votacoes_senado(data_inicio=_iso(data_inicio), data_fim=_iso(data_fim))
        return {"message": f"Votações Senado sincronizadas: {count} novas votações (de {data_inicio} a {data_fim})"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/presenca-senado")
async def sync_presenca_senado_now(
    data_inicio: date | None = Query(None, description="YYYY-MM-DD (default: 60 days ago)"),
    data_fim: date | None = Query(None, description="YYYY-MM-DD (default: today)"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync plenary attendance for senators from Senado voting records."""
    from app.workers.sync_presenca_senado import _sync_presenca_senado
    try:
        count = await _sync_presenca_senado(data_inicio=_iso(data_inicio), data_fim=_iso(data_fim))
        return {"message": f"Presença Senado sincronizada: {count} registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/indicadores", status_code=202)
async def sync_indicadores_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira os indicadores do IBGE."""
    return await _enfileirar("indicadores")


@router.post("/redes-sociais", status_code=202)
async def sync_redes_sociais_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira a atualização das redes sociais."""
    return await _enfileirar("redes")


@router.post("/financiamento")
async def sync_financiamento_now(admin: Usuario = Depends(get_admin_user)):
    """Sync campaign finance data from TSE DivulgaCandContas."""
    from app.workers.sync_financiamento import _sync_financiamento
    try:
        count = await _sync_financiamento()
        return {"message": f"Financiamento sincronizado: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/emendas", status_code=202)
async def sync_emendas_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira as emendas parlamentares."""
    return await _enfileirar("emendas")


@router.post("/processos", status_code=202)
async def sync_processos_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira os processos judiciais (DataJud); demora horas."""
    return await _enfileirar("processos")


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
        raise HTTPException(status_code=503, detail="Fila Celery/Redis indisponível") from None
    return {"message": "Importação enfileirada", "ano": ano, "task_id": tarefa.id}


@router.post("/all", status_code=202)
async def sync_all_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira o job "Rodar tudo" do painel."""
    return await _enfileirar("tudo")
