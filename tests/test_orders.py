async def test_customer_can_checkout(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Laptop",
            "description": "Business laptop",
            "price": "1000.00",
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

    response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    assert response.status_code == 201
    assert response.json()["status"] == "pending"
    assert response.json()["total_amount"] == "2000.00"
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["product_name"] == "Laptop"
    assert response.json()["items"][0]["quantity"] == 2


async def test_checkout_reduces_product_stock(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Phone",
            "price": "500.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={
            "product_id": product_id,
            "quantity": 3,
        },
        headers=customer["headers"],
    )

    checkout_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    assert checkout_response.status_code == 201

    product_response = await client.get(
        f"/api/v1/products/{product_id}",
    )

    assert product_response.json()["stock_quantity"] == 7


async def test_checkout_clears_cart(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Headphones",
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
            "quantity": 1,
        },
        headers=customer["headers"],
    )

    checkout_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    assert checkout_response.status_code == 201

    cart_response = await client.get(
        "/api/v1/cart",
        headers=customer["headers"],
    )

    assert cart_response.status_code == 200
    assert cart_response.json()["items"] == []


async def test_checkout_empty_cart(client, customer):
    response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Shopping cart not found"


async def test_checkout_fails_when_stock_is_insufficient(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Keyboard",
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
            "quantity": 5,
        },
        headers=customer["headers"],
    )

    # Simulate stock decreasing after the product enters the cart.
    await client.post(
        f"/api/v1/inventory/{product_id}/decrease",
        json={"quantity": 8},
        headers=admin["headers"],
    )

    response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Insufficient stock for Keyboard"

    product_response = await client.get(
        f"/api/v1/products/{product_id}",
    )

    assert product_response.json()["stock_quantity"] == 2


async def test_unauthenticated_user_cannot_checkout(client):
    response = await client.post("/api/v1/orders/checkout")

    assert response.status_code == 401


async def test_customer_can_view_own_order_history(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Mouse",
            "price": "50.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 2},
        headers=customer["headers"],
    )

    await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    response = await client.get(
        "/api/v1/orders/my-orders",
        headers=customer["headers"],
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["total_amount"] == "100.00"


async def test_customer_can_view_own_order(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Monitor",
            "price": "200.00",
            "stock_quantity": 5,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 1},
        headers=customer["headers"],
    )

    checkout_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    order_id = checkout_response.json()["id"]

    response = await client.get(
        f"/api/v1/orders/{order_id}",
        headers=customer["headers"],
    )

    assert response.status_code == 200
    assert response.json()["id"] == order_id


async def test_customer_cannot_access_another_customers_order(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Headphones",
            "price": "75.00",
            "stock_quantity": 5,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 1},
        headers=customer["headers"],
    )

    checkout_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    order_id = checkout_response.json()["id"]

    second_user_response = await client.post(
        "/api/v1/users/register",
        json={
            "username": "anothercustomer",
            "email": "another@example.com",
            "password": "password123",
        },
    )

    assert second_user_response.status_code == 201

    login_response = await client.post(
        "/api/v1/users/login",
        json={
            "email": "another@example.com",
            "password": "password123",
        },
    )

    second_user_headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    response = await client.get(
        f"/api/v1/orders/{order_id}",
        headers=second_user_headers,
    )

    assert response.status_code == 404


async def test_admin_can_view_all_orders(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "USB Cable",
            "price": "15.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 1},
        headers=customer["headers"],
    )

    await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    response = await client.get(
        "/api/v1/orders/",
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


async def test_admin_can_update_order_status(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Laptop Stand",
            "price": "40.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 1},
        headers=customer["headers"],
    )

    checkout_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    order_id = checkout_response.json()["id"]

    response = await client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "processing"},
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["status"] == "processing"


async def test_customer_cannot_update_order_status(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Webcam",
            "price": "60.00",
            "stock_quantity": 5,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 1},
        headers=customer["headers"],
    )

    checkout_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    order_id = checkout_response.json()["id"]

    response = await client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "shipped"},
        headers=customer["headers"],
    )

    assert response.status_code == 403


async def test_admin_cannot_update_nonexistent_order(client, admin):
    response = await client.patch(
        "/api/v1/orders/999999/status",
        json={"status": "shipped"},
        headers=admin["headers"],
    )

    assert response.status_code == 404


async def test_invalid_order_status_is_rejected(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Microphone",
            "price": "90.00",
            "stock_quantity": 5,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 1},
        headers=customer["headers"],
    )

    checkout_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    order_id = checkout_response.json()["id"]

    response = await client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "invalid_status"},
        headers=admin["headers"],
    )

    assert response.status_code == 422


async def test_order_preserves_product_name_and_price_snapshot(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Mechanical Keyboard",
            "price": "150.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 2},
        headers=customer["headers"],
    )

    checkout_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    order_id = checkout_response.json()["id"]

    await client.patch(
        f"/api/v1/products/{product_id}",
        json={
            "name": "Updated Keyboard",
            "price": "200.00",
        },
        headers=admin["headers"],
    )

    order_response = await client.get(
        f"/api/v1/orders/{order_id}",
        headers=customer["headers"],
    )

    assert order_response.status_code == 200
    assert order_response.json()["items"][0]["product_name"] == "Mechanical Keyboard"
    assert order_response.json()["items"][0]["unit_price"] == "150.00"
    assert order_response.json()["total_amount"] == "300.00"


async def test_customer_cannot_list_all_orders(client, customer):
    response = await client.get(
        "/api/v1/orders/",
        headers=customer["headers"],
    )

    assert response.status_code == 403


async def test_customer_cannot_view_orders_without_authentication(client):
    response = await client.get("/api/v1/orders/my-orders")

    assert response.status_code == 401


async def test_checkout_creates_correct_order_items(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Gaming Mouse",
            "price": "80.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 3},
        headers=customer["headers"],
    )

    response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    assert response.status_code == 201
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["product_name"] == "Gaming Mouse"
    assert response.json()["items"][0]["quantity"] == 3
    assert response.json()["items"][0]["unit_price"] == "80.00"
    assert response.json()["items"][0]["subtotal"] == "240.00"


async def test_checkout_with_multiple_products(client, customer, admin):
    first_product = await client.post(
        "/api/v1/products",
        json={
            "name": "Keyboard",
            "price": "100.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    second_product = await client.post(
        "/api/v1/products",
        json={
            "name": "Mouse",
            "price": "50.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    await client.post(
        "/api/v1/cart/items",
        json={
            "product_id": first_product.json()["id"],
            "quantity": 2,
        },
        headers=customer["headers"],
    )

    await client.post(
        "/api/v1/cart/items",
        json={
            "product_id": second_product.json()["id"],
            "quantity": 3,
        },
        headers=customer["headers"],
    )

    response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    assert response.status_code == 201
    assert len(response.json()["items"]) == 2
    assert response.json()["total_amount"] == "350.00"


async def test_checkout_rejects_unavailable_product(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Wireless Speaker",
            "price": "120.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 1},
        headers=customer["headers"],
    )

    await client.patch(
        f"/api/v1/products/{product_id}",
        json={"is_active": False},
        headers=admin["headers"],
    )

    response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Product is unavailable"
