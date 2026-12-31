async def create_test_order(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Test Product",
            "price": "100.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={
            "product_id": product_id,
            "quantity": 2,
        },
        headers=customer["headers"],
    )

    order_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    return order_response.json()


async def test_customer_can_initiate_payment(client, customer, admin, mock_paystack):
    order = await create_test_order(client, customer, admin)

    response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    assert response.status_code == 201

    data = response.json()

    assert data["payment"]["order_id"] == order["id"]
    assert data["payment"]["status"] == "pending"
    assert data["payment"]["payment_method"] == "paystack"
    assert data["authorization_url"] == "https://checkout.paystack.com/test"
    assert data["access_code"] == "test_access_code"


async def test_payment_amount_matches_order_amount(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    assert response.status_code == 201
    assert response.json()["payment"]["amount"] == "200.00"
    assert mock_paystack["amount"] == 20000


async def test_customer_can_view_own_payment(client, customer, admin, mock_paystack):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    response = await client.get(
        f"/api/v1/payments/{payment_id}",
        headers=customer["headers"],
    )

    assert response.status_code == 200
    assert response.json()["id"] == payment_id


async def test_customer_cannot_pay_for_another_users_order(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    await client.post(
        "/api/v1/users/register",
        json={
            "username": "paymentcustomer",
            "email": "paymentcustomer@example.com",
            "password": "password123",
        },
    )

    login_response = await client.post(
        "/api/v1/users/login",
        json={
            "email": "paymentcustomer@example.com",
            "password": "password123",
        },
    )

    second_user_headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    response = await client.post(
        "/api/v1/payments/initialize",
        json={
            "order_id": order["id"],
        },
        headers=second_user_headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == ("You cannot pay for another user's order")


async def test_customer_cannot_initiate_duplicate_payment(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    payment_data = {"order_id": order["id"]}

    first_response = await client.post(
        "/api/v1/payments/initialize",
        json=payment_data,
        headers=customer["headers"],
    )

    second_response = await client.post(
        "/api/v1/payments/initialize",
        json=payment_data,
        headers=customer["headers"],
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 400

    assert second_response.json()["detail"] == ("Payment already exists for this order")


async def test_payment_initialization_keeps_payment_pending(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    assert response.status_code == 201
    assert response.json()["payment"]["status"] == "pending"


async def test_payment_initialization_keeps_order_pending(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    order_response = await client.get(
        f"/api/v1/orders/{order['id']}",
        headers=customer["headers"],
    )

    assert order_response.status_code == 200
    assert order_response.json()["status"] == "pending"


async def test_payment_reference_is_generated(client, customer, admin, mock_paystack):
    order = await create_test_order(client, customer, admin)

    response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    assert response.status_code == 201

    payment = response.json()["payment"]

    assert payment["transaction_reference"]
    assert payment["transaction_reference"] == mock_paystack["reference"]


async def test_paystack_receives_customer_email(client, customer, admin, mock_paystack):
    order = await create_test_order(client, customer, admin)

    response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    assert response.status_code == 201
    assert mock_paystack["email"] == customer["user"]["email"]


async def test_customer_cannot_view_another_users_payment(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    await client.post(
        "/api/v1/users/register",
        json={
            "username": "paymentcustomer",
            "email": "paymentcustomer@example.com",
            "password": "password123",
        },
    )

    login_response = await client.post(
        "/api/v1/users/login",
        json={
            "email": "paymentcustomer@example.com",
            "password": "password123",
        },
    )

    second_user_headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    response = await client.get(
        f"/api/v1/payments/{payment_id}",
        headers=second_user_headers,
    )

    assert response.status_code == 404


async def test_payment_initialization_does_not_change_other_orders(
    client, customer, admin, mock_paystack
):
    first_order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": first_order["id"]},
        headers=customer["headers"],
    )

    assert payment_response.status_code == 201

    second_order = await create_test_order(client, customer, admin)

    second_order_response = await client.get(
        f"/api/v1/orders/{second_order['id']}",
        headers=customer["headers"],
    )

    assert second_order_response.status_code == 200
    assert second_order_response.json()["status"] == "pending"


async def test_customer_can_verify_successful_payment(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=customer["headers"],
    )

    assert response.status_code == 200
    assert response.json()["payment"]["status"] == "successful"
    assert response.json()["message"] == "Payment verified successfully"

    order_response = await client.get(
        f"/api/v1/orders/{order['id']}",
        headers=customer["headers"],
    )

    assert order_response.json()["status"] == "processing"


async def test_failed_payment_keeps_order_pending(
    client, customer, admin, mock_paystack
):
    mock_paystack["verification_status"] = "failed"

    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=customer["headers"],
    )

    assert response.status_code == 200
    assert response.json()["payment"]["status"] == "failed"

    order_response = await client.get(
        f"/api/v1/orders/{order['id']}",
        headers=customer["headers"],
    )

    assert order_response.json()["status"] == "pending"


async def test_payment_verification_rejects_amount_mismatch(
    client, customer, admin, mock_paystack
):
    mock_paystack["verification_amount"] = 10000

    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=customer["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment amount mismatch"


async def test_payment_verification_rejects_currency_mismatch(
    client, customer, admin, mock_paystack
):
    mock_paystack["verification_currency"] = "USD"

    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=customer["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment currency mismatch"


async def test_customer_cannot_verify_another_users_payment(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    await client.post(
        "/api/v1/users/register",
        json={
            "username": "paymentcustomer",
            "email": "paymentcustomer@example.com",
            "password": "password123",
        },
    )

    login_response = await client.post(
        "/api/v1/users/login",
        json={
            "email": "paymentcustomer@example.com",
            "password": "password123",
        },
    )

    headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}

    response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment not found"


async def test_payment_verification_rejects_reference_mismatch(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    mock_paystack["verification_reference"] = "incorrect-reference"

    response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=customer["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment reference mismatch"


async def test_successful_payment_cannot_be_verified_twice(
    client, customer, admin, mock_paystack
):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    first_response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=customer["headers"],
    )

    assert first_response.status_code == 200
    assert first_response.json()["payment"]["status"] == "successful"

    second_response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=customer["headers"],
    )

    assert second_response.status_code == 400
    assert second_response.json()["detail"] == ("Only pending payments can be verified")


async def test_pending_paystack_transaction_remains_pending(
    client, customer, admin, mock_paystack
):
    mock_paystack["verification_status"] = "pending"

    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=customer["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment is not yet complete"


async def test_unknown_paystack_status_is_rejected(
    client, customer, admin, mock_paystack
):
    mock_paystack["verification_status"] = "processing"

    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/initialize",
        json={"order_id": order["id"]},
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["payment"]["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/verify",
        headers=customer["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Payment is not yet complete"
