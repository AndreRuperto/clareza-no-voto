from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

from app.core.config import settings

# Celery uses asyncio.run for both task signals and task bodies. Connections
# cannot be reused across those event loops. Keep pooling for the HTTP service.
engine = create_async_engine(
    settings.DATABASE_URL, echo=False,
    **({"poolclass": NullPool} if settings.DATABASE_DISABLE_POOL else {}),
)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session() as session:
        yield session
