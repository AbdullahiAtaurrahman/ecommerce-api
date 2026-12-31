import pytest
import pytest_asyncio

from app.gateways.paystack import PaystackGateway

from uuid import uuid4
from httpx import AsyncClient, ASGITransport

from main import app
from app.database import Base, get_db
from app.core.test_database import (
    test_engine,
    get_test_db,
    TestSessionLocal,
)
from app.api.dependencies import get_current_admin
from app.models.user import User
from app.models.product import Product


@pytest_asyncio.fixture(autouse=True)
async def setup_test_database():
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield

    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)

    await test_engine.dispose()


@pytest_asyncio.fixture
async def client(setup_test_database):
    app.dependency_overrides[get_db] = get_test_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def customer(client):
    user_data = {
        "username": f"customer_{uuid4().hex[:8]}",
        "email": f"customer_{uuid4().hex[:8]}@example.com",
        "password": "password123",
    }

    register_response = await client.post(
        "/api/v1/users/register",
        json=user_data,
    )

    assert register_response.status_code == 201

    login_response = await client.post(
        "/api/v1/users/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {
        "user": register_response.json(),
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


@pytest_asyncio.fixture
async def admin(client):
    user_data = {
        "username": f"admin_{uuid4().hex[:8]}",
        "email": f"admin_{uuid4().hex[:8]}@example.com",
        "password": "password123",
    }

    register_response = await client.post(
        "/api/v1/users/register",
        json=user_data,
    )

    assert register_response.status_code == 201

    user = register_response.json()

    # Promote the registered user to administrator.
    async with TestSessionLocal() as session:
        admin_user = await session.get(User, user["id"])

        admin_user.is_admin = True

        await session.commit()

    login_response = await client.post(
        "/api/v1/users/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {
        "user": user,
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


@pytest.fixture
def mock_paystack(monkeypatch):
    calls = {}

    async def mock_initialize_transaction(
        self,
        email,
        amount,
        reference,
        callback_url=None,
    ):
        calls["email"] = email
        calls["amount"] = amount
        calls["reference"] = reference

        return {
            "authorization_url": "https://checkout.paystack.com/test",
            "access_code": "test_access_code",
            "reference": reference,
        }

    async def mock_verify_transaction(self, reference):
        calls["verified_reference"] = reference

        return {
            "status": calls.get("verification_status", "success"),
            "reference": calls.get("verification_reference", reference),
            "amount": calls.get("verification_amount", 20000),
            "currency": calls.get("verification_currency", "NGN"),
        }

    monkeypatch.setattr(
        PaystackGateway,
        "initialize_transaction",
        mock_initialize_transaction,
    )

    monkeypatch.setattr(
        PaystackGateway,
        "verify_transaction",
        mock_verify_transaction,
    )

    return calls
