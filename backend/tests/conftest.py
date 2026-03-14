import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
import app.models  # noqa: F401  — ensure all models are registered in metadata
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite://"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestAsyncSession = async_sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


async def override_get_db():
    async with TestAsyncSession() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
async def setup_database():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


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
