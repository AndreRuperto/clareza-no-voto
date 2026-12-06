from pathlib import Path

import os

from pydantic import field_validator
from pydantic_settings import BaseSettings

# Look for .env in project root (one level above backend/)
_env_file = Path(__file__).resolve().parents[3] / ".env"


SECRET_KEY_DEV = "dev-secret-key-change-in-production"


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/clareza_no_voto"
    REDIS_URL: str = "redis://localhost:6379/0"
    DATABASE_DISABLE_POOL: bool = False
    # Liga o agendador da rotina diária de sincronização dentro da API
    SYNC_AGENDADOR: bool = True
    SECRET_KEY: str = SECRET_KEY_DEV
    # "dev" (padrão local e testes) ou "producao". No Railway vale "producao" sozinho
    # (o Railway define RAILWAY_ENVIRONMENT_NAME em todo serviço).
    AMBIENTE: str = "producao" if os.getenv("RAILWAY_ENVIRONMENT_NAME") else "dev"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CAMARA_API_BASE_URL: str = "https://dadosabertos.camara.leg.br/api/v2"
    SENADO_API_BASE_URL: str = "https://legis.senado.leg.br/dadosabertos"
    CORS_ORIGINS: str = "http://localhost:3000"
    YOUTUBE_API_KEY: str = ""
    TWITTER_BEARER_TOKEN: str = ""
    TSE_API_BASE_URL: str = "https://divulgacandcontas.tse.jus.br/divulga/rest/v1"
    TRANSFEREGOV_API_BASE_URL: str = "https://api.transferegov.gestao.gov.br"
    DATAJUD_API_KEY: str = ""

    @field_validator("DATABASE_URL")
    @classmethod
    def _usar_asyncpg(cls, v: str) -> str:
        """O Railway entrega postgres:// ou postgresql://; o app só tem o driver asyncpg."""
        for prefixo in ("postgres://", "postgresql://"):
            if v.startswith(prefixo):
                return "postgresql+asyncpg://" + v[len(prefixo):]
        return v

    def validar_segredo(self) -> None:
        """Fora de dev, a API não sobe com a chave padrão (qualquer um assinaria tokens).

        Chamado no início da API (app.main); o worker não assina tokens e não depende disso.
        """
        if self.AMBIENTE != "dev" and (
            self.SECRET_KEY == SECRET_KEY_DEV or len(self.SECRET_KEY) < 32
        ):
            raise RuntimeError(
                "SECRET_KEY precisa ser definida (32+ caracteres) quando AMBIENTE não é dev"
            )

    class Config:
        env_file = str(_env_file) if _env_file.exists() else ".env"
        extra = "ignore"


settings = Settings()
