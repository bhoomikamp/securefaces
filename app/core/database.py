import logging
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

logger = logging.getLogger(__name__)

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.APP_ENV == "development",
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    pass


async def init_db():
    """Create all tables on startup."""
    async with engine.begin() as conn:
        from app.models import user, detection  # noqa: F401 — ensures models are registered
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables initialized.")


async def close_db():
    await engine.dispose()
    logger.info("Database connection closed.")


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        yield session
