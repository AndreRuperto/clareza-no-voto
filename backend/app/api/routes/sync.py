import asyncio
import logging
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import JSONResponse

from app.api.routes.politicos import _so_parametros_conhecidos
from app.core.auth import get_admin_user
from app.models.usuario import Usuario

logger = logging.getLogger(__name__)


def _erro_interno() -> HTTPException:
    """Chamar dentro do except: grava o erro completo no log e devolve só uma mensagem genérica.

    A mensagem da exceção pode trazer URL de banco, caminho de arquivo ou resposta de API externa.
    """
    logger.exception("Falha numa rota de sincronização")
    return HTTPException(status_code=500, detail="Falha interna na sincronização; detalhes no log do servidor")

# Parâmetro desconhecido dá 422: quem ainda manda data_inicio/data_fim nas rotas que viraram fila fica sabendo.
router = APIRouter(prefix="/sync", tags=["sync"], dependencies=[Depends(_so_parametros_conhecidos)])

# Período das rotas que passam pela fila: quantos dias para trás, a partir de hoje (o job limita ao início do mandato).
Dias = Query(None, ge=1, le=1500, description="Últimos N dias (padrão do job se vazio)")


async def _enfileirar(chave: str, dias: int | None = None) -> JSONResponse:
    """Passa a sincronização para a fila do painel (Celery, ou tarefa na própria API) e responde 202 na hora.

    Assim a requisição não fica aberta enquanto a coleta roda, e a execução aparece no painel de sincronização.
    """
    from app.services import sync_jobs

    try:
        r = await sync_jobs.disparar(chave, origem="manual", dias=dias)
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


@router.post("/votacoes", status_code=202)
async def sync_votacoes_now(dias: int | None = Dias, admin: Usuario = Depends(get_admin_user)):
    """Enfileira votações e presença da Câmara (job "camara"); antes rodava dentro da requisição."""
    return await _enfileirar("camara", dias)


@router.post("/orientacoes", status_code=202)
async def sync_orientacoes_now(dias: int | None = Dias, admin: Usuario = Depends(get_admin_user)):
    """Enfileira as orientações das bancadas nas votações da Câmara (job "orientacoes")."""
    return await _enfileirar("orientacoes", dias)


@router.post("/etica", status_code=202)
async def sync_etica_now(admin: Usuario = Depends(get_admin_user)):
    """Enfileira a busca de representações no Conselho de Ética da Câmara."""
    return await _enfileirar("etica")


@router.post("/presenca", status_code=202)
async def sync_presenca_now(dias: int | None = Dias, admin: Usuario = Depends(get_admin_user)):
    """Enfileira presença e votações da Câmara (job "camara": as duas saem da mesma leitura das sessões)."""
    return await _enfileirar("camara", dias)


@router.post("/gastos-senado")
async def sync_gastos_senado_now(
    ano: int | None = Query(None, ge=2008, description="Ano (padrão: ano atual; a CEAPS começa em 2008)"),
    admin: Usuario = Depends(get_admin_user),
):
    """Sync CEAPS expenses for senators from bulk CSV files."""
    from app.workers.sync_gastos_senado import _sync_gastos_senado
    # Sem ano, a função receberia None e consultaria a URL .../despesas_ceaps/None
    if ano is None:
        ano = date.today().year
    elif ano > date.today().year:
        raise HTTPException(status_code=422, detail="Ano no futuro")
    try:
        count = await _sync_gastos_senado(ano=ano)
        return {"message": f"Gastos Senado sincronizados: {count} novos registros"}
    except Exception as e:
        raise _erro_interno() from e


@router.post("/votacoes-senado", status_code=202)
async def sync_votacoes_senado_now(dias: int | None = Dias, admin: Usuario = Depends(get_admin_user)):
    """Enfileira votações e presença do Senado (job "senado")."""
    return await _enfileirar("senado", dias)


@router.post("/presenca-senado", status_code=202)
async def sync_presenca_senado_now(dias: int | None = Dias, admin: Usuario = Depends(get_admin_user)):
    """Enfileira presença e votações do Senado (job "senado")."""
    return await _enfileirar("senado", dias)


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
    from app.services.sync_jobs import _worker_celery_disponivel
    from app.workers.celery_app import celery_app
    # Sem worker (produção, ADR 014), a tarefa ficaria parada na fila sem ninguém saber
    if celery_app is None or not await asyncio.to_thread(_worker_celery_disponivel):
        raise HTTPException(
            status_code=503,
            detail=f"Sem worker para a importação. Rode no servidor: python -m app.workers.sync_eleitos_tse {ano}",
        )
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
