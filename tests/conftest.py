import asyncio

import pytest
from fastapi.testclient import TestClient

from main import app
from app.database import Base, get_db
from app.core.test_database import test_engine, get_test_db

# Import models so SQLAlchemy registers their tables.
from app.models.user import User
from app.models.product import Product


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    async def create_tables():
        async with test_engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        await test_engine.dispose()

    async def drop_tables():
        async with test_engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)

        await test_engine.dispose()

    asyncio.run(create_tables())

    yield

    asyncio.run(drop_tables())


@pytest.fixture(autouse=True)
def override_database():
    app.dependency_overrides[get_db] = get_test_db

    yield

    app.dependency_overrides.clear()


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
