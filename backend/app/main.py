import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.data_quality import router as data_quality_router, public_router
from app.api.routes.auth import router as auth_router
from app.api.routes.feed import router as feed_router
from app.api.routes.politicos import router as politicos_router
from app.api.routes.rankings import router as rankings_router
from app.api.routes.sincronizacao import router as sincronizacao_router
from app.api.routes.sync import router as sync_router
from app.core.config import settings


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
    from datetime import datetime, timezone
    from app.services.sync_audit import registrar_execucao
    import logging

    inicio = datetime.now(timezone.utc)
    response = await call_next(request)
    if response.status_code not in (401, 403):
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
    return {"status": "healthy"}


