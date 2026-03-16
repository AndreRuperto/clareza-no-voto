from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.feed import router as feed_router
from app.api.routes.politicos import router as politicos_router
from app.api.routes.rankings import router as rankings_router
from app.api.routes.sync import router as sync_router
from app.core.config import settings

app = FastAPI(
    title="Clareza no Voto API",
    description="API para transparencia politica brasileira",
    version="0.1.0",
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
app.include_router(sync_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


