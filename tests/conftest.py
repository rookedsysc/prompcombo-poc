import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.database.base import Base
from src.database.postgres import get_db_session
from src.main import create_app

TEST_DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/promcombo_test"


@pytest_asyncio.fixture(loop_scope="function")
async def db_session() -> AsyncSession:  # type: ignore[return]
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
        engine, expire_on_commit=False
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        yield session
        await session.rollback()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture(loop_scope="function")
async def async_client(db_session: AsyncSession) -> AsyncClient:  # type: ignore[return]
    app = create_app()

    async def override_get_db_session() -> AsyncSession:  # type: ignore[return]
        yield db_session

    app.dependency_overrides[get_db_session] = override_get_db_session

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
