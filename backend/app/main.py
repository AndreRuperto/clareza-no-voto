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

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.CORS_ORIGINS.split(",")],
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


@app.get("/debug/db")
async def debug_db():
    """Temporary debug endpoint - remove in production."""
    from app.core.database import async_session
    results = {}
    try:
        async with async_session() as session:
            result = await session.execute(__import__("sqlalchemy").text("SELECT 1"))
            result.scalar()
        results["db"] = "ok"
    except Exception as e:
        results["db"] = f"error: {e}"
    try:
        from app.core.auth import hash_password
        h = hash_password("test")
        results["bcrypt"] = "ok"
    except Exception as e:
        results["bcrypt"] = f"error: {e}"
    try:
        from app.schemas.auth import RegisterRequest
        r = RegisterRequest(email="a@b.com", senha="test", nome="test")
        results["schema"] = "ok"
    except Exception as e:
        results["schema"] = f"error: {e}"
    try:
        from app.core.database import async_session
        from app.core.auth import hash_password as hp2
        from app.models.usuario import Usuario
        from sqlalchemy import select
        async with async_session() as session:
            # Try a test insert + rollback
            u = Usuario(email="debug@test.com", senha_hash=hp2("x"), nome="debug")
            session.add(u)
            await session.flush()
            results["insert"] = f"ok, id={u.id}"
            await session.rollback()
    except Exception as e:
        results["insert"] = f"error: {e}"
    return results
