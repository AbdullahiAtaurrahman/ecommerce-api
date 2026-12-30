from uuid import uuid4


async def create_purchased_product(client, customer, admin):
    # Create product
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Review Product",
            "price": "100.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    assert product_response.status_code == 201

    product_id = product_response.json()["id"]

    # Add product to cart
    cart_response = await client.post(
        "/api/v1/cart/items",
        json={
            "product_id": product_id,
            "quantity": 1,
        },
        headers=customer["headers"],
    )

    assert cart_response.status_code == 201

    # Checkout
    order_response = await client.post(
        "/api/v1/orders/checkout",
        headers=customer["headers"],
    )

    assert order_response.status_code == 201

    order_id = order_response.json()["id"]

    # Change order status to processing
    status_response = await client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "processing"},
        headers=admin["headers"],
    )

    assert status_response.status_code == 200

    return product_id


async def create_second_customer(client):
    user_data = {
        "username": f"customer_{uuid4().hex[:8]}",
        "email": f"customer_{uuid4().hex[:8]}@example.com",
        "password": "password123",
    }

    await client.post(
        "/api/v1/users/register",
        json=user_data,
    )

    login_response = await client.post(
        "/api/v1/users/login",
        json={
            "email": user_data["email"],
            "password": user_data["password"],
        },
    )

    token = login_response.json()["access_token"]

    return {"headers": {"Authorization": f"Bearer {token}"}}


async def test_customer_can_review_purchased_product(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 5,
            "comment": "Excellent product!",
        },
        headers=customer["headers"],
    )

    assert response.status_code == 201
    assert response.json()["rating"] == 5
    assert response.json()["comment"] == "Excellent product!"


async def test_unauthenticated_customer_cannot_create_review(client):
    response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": 1,
            "rating": 5,
        },
    )

    assert response.status_code == 401


async def test_customer_cannot_review_unpurchased_product(client, customer, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Unpurchased Product",
            "price": "100.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 4,
        },
        headers=customer["headers"],
    )

    assert response.status_code == 403
    assert "purchase this product" in response.json()["detail"]


async def test_customer_cannot_review_inactive_product(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    await client.patch(
        f"/api/v1/products/{product_id}",
        json={"is_active": False},
        headers=admin["headers"],
    )

    response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 5,
        },
        headers=customer["headers"],
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"


async def test_customer_cannot_review_same_product_twice(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    payload = {
        "product_id": product_id,
        "rating": 5,
    }

    first_response = await client.post(
        "/api/v1/reviews/",
        json=payload,
        headers=customer["headers"],
    )

    second_response = await client.post(
        "/api/v1/reviews/",
        json=payload,
        headers=customer["headers"],
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409
    assert "already reviewed" in second_response.json()["detail"]


async def test_customer_can_retrieve_product_reviews(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 4,
            "comment": "Very good!",
        },
        headers=customer["headers"],
    )

    response = await client.get(f"/api/v1/reviews/product/{product_id}")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["rating"] == 4


async def test_customer_can_update_own_review(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    create_response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 3,
            "comment": "It is okay.",
        },
        headers=customer["headers"],
    )

    review_id = create_response.json()["id"]

    response = await client.patch(
        f"/api/v1/reviews/{review_id}",
        json={
            "rating": 5,
            "comment": "I love this product!",
        },
        headers=customer["headers"],
    )

    assert response.status_code == 200
    assert response.json()["rating"] == 5
    assert response.json()["comment"] == "I love this product!"


async def test_customer_cannot_update_another_customers_review(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    create_response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 4,
        },
        headers=customer["headers"],
    )

    review_id = create_response.json()["id"]

    second_customer = await create_second_customer(client)

    response = await client.patch(
        f"/api/v1/reviews/{review_id}",
        json={"rating": 1},
        headers=second_customer["headers"],
    )

    assert response.status_code == 403


async def test_customer_can_delete_own_review(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    create_response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 5,
        },
        headers=customer["headers"],
    )

    review_id = create_response.json()["id"]

    response = await client.delete(
        f"/api/v1/reviews/{review_id}",
        headers=customer["headers"],
    )

    assert response.status_code == 204


