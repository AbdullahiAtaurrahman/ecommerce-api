import hashlib
import hmac
import json
import pytest

from app.core.config import settings
from test_payments import create_test_order


def create_paystack_signature(payload: bytes):
    return hmac.new(
        settings.PAYSTACK_SECRET_KEY.encode("utf-8"),
        payload,
        hashlib.sha512,
    ).hexdigest()


def test_successful_paystack_webhook(
    client,
    customer,
    mock_paystack,
):
    # Create an order first.
    order_response = client.post(
        "/api/v1/orders/",
        json={},
        headers=customer["headers"],
    )

    assert order_response.status_code == 201


@pytest.mark.asyncio
async def test_webhook_rejects_missing_signature(client):
    response = await client.post(
        "/api/v1/webhooks/paystack",
        json={"event": "charge.success", "data": {}},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Missing Paystack signature"


@pytest.mark.asyncio
async def test_webhook_rejects_invalid_signature(client):
    response = await client.post(
        "/api/v1/webhooks/paystack",
        content=json.dumps(
            {
                "event": "charge.success",
                "data": {},
            }
        ),
        headers={
            "x-paystack-signature": "invalid_signature",
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid Paystack signature"


@pytest.mark.asyncio
async def test_successful_paystack_webhook(
    client,
    customer,
    admin,
    mock_paystack,
):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    assert payment_response.status_code == 201

    payment = payment_response.json()["payment"]

    payload = json.dumps(
        {
            "event": "charge.success",
            "data": {
                "reference": payment["transaction_reference"],
                "amount": int(float(payment["amount"]) * 100),
                "currency": "NGN",
                "status": "success",
            },
        }
    ).encode("utf-8")

    signature = create_paystack_signature(payload)

    response = await client.post(
        "/api/v1/webhooks/paystack",
        content=payload,
        headers={
            "x-paystack-signature": signature,
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Webhook processed successfully"

    # Confirm payment was updated.
    payment_check = await client.get(
        f"/api/v1/payments/{payment['id']}",
        headers=customer["headers"],
    )

    assert payment_check.status_code == 200
    assert payment_check.json()["status"] == "successful"


@pytest.mark.asyncio
async def test_webhook_ignores_unrecognized_events(client):
    payload = json.dumps(
        {
            "event": "charge.failed",
            "data": {},
        }
    ).encode("utf-8")

    signature = create_paystack_signature(payload)

    response = await client.post(
        "/api/v1/webhooks/paystack",
        content=payload,
        headers={
            "x-paystack-signature": signature,
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Event ignored"


@pytest.mark.asyncio
async def test_duplicate_successful_webhook(
    client,
    customer,
    admin,
    mock_paystack,
):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment = payment_response.json()["payment"]

    payload = json.dumps(
        {
            "event": "charge.success",
            "data": {
                "reference": payment["transaction_reference"],
                "amount": int(float(payment["amount"]) * 100),
                "currency": "NGN",
                "status": "success",
            },
        }
    ).encode("utf-8")

    signature = create_paystack_signature(payload)

    headers = {
        "x-paystack-signature": signature,
        "Content-Type": "application/json",
    }

    first_response = await client.post(
        "/api/v1/webhooks/paystack",
        content=payload,
        headers=headers,
    )

    second_response = await client.post(
        "/api/v1/webhooks/paystack",
        content=payload,
        headers=headers,
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200


@pytest.mark.asyncio
async def test_webhook_rejects_incorrect_amount(
    client,
    customer,
    admin,
    mock_paystack,
):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment = payment_response.json()["payment"]

    payload = json.dumps(
        {
            "event": "charge.success",
            "data": {
                "reference": payment["transaction_reference"],
                "amount": 999999,
                "currency": "NGN",
                "status": "success",
            },
        }
    ).encode("utf-8")

    signature = create_paystack_signature(payload)

    response = await client.post(
        "/api/v1/webhooks/paystack",
        content=payload,
        headers={
            "x-paystack-signature": signature,
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment amount mismatch"


@pytest.mark.asyncio
async def test_webhook_rejects_incorrect_currency(
    client,
    customer,
    admin,
    mock_paystack,
):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment = payment_response.json()["payment"]

    payload = json.dumps(
        {
            "event": "charge.success",
            "data": {
                "reference": payment["transaction_reference"],
                "amount": int(float(payment["amount"]) * 100),
                "currency": "USD",
                "status": "success",
            },
        }
    ).encode("utf-8")

    signature = create_paystack_signature(payload)

    response = await client.post(
        "/api/v1/webhooks/paystack",
        content=payload,
        headers={
            "x-paystack-signature": signature,
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment currency mismatch"


@pytest.mark.asyncio
async def test_webhook_rejects_unknown_reference(client):
    payload = json.dumps(
        {
            "event": "charge.success",
            "data": {
                "reference": "unknown-transaction-reference",
                "amount": 20000,
                "currency": "NGN",
                "status": "success",
            },
        }
    ).encode("utf-8")

    signature = create_paystack_signature(payload)

    response = await client.post(
        "/api/v1/webhooks/paystack",
        content=payload,
        headers={
            "x-paystack-signature": signature,
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment not found"


@pytest.mark.asyncio
async def test_webhook_rejects_invalid_json(client):
    payload = b'{"event": "charge.success",'

    signature = create_paystack_signature(payload)

    response = await client.post(
        "/api/v1/webhooks/paystack",
        content=payload,
        headers={
            "x-paystack-signature": signature,
            "Content-Type": "application/json",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid JSON payload"
