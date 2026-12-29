async def test_root_endpoint(client):
    response = await client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to the E-commerce API"}


async def test_admin_can_create_product(client, admin):
    product_data = {
        "name": "Wireless Headphones",
        "description": "Bluetooth headphones with noise cancellation",
        "price": "45000.00",
        "stock_quantity": 25,
    }

    response = await client.post(
        "/api/v1/products",
        json=product_data,
        headers=admin["headers"],
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == product_data["name"]
    assert data["description"] == product_data["description"]
    assert data["price"] == "45000.00"
    assert data["stock_quantity"] == 25
    assert data["is_active"] is True
    assert data["created_by"] == admin["user"]["id"]


async def test_get_products(client, admin):
    product_data = {
        "name": "Gaming Mouse",
        "description": "Wireless gaming mouse",
        "price": "25000.00",
        "stock_quantity": 15,
    }

    create_response = await client.post(
        "/api/v1/products",
        json=product_data,
        headers=admin["headers"],
    )

    assert create_response.status_code == 201

    response = await client.get("/api/v1/products")

    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1

    assert any(product["name"] == "Gaming Mouse" for product in response.json())


async def test_get_product_by_id(client, admin):
    product_data = {
        "name": "Mechanical Keyboard",
        "description": "RGB mechanical keyboard",
        "price": "55000.00",
        "stock_quantity": 10,
    }

    create_response = await client.post(
        "/api/v1/products",
        json=product_data,
        headers=admin["headers"],
    )

    product_id = create_response.json()["id"]

    response = await client.get(f"/api/v1/products/{product_id}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == product_id
    assert data["name"] == "Mechanical Keyboard"
    assert data["price"] == "55000.00"


async def test_get_nonexistent_product(client):
    response = await client.get("/api/v1/products/999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Product with ID 999999 not found"


async def test_admin_can_update_product(client, admin):
    create_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Office Chair",
            "description": "Comfortable office chair",
            "price": "60000.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = create_response.json()["id"]

    update_response = await client.patch(
        f"/api/v1/products/{product_id}",
        json={
            "name": "Executive Office Chair",
            "price": "85000.00",
        },
        headers=admin["headers"],
    )

    assert update_response.status_code == 200

    data = update_response.json()

    assert data["name"] == "Executive Office Chair"
    assert data["price"] == "85000.00"
    assert data["stock_quantity"] == 10


async def test_customer_cannot_update_product(client, admin, customer):
    create_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Smart Watch",
            "price": "35000.00",
            "stock_quantity": 5,
        },
        headers=admin["headers"],
    )

    product_id = create_response.json()["id"]

    response = await client.patch(
        f"/api/v1/products/{product_id}",
        json={"price": "30000.00"},
        headers=customer["headers"],
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


async def test_admin_can_delete_product(client, admin):
    create_response = await client.post(
        "/api/v1/products",
        json={
            "name": "USB Keyboard",
            "price": "12000.00",
            "stock_quantity": 20,
        },
        headers=admin["headers"],
    )

    product_id = create_response.json()["id"]

    delete_response = await client.delete(
        f"/api/v1/products/{product_id}",
        headers=admin["headers"],
    )

    assert delete_response.status_code == 204

    get_response = await client.get(f"/api/v1/products/{product_id}")

    assert get_response.status_code == 404


async def test_customer_cannot_delete_product(client, admin, customer):
    create_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Bluetooth Speaker",
            "price": "28000.00",
            "stock_quantity": 8,
        },
        headers=admin["headers"],
    )

    product_id = create_response.json()["id"]

    response = await client.delete(
        f"/api/v1/products/{product_id}",
        headers=customer["headers"],
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Admin privileges required"


async def test_create_product_with_negative_price(client, admin):
    response = await client.post(
        "/api/v1/products",
        json={
            "name": "Invalid Product",
            "price": "-5000.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    assert response.status_code == 422


async def test_create_product_with_negative_stock(client, admin):
    response = await client.post(
        "/api/v1/products",
        json={
            "name": "Invalid Product",
            "price": "5000.00",
            "stock_quantity": -5,
        },
        headers=admin["headers"],
    )

    assert response.status_code == 422


async def test_create_product_without_name(client, admin):
    response = await client.post(
        "/api/v1/products",
        json={
            "price": "5000.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    assert response.status_code == 422


async def test_create_product_with_invalid_price(client, admin):
    response = await client.post(
        "/api/v1/products",
        json={
            "name": "Invalid Product",
            "price": "not-a-price",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    assert response.status_code == 422


async def test_unauthenticated_user_cannot_create_product(client):
    response = await client.post(
        "/api/v1/products",
        json={
            "name": "Unauthorized Product",
            "price": "5000.00",
            "stock_quantity": 10,
        },
    )

    assert response.status_code == 401


async def test_filter_products_by_category(client, admin):
    # Create first category
    electronics_response = await client.post(
        "/api/v1/categories",
        json={"name": "Electronics"},
        headers=admin["headers"],
    )

    electronics_id = electronics_response.json()["id"]

    # Create second category
    fashion_response = await client.post(
        "/api/v1/categories",
        json={"name": "Fashion"},
        headers=admin["headers"],
    )

    fashion_id = fashion_response.json()["id"]

    # Create an electronics product
    await client.post(
        "/api/v1/products",
        json={
            "name": "Laptop",
            "price": "500000.00",
            "stock_quantity": 5,
            "category_id": electronics_id,
        },
        headers=admin["headers"],
    )

    # Create a fashion product
    await client.post(
        "/api/v1/products",
        json={
            "name": "Sneakers",
            "price": "45000.00",
            "stock_quantity": 10,
            "category_id": fashion_id,
        },
        headers=admin["headers"],
    )

    # Retrieve only electronics products
    response = await client.get(f"/api/v1/products?category_id={electronics_id}")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Laptop"
    assert response.json()[0]["category_id"] == electronics_id


async def test_filter_products_by_nonexistent_category(client):
    response = await client.get("/api/v1/products?category_id=999999")

    assert response.status_code == 200
    assert response.json() == []


async def test_search_products_by_name(client, admin):
    products = [
        {
            "name": "Gaming Laptop",
            "price": "500000.00",
            "stock_quantity": 5,
        },
        {
            "name": "Office Chair",
            "price": "120000.00",
            "stock_quantity": 10,
        },
        {
            "name": "Laptop Bag",
            "price": "25000.00",
            "stock_quantity": 15,
        },
    ]

    for product in products:
        response = await client.post(
            "/api/v1/products",
            json=product,
            headers=admin["headers"],
        )
        assert response.status_code == 201

    response = await client.get("/api/v1/products?search=laptop")

    assert response.status_code == 200

    results = response.json()

    assert len(results) == 2
    assert all("laptop" in product["name"].lower() for product in results)


async def test_search_products_case_insensitive(client, admin):
    response = await client.post(
        "/api/v1/products",
        json={
            "name": "Gaming Laptop",
            "price": "500000.00",
            "stock_quantity": 5,
        },
        headers=admin["headers"],
    )

    assert response.status_code == 201

    response = await client.get("/api/v1/products?search=GAMING")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Gaming Laptop"


async def test_inactive_products_are_hidden_from_public_listing(
    client,
    admin,
):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Discontinued Product",
            "price": "1500.00",
            "stock_quantity": 5,
        },
        headers=admin["headers"],
    )

    assert product_response.status_code == 201

    product_id = product_response.json()["id"]

    update_response = await client.patch(
        f"/api/v1/products/{product_id}",
        json={"is_active": False},
        headers=admin["headers"],
    )

    assert update_response.status_code == 200

    response = await client.get("/api/v1/products")

    assert response.status_code == 200

    product_ids = [product["id"] for product in response.json()]

    assert product_id not in product_ids


async def test_active_products_appear_in_public_listing(
    client,
    admin,
):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Available Product",
            "price": "2500.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    assert product_response.status_code == 201

    product_id = product_response.json()["id"]

    response = await client.get("/api/v1/products")

    assert response.status_code == 200

    product_ids = [product["id"] for product in response.json()]

    assert product_id in product_ids


async def test_product_detail_includes_rating_stats(
    client,
    admin,
):
    response = await client.post(
        "/api/v1/products",
        json={
            "name": "Rating Test Product",
            "price": "150.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = response.json()["id"]

    response = await client.get(f"/api/v1/products/{product_id}")

    assert response.status_code == 200

    data = response.json()

    assert data["average_rating"] == 0.0
    assert data["total_reviews"] == 0
    assert data["rating_distribution"] == {
        "1": 0,
        "2": 0,
        "3": 0,
        "4": 0,
        "5": 0,
    }


async def test_product_listing_includes_rating_stats(
    client,
    admin,
):
    response = await client.post(
        "/api/v1/products",
        json={
            "name": "Listing Test Product",
            "price": "200.00",
            "stock_quantity": 5,
        },
        headers=admin["headers"],
    )

    product_id = response.json()["id"]

    response = await client.get("/api/v1/products")

    assert response.status_code == 200

    product = next(item for item in response.json() if item["id"] == product_id)

    assert product["average_rating"] == 0.0
    assert product["total_reviews"] == 0
    assert product["rating_distribution"] == {
        "1": 0,
        "2": 0,
        "3": 0,
        "4": 0,
        "5": 0,
    }
