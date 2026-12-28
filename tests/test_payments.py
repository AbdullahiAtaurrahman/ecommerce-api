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


async def test_customer_can_initiate_payment(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    print("ORDER STATUS:", order["status"])
    print("PAYMENT RESPONSE:", response.json())

    assert response.status_code == 201
    assert response.json()["order_id"] == order["id"]
    assert response.json()["status"] == "pending"
    assert response.json()["payment_method"] == "card"


async def test_payment_amount_matches_order_amount(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "bank_transfer",
        },
        headers=customer["headers"],
    )

    assert response.status_code == 201
    assert response.json()["amount"] == "200.00"


async def test_customer_can_view_own_payment(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["id"]

    response = await client.get(
        f"/api/v1/payments/{payment_id}",
        headers=customer["headers"],
    )

    assert response.status_code == 200
    assert response.json()["id"] == payment_id


async def test_customer_cannot_pay_for_another_users_order(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    second_user_response = await client.post(
        "/api/v1/users/register",
        json={
            "username": "paymentcustomer",
            "email": "paymentcustomer@example.com",
            "password": "password123",
        },
    )

    assert second_user_response.status_code == 201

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
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=second_user_headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "You cannot pay for another user's order"


async def test_customer_cannot_initiate_duplicate_payment(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    payment_data = {
        "order_id": order["id"],
        "payment_method": "card",
    }

    first_response = await client.post(
        "/api/v1/payments/",
        json=payment_data,
        headers=customer["headers"],
    )

    second_response = await client.post(
        "/api/v1/payments/",
        json=payment_data,
        headers=customer["headers"],
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "Payment already exists for this order"


async def test_admin_can_confirm_successful_payment(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/confirm?successful=true",
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "successful"


async def test_admin_can_confirm_failed_payment(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/confirm?successful=false",
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "failed"


async def test_customer_cannot_confirm_payment(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["id"]

    second_user_response = await client.post(
        "/api/v1/users/register",
        json={
            "username": "anothercustomer",
            "email": "anothercustomer@example.com",
            "password": "password123",
        },
    )

    login_response = await client.post(
        "/api/v1/users/login",
        json={
            "email": "anothercustomer@example.com",
            "password": "password123",
        },
    )

    second_user_headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    response = await client.post(
        f"/api/v1/payments/{payment_id}/confirm?successful=true",
        headers=second_user_headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


async def test_admin_cannot_confirm_payment_twice(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["id"]

    first_response = await client.post(
        f"/api/v1/payments/{payment_id}/confirm?successful=true",
        headers=admin["headers"],
    )

    second_response = await client.post(
        f"/api/v1/payments/{payment_id}/confirm?successful=false",
        headers=admin["headers"],
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 400
    assert second_response.json()["detail"] == "Payment has already been processed"


async def test_unauthenticated_user_cannot_confirm_payment(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/confirm?successful=true"
    )

    assert response.status_code == 401


async def test_successful_payment_moves_order_to_processing(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/confirm?successful=true",
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "successful"

    order_response = await client.get(
        f"/api/v1/orders/{order['id']}",
        headers=customer["headers"],
    )

    assert order_response.status_code == 200
    assert order_response.json()["status"] == "processing"


async def test_failed_payment_keeps_order_pending(client, customer, admin):
    order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["id"]

    response = await client.post(
        f"/api/v1/payments/{payment_id}/confirm?successful=false",
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "failed"

    order_response = await client.get(
        f"/api/v1/orders/{order['id']}",
        headers=customer["headers"],
    )

    assert order_response.status_code == 200
    assert order_response.json()["status"] == "pending"


async def test_successful_payment_does_not_change_other_orders(client, customer, admin):
    first_order = await create_test_order(client, customer, admin)

    payment_response = await client.post(
        "/api/v1/payments/",
        json={
            "order_id": first_order["id"],
            "payment_method": "card",
        },
        headers=customer["headers"],
    )

    payment_id = payment_response.json()["id"]

    second_order = await create_test_order(client, customer, admin)

    response = await client.post(
        f"/api/v1/payments/{payment_id}/confirm?successful=true",
        headers=admin["headers"],
    )

    assert response.status_code == 200

    second_order_response = await client.get(
        f"/api/v1/orders/{second_order['id']}",
        headers=customer["headers"],
    )

    assert second_order_response.status_code == 200
    assert second_order_response.json()["status"] == "pending"
