from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/clareza_no_voto"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    CAMARA_API_BASE_URL: str = "https://dadosabertos.camara.leg.br/api/v2"
    SENADO_API_BASE_URL: str = "https://legis.senado.leg.br/dadosabertos"

    class Config:
        env_file = ".env"


settings = Settings()
