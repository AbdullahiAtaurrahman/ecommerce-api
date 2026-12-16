import asyncio


async def test_admin_can_increase_stock(client, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Inventory Product",
            "price": "2000.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    response = await client.post(
        f"/api/v1/inventory/{product_id}/increase",
        json={"quantity": 5},
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["previous_stock"] == 10
    assert response.json()["quantity_changed"] == 5
    assert response.json()["current_stock"] == 15


async def test_admin_can_decrease_stock(client, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Inventory Product",
            "price": "2000.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    response = await client.post(
        f"/api/v1/inventory/{product_id}/decrease",
        json={"quantity": 4},
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["previous_stock"] == 10
    assert response.json()["quantity_changed"] == 4
    assert response.json()["current_stock"] == 6


async def test_cannot_decrease_stock_below_zero(client, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Inventory Product",
            "price": "2000.00",
            "stock_quantity": 5,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    response = await client.post(
        f"/api/v1/inventory/{product_id}/decrease",
        json={"quantity": 10},
        headers=admin["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Insufficient stock available"


async def test_customer_cannot_increase_stock(client, admin, customer):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Inventory Product",
            "price": "2000.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    response = await client.post(
        f"/api/v1/inventory/{product_id}/increase",
        json={"quantity": 5},
        headers=customer["headers"],
    )

    assert response.status_code == 403


async def test_unauthenticated_user_cannot_increase_stock(
    client,
    admin,
):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Inventory Product",
            "price": "2000.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    response = await client.post(
        f"/api/v1/inventory/{product_id}/increase",
        json={"quantity": 5},
    )

    assert response.status_code == 401


async def test_increase_stock_for_nonexistent_product(client, admin):
    response = await client.post(
        "/api/v1/inventory/999999/increase",
        json={"quantity": 5},
        headers=admin["headers"],
    )

    assert response.status_code == 404


async def test_zero_stock_quantity_is_rejected(client, admin):
    response = await client.post(
        "/api/v1/inventory/1/increase",
        json={"quantity": 0},
        headers=admin["headers"],
    )

    assert response.status_code == 422


async def test_concurrent_stock_decreases_do_not_oversell(
    client,
    admin,
):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Limited Stock Product",
            "price": "5000.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    assert product_response.status_code == 201

    product_id = product_response.json()["id"]

    async def decrease_stock():
        return await client.post(
            f"/api/v1/inventory/{product_id}/decrease",
            json={"quantity": 7},
            headers=admin["headers"],
        )

    response_one, response_two = await asyncio.gather(
        decrease_stock(),
        decrease_stock(),
    )

    status_codes = [
        response_one.status_code,
        response_two.status_code,
    ]

    assert status_codes.count(200) == 1
    assert status_codes.count(400) == 1

    product = await client.get(f"/api/v1/products/{product_id}")

    assert product.status_code == 200
    assert product.json()["stock_quantity"] == 3
