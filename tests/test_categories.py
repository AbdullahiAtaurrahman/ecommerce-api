import pytest


@pytest.mark.asyncio
async def test_admin_can_create_category(client, admin):
    response = await client.post(
        "/api/v1/categories",
        json={
            "name": "Electronics",
            "description": "Electronic devices and accessories",
        },
        headers=admin["headers"],
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Electronics"


@pytest.mark.asyncio
async def test_customer_cannot_create_category(client, customer):
    response = await client.post(
        "/api/v1/categories",
        json={"name": "Electronics"},
        headers=customer["headers"],
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_unauthenticated_user_cannot_create_category(client):
    response = await client.post(
        "/api/v1/categories",
        json={"name": "Electronics"},
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_cannot_create_duplicate_category(client, admin):
    category_data = {"name": "Electronics"}

    first_response = await client.post(
        "/api/v1/categories",
        json=category_data,
        headers=admin["headers"],
    )

    second_response = await client.post(
        "/api/v1/categories",
        json=category_data,
        headers=admin["headers"],
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 400


@pytest.mark.asyncio
async def test_get_categories(client, admin):
    await client.post(
        "/api/v1/categories",
        json={"name": "Electronics"},
        headers=admin["headers"],
    )

    response = await client.get("/api/v1/categories")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Electronics"


@pytest.mark.asyncio
async def test_get_category_by_id(client, admin):
    create_response = await client.post(
        "/api/v1/categories",
        json={"name": "Electronics"},
        headers=admin["headers"],
    )

    category_id = create_response.json()["id"]

    response = await client.get(f"/api/v1/categories/{category_id}")

    assert response.status_code == 200
    assert response.json()["id"] == category_id


@pytest.mark.asyncio
async def test_get_nonexistent_category(client):
    response = await client.get("/api/v1/categories/999999")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_admin_can_update_category(client, admin):
    create_response = await client.post(
        "/api/v1/categories",
        json={"name": "Electronics"},
        headers=admin["headers"],
    )

    category_id = create_response.json()["id"]

    response = await client.patch(
        f"/api/v1/categories/{category_id}",
        json={"name": "Computers"},
        headers=admin["headers"],
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Computers"


@pytest.mark.asyncio
async def test_customer_cannot_update_category(client, admin, customer):
    create_response = await client.post(
        "/api/v1/categories",
        json={"name": "Electronics"},
        headers=admin["headers"],
    )

    category_id = create_response.json()["id"]

    response = await client.patch(
        f"/api/v1/categories/{category_id}",
        json={"name": "Computers"},
        headers=customer["headers"],
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_delete_empty_category(client, admin):
    create_response = await client.post(
        "/api/v1/categories",
        json={"name": "Electronics"},
        headers=admin["headers"],
    )

    category_id = create_response.json()["id"]

    response = await client.delete(
        f"/api/v1/categories/{category_id}",
        headers=admin["headers"],
    )

    assert response.status_code == 204


@pytest.mark.asyncio
async def test_cannot_delete_category_with_products(client, admin):
    category_response = await client.post(
        "/api/v1/categories",
        json={"name": "Electronics"},
        headers=admin["headers"],
    )

    category_id = category_response.json()["id"]

    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Wireless Headphones",
            "price": "15000.00",
            "stock_quantity": 10,
            "category_id": category_id,
        },
        headers=admin["headers"],
    )

    assert product_response.status_code == 201

    delete_response = await client.delete(
        f"/api/v1/categories/{category_id}",
        headers=admin["headers"],
    )

    assert delete_response.status_code == 400
    assert delete_response.json()["detail"] == (
        "Cannot delete a category that contains products"
    )


async def test_sort_products_by_price_ascending(client, admin):
    products = [
        {"name": "Expensive Item", "price": "900.00", "stock_quantity": 1},
        {"name": "Cheap Item", "price": "100.00", "stock_quantity": 1},
        {"name": "Medium Item", "price": "500.00", "stock_quantity": 1},
    ]

    for product in products:
        response = await client.post(
            "/api/v1/products",
            json=product,
            headers=admin["headers"],
        )
        assert response.status_code == 201

    response = await client.get("/api/v1/products?sort_by=price&order=asc")

    assert response.status_code == 200

    results = response.json()

    assert [product["name"] for product in results] == [
        "Cheap Item",
        "Medium Item",
        "Expensive Item",
    ]


async def test_sort_products_by_price_descending(client, admin):
    products = [
        {"name": "Cheap Item", "price": "100.00", "stock_quantity": 1},
        {"name": "Expensive Item", "price": "900.00", "stock_quantity": 1},
        {"name": "Medium Item", "price": "500.00", "stock_quantity": 1},
    ]

    for product in products:
        response = await client.post(
            "/api/v1/products",
            json=product,
            headers=admin["headers"],
        )
        assert response.status_code == 201

    response = await client.get("/api/v1/products?sort_by=price&order=desc")

    assert response.status_code == 200

    results = response.json()

    assert [product["name"] for product in results] == [
        "Expensive Item",
        "Medium Item",
        "Cheap Item",
    ]
