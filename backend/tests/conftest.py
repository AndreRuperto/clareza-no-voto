import os

import pytest

from tests.ambiente import conferir

# Antes dos outros imports: com biblioteca errada, eles é que quebrariam, com um erro que não diz a causa
if problema := conferir():
    pytest.exit(problema, returncode=4)

from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.models  # noqa: F401  — ensure all models are registered in metadata
from app.core.database import Base, get_db
from app.main import app

# Padrão: SQLite em memória (rápido). O CI roda a suíte também num Postgres 16 de verdade,
# com TEST_DATABASE_URL=postgresql+asyncpg://..., para pegar o que o SQLite deixa passar.
TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL", "sqlite+aiosqlite://")
# Opcional: Redis só de teste para o limite de login (as chaves login:falhas:* são apagadas a cada teste)
TEST_REDIS_URL_LIMITE = os.getenv("TEST_REDIS_URL")

if TEST_DATABASE_URL.startswith("sqlite"):
    test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
else:
    from sqlalchemy.pool import NullPool

    # NullPool: cada teste tem o próprio event loop, e conexão do asyncpg não passa de um loop a outro
    test_engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
TestAsyncSession = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


async def override_get_db():
    async with TestAsyncSession() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
async def setup_database():
    from app.core.limite_login import limpar_tudo
    from app.services.indicadores_mandato_service import limpar_cache

    limpar_cache()  # os ids recomeçam a cada teste, então a chave do cache poderia repetir
    limpar_tudo()  # o limite de tentativas de login é global; cada teste começa do zero
    redis_teste = await _redis_do_limite()
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    if redis_teste is not None:
        await redis_teste.aclose()


async def _redis_do_limite():
    """Sem TEST_REDIS_URL, o limite de login fica só na memória (nada tenta conectar no Redis).

    Com TEST_REDIS_URL (o CI usa um Redis de serviço), os testes de login rodam no Redis de verdade.
    O cliente é criado a cada teste porque cada teste tem o próprio event loop.
    """
    from app.core import limite_login

    if not TEST_REDIS_URL_LIMITE:
        limite_login.usar_cliente(None)
        return None
    import redis.asyncio as redis_async

    cliente = redis_async.from_url(TEST_REDIS_URL_LIMITE)
    chaves = [k async for k in cliente.scan_iter(match="login:falhas:*")]
    chaves += [k async for k in cliente.scan_iter(match="cadastro:*")]
    if chaves:
        await cliente.delete(*chaves)
    limite_login.usar_cliente(cliente)
    return cliente


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# Aliases used by politicos tests
@pytest.fixture
async def async_client(client):
    return client


@pytest.fixture
async def db_session():
    async with TestAsyncSession() as session:
        yield session


# Factory fixtures
@pytest.fixture
def make_politico(db_session):
    async def _make(
        nome="Test Politico",
        cargo_atual="deputado",
        partido="PT",
        estado="SP",
        **kwargs,
    ):
        from app.models.politico import Politico

        p = Politico(
            nome=nome, cargo_atual=cargo_atual, partido=partido, estado=estado, **kwargs
        )
        db_session.add(p)
        await db_session.commit()
        await db_session.refresh(p)
        return p

    return _make


@pytest.fixture
def make_user(db_session):
    async def _make(
        email="user@test.com",
        nome="Test User",
        is_admin=False,
        **kwargs,
    ):
        from app.core.auth import hash_password
        from app.models.usuario import Usuario

        u = Usuario(
            email=email,
            senha_hash=hash_password("password123"),
            nome=nome,
            is_admin=is_admin,
            **kwargs,
        )
        db_session.add(u)
        await db_session.commit()
        await db_session.refresh(u)
        return u

    return _make


@pytest.fixture
def auth_token():
    def _make(user_id: int) -> dict:
        from app.core.auth import create_access_token

        token = create_access_token(user_id)
        return {"Authorization": f"Bearer {token}"}

    return _make
