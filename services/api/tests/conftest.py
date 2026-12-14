from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.db import Base, get_db
from app.core.storage import get_storage
from app.main import create_app
from app.seed import seed_prompts


class FakeStorageBackend:
    """In-memory presigner stub for deterministic API integration tests."""

    def generate_presigned_put(self, object_key: str, content_type: str) -> str:
        return f"https://minio.local/muryahausa-audio/{object_key}?put=1&ct={content_type}"

    def generate_presigned_get(self, object_key: str) -> str:
        return f"https://minio.local/muryahausa-audio/{object_key}?get=1"

    def check_health(self) -> bool:
        return True


@pytest.fixture()
async def db_session_factory(
    tmp_path: Path,
) -> AsyncGenerator[async_sessionmaker[AsyncSession], None]:
    db_file = tmp_path / "test_murya.sqlite3"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_file}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with factory() as session:
        await seed_prompts(session)

    try:
        yield factory
    finally:
        await engine.dispose()


@pytest.fixture()
async def client(
    db_session_factory: async_sessionmaker[AsyncSession],
) -> AsyncGenerator[AsyncClient, None]:
    app = create_app()
    fake_storage = FakeStorageBackend()

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        async with db_session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_storage] = lambda: fake_storage

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as async_client:
        yield async_client