async def test_customer_cannot_delete_another_customers_review(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    create_response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 4,
        },
        headers=customer["headers"],
    )

    review_id = create_response.json()["id"]

    second_customer = await create_second_customer(client)

    response = await client.delete(
        f"/api/v1/reviews/{review_id}",
        headers=second_customer["headers"],
    )

    assert response.status_code == 403


async def test_customer_can_get_product_rating_stats(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    # Create a second customer and purchase the same product
    second_customer = await create_second_customer(client)

    cart_response = await client.post(
        "/api/v1/cart/items",
        json={"product_id": product_id, "quantity": 1},
        headers=second_customer["headers"],
    )

    assert cart_response.status_code == 201, cart_response.json()

    checkout_response = await client.post(
        "/api/v1/orders/checkout",
        headers=second_customer["headers"],
    )
    assert checkout_response.status_code == 201

    # Move the second customer's order to processing
    order_id = checkout_response.json()["id"]

    status_response = await client.patch(
        f"/api/v1/orders/{order_id}/status",
        json={"status": "processing"},
        headers=admin["headers"],
    )
    assert status_response.status_code == 200, status_response.json()

    # Create first review
    first_review = await client.post(
        "/api/v1/reviews/",
        json={"product_id": product_id, "rating": 5},
        headers=customer["headers"],
    )

    assert first_review.status_code == 201

    # Create second review
    second_review = await client.post(
        "/api/v1/reviews/",
        json={"product_id": product_id, "rating": 3},
        headers=second_customer["headers"],
    )

    # assert second_review.status_code == 201
    assert second_review.status_code == 201, second_review.json()
    response = await client.get(f"/api/v1/reviews/product/{product_id}/stats")

    assert response.status_code == 200

    data = response.json()

    assert data["average_rating"] == 4.0
    assert data["total_reviews"] == 2

    assert data["rating_distribution"] == {
        "1": 0,
        "2": 0,
        "3": 1,
        "4": 0,
        "5": 1,
    }


async def test_product_rating_stats_without_reviews(client, admin):
    product_response = await client.post(
        "/api/v1/products",
        json={
            "name": "Product Without Reviews",
            "price": "50.00",
            "stock_quantity": 10,
        },
        headers=admin["headers"],
    )

    product_id = product_response.json()["id"]

    response = await client.get(f"/api/v1/reviews/product/{product_id}/stats")

    assert response.status_code == 200
    assert response.json()["average_rating"] == 0.0
    assert response.json()["total_reviews"] == 0
    assert response.json()["rating_distribution"] == {
        "1": 0,
        "2": 0,
        "3": 0,
        "4": 0,
        "5": 0,
    }


async def test_product_rating_stats_for_nonexistent_product(client):
    response = await client.get("/api/v1/reviews/product/999999/stats")

    assert response.status_code == 404


async def test_product_rating_stats_for_inactive_product(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    await client.patch(
        f"/api/v1/products/{product_id}",
        json={"is_active": False},
        headers=admin["headers"],
    )

    response = await client.get(f"/api/v1/reviews/product/{product_id}/stats")

    assert response.status_code == 404


async def test_customer_can_clear_review_comment(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    create_response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 5,
            "comment": "Excellent product!",
        },
        headers=customer["headers"],
    )

    print(f"CREATE STATUS: {create_response.status_code}")
    print(f"CREATE BODY: {create_response.text}")

    assert create_response.status_code == 201

    review_id = create_response.json()["id"]

    response = await client.patch(
        f"/api/v1/reviews/{review_id}",
        json={"comment": None},
        headers=customer["headers"],
    )

    print("UPDATE STATUS:", response.status_code)
    print("UPDATE BODY:", response.text)

    assert response.status_code == 200
    assert response.json()["comment"] is None


async def test_update_rating_preserves_comment(client, customer, admin):
    product_id = await create_purchased_product(client, customer, admin)

    create_response = await client.post(
        "/api/v1/reviews/",
        json={
            "product_id": product_id,
            "rating": 3,
            "comment": "Good product",
        },
        headers=customer["headers"],
    )

    review_id = create_response.json()["id"]

    response = await client.patch(
        f"/api/v1/reviews/{review_id}",
        json={"rating": 5},
        headers=customer["headers"],
    )

    print("UPDATE STATUS:", create_response.status_code)
    print("UPDATE BODY:", create_response.text)

    assert response.status_code == 200
    assert response.json()["rating"] == 5
    assert response.json()["comment"] == "Good product"
