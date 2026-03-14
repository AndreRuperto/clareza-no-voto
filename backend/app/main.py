from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes.auth import router as auth_router
from app.api.routes.politicos import router as politicos_router

app = FastAPI(
    title="Clareza no Voto API",
    description="API para transparencia politica brasileira",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(politicos_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
