import pytest


@pytest.mark.asyncio
async def test_customer_can_view_cart(client, customer):
    response = await client.get(
        "/api/v1/cart",
        headers=customer["headers"],
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == customer["user"]["id"]
    assert response.json()["items"] == []


@pytest.mark.asyncio
async def test_unauthenticated_user_cannot_view_cart(client):
    response = await client.get("/api/v1/cart")

    assert response.status_code in (401, 403)


@pytest.mark.asyncio
async def test_customer_can_add_product_to_cart(
    client,
    customer,
    admin,
):
    product_response = await client.post(
        "/api/v1/products",
        headers=admin["headers"],
        json={
            "name": "Wireless Mouse",
            "description": "A wireless mouse",
            "price": "25.00",
            "stock_quantity": 10,
        },
    )

    product_id = product_response.json()["id"]

    response = await client.post(
        "/api/v1/cart/items",
        headers=customer["headers"],
        json={
            "product_id": product_id,
            "quantity": 2,
        },
    )

    assert response.status_code == 201
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["product_id"] == product_id
    assert response.json()["items"][0]["quantity"] == 2


@pytest.mark.asyncio
async def test_adding_same_product_increases_quantity(
    client,
    customer,
    admin,
):
    product_response = await client.post(
        "/api/v1/products",
        headers=admin["headers"],
        json={
            "name": "Keyboard",
            "price": "50.00",
            "stock_quantity": 10,
        },
    )

    product_id = product_response.json()["id"]

    for quantity in (2, 3):
        response = await client.post(
            "/api/v1/cart/items",
            headers=customer["headers"],
            json={
                "product_id": product_id,
                "quantity": quantity,
            },
        )

        assert response.status_code == 201

    items = response.json()["items"]

    assert len(items) == 1
    assert items[0]["quantity"] == 5


@pytest.mark.asyncio
async def test_customer_cannot_add_more_than_available_stock(
    client,
    customer,
    admin,
):
    product_response = await client.post(
        "/api/v1/products",
        headers=admin["headers"],
        json={
            "name": "Monitor",
            "price": "200.00",
            "stock_quantity": 5,
        },
    )

    product_id = product_response.json()["id"]

    response = await client.post(
        "/api/v1/cart/items",
        headers=customer["headers"],
        json={
            "product_id": product_id,
            "quantity": 10,
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Insufficient stock available"


@pytest.mark.asyncio
async def test_customer_can_update_cart_item_quantity(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        headers=admin["headers"],
        json={
            "name": "USB Cable",
            "price": "10.00",
            "stock_quantity": 20,
        },
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        headers=customer["headers"],
        json={"product_id": product_id, "quantity": 2},
    )

    response = await client.patch(
        f"/api/v1/cart/items/{product_id}",
        headers=customer["headers"],
        json={"quantity": 5},
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["quantity"] == 5


@pytest.mark.asyncio
async def test_customer_cannot_update_cart_beyond_stock(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        headers=admin["headers"],
        json={
            "name": "Laptop Stand",
            "price": "35.00",
            "stock_quantity": 5,
        },
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        headers=customer["headers"],
        json={"product_id": product_id, "quantity": 2},
    )

    response = await client.patch(
        f"/api/v1/cart/items/{product_id}",
        headers=customer["headers"],
        json={"quantity": 10},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Insufficient stock available"


@pytest.mark.asyncio
async def test_customer_can_remove_cart_item(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        headers=admin["headers"],
        json={
            "name": "Phone Case",
            "price": "15.00",
            "stock_quantity": 10,
        },
    )

    product_id = product_response.json()["id"]

    await client.post(
        "/api/v1/cart/items",
        headers=customer["headers"],
        json={"product_id": product_id, "quantity": 1},
    )

    response = await client.delete(
        f"/api/v1/cart/items/{product_id}",
        headers=customer["headers"],
    )

    assert response.status_code == 204

    cart_response = await client.get(
        "/api/v1/cart",
        headers=customer["headers"],
    )

    assert cart_response.json()["items"] == []


@pytest.mark.asyncio
async def test_customer_cannot_update_missing_cart_item(client, customer):
    response = await client.patch(
        "/api/v1/cart/items/999999",
        headers=customer["headers"],
        json={"quantity": 2},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_customer_cannot_remove_missing_cart_item(client, customer):
    response = await client.delete(
        "/api/v1/cart/items/999999",
        headers=customer["headers"],
    )

    assert response.status_code == 404


async def test_cart_item_subtotal(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Keyboard",
            "description": "Mechanical keyboard",
            "price": "10.00",
            "stock_quantity": 20,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    response = await client.post(
        "/api/v1/cart/items",
        json={
            "product_id": product_id,
            "quantity": 2,
        },
        headers=customer["headers"],
    )

    assert response.status_code == 201
    assert response.json()["items"][0]["subtotal"] == "20.00"


async def test_cart_total(client, customer, admin):
    products = [
        {"name": "Mouse", "price": "10.00", "stock_quantity": 20},
        {"name": "Monitor", "price": "15.00", "stock_quantity": 20},
    ]

    product_ids = []

    for product in products:
        response = await client.post(
            "/api/v1/products",
            json=product,
            headers=admin["headers"],
        )

        product_ids.append(response.json()["id"])

    quantities = [2, 3]

    for product_id, quantity in zip(product_ids, quantities):
        await client.post(
            "/api/v1/cart/items",
            json={
                "product_id": product_id,
                "quantity": quantity,
            },
            headers=customer["headers"],
        )

    response = await client.get(
        "/api/v1/cart",
        headers=customer["headers"],
    )

    assert response.status_code == 200
    assert response.json()["total"] == "65.00"
