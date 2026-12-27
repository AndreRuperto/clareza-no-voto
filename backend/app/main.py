import asyncio
from contextlib import asynccontextmanager
from datetime import UTC

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.data_quality import public_router
from app.api.routes.data_quality import router as data_quality_router
from app.api.routes.feed import router as feed_router
from app.api.routes.politicos import router as politicos_router
from app.api.routes.rankings import router as rankings_router
from app.api.routes.sincronizacao import router as sincronizacao_router
from app.api.routes.sync import router as sync_router
from app.core.config import settings
from app.core.database import get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.validar_segredo()
    # Agendador da rotina diária dentro da própria API: não depende de GitHub Actions nem de worker
    tarefa = None
    if settings.SYNC_AGENDADOR:
        from app.services.sync_jobs import agendador
        tarefa = asyncio.create_task(agendador())
    yield
    if tarefa:
        tarefa.cancel()


app = FastAPI(
    title="Clareza no Voto API",
    description="API para transparencia politica brasileira",
    version="0.1.0",
    lifespan=lifespan,
)

_origins = {o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()}
_origins.add("https://clareza-no-voto.up.railway.app")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(politicos_router)
app.include_router(rankings_router)
app.include_router(feed_router)
app.include_router(admin_router)
app.include_router(data_quality_router)
app.include_router(public_router)
app.include_router(sync_router)
app.include_router(sincronizacao_router)


@app.middleware("http")
async def registrar_sincronizacao_manual(request, call_next):
    """Registra execuções de /sync sem registrar tentativas sem permissão."""
    if request.method != "POST" or not request.url.path.startswith("/sync/"):
        return await call_next(request)
    import logging
    from datetime import datetime

    from app.services.sync_audit import registrar_execucao

    inicio = datetime.now(UTC)
    response = await call_next(request)
    # 202: a rota enfileirou no painel, que já registra a execução; 409: já havia uma rodando.
    # Sem rota casada (404), método errado (405) ou parâmetro inválido (422) não houve execução, e o pedido
    # pode ser anônimo: gravar daria a qualquer um um jeito de encher a tabela com o source que quisesse.
    if "endpoint" in request.scope and response.status_code not in (202, 401, 403, 404, 405, 409, 422):
        try:
            await registrar_execucao(
                source=request.url.path.removeprefix("/sync/"),
                origin="manual",
                status="sucesso" if response.status_code < 400 else "erro",
                started_at=inicio,
                error_message=f"HTTP {response.status_code}" if response.status_code >= 400 else None,
            )
        except Exception:
            logging.getLogger(__name__).exception("Falha ao registrar execução manual")
    return response


@app.get("/health")
async def health_check():
    """Liveness: o processo responde. Não toca no banco, para o deploy não reiniciar a API por causa dele."""
    return {"status": "healthy"}


@app.get("/robots.txt", include_in_schema=False)
async def robots_txt():
    """Só o meta-webindexer fica de fora (ADR 010). O Googlebot precisa da API para montar as páginas do site."""
    from fastapi.responses import PlainTextResponse

    return PlainTextResponse("User-agent: meta-webindexer\nDisallow: /\n\nUser-agent: *\nAllow: /\n")


@app.get("/ready")
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """Readiness: confere o banco com SELECT 1 e prazo curto; 503 se ele não responder."""
    import asyncio
    import logging

    from fastapi.responses import JSONResponse
    from sqlalchemy import text

    try:
        await asyncio.wait_for(db.execute(text("SELECT 1")), timeout=2)
    except Exception:  # noqa: BLE001 — banco fora do ar, prazo estourado, credencial errada
        logging.getLogger(__name__).exception("Readiness: banco indisponível")
        return JSONResponse(status_code=503, content={"status": "indisponivel", "banco": "erro"})
    return {"status": "pronto", "banco": "ok"}


