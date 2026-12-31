from fastapi import FastAPI

from app.api.v1.endpoints import users
from app.api.v1.endpoints import products
from app.api.v1.endpoints import categories
from app.api.v1.endpoints import inventory
from app.api.v1.endpoints import cart
from app.api.v1.endpoints import orders
from app.api.v1.endpoints import payments
from app.api.v1.endpoints import reviews
from app.api.v1.endpoints import paystack_webhook

app = FastAPI(
    title="E-commerce API",
    description="A RESTful E-commerce API built with FastAPI and PostgreSQL",
    version="1.0.0",
)


# Register routers
app.include_router(
    users.router,
    prefix="/api/v1/users",
    tags=["Users"],
)

app.include_router(
    products.router,
    prefix="/api/v1/products",
    tags=["Products"],
)

app.include_router(
    categories.router,
    prefix="/api/v1/categories",
    tags=["Categories"],
)

app.include_router(
    inventory.router,
    prefix="/api/v1/inventory",
    tags=["Inventory"],
)

app.include_router(
    cart.router,
    prefix="/api/v1/cart",
    tags=["Shopping Cart"],
)

app.include_router(
    orders.router,
    prefix="/api/v1/orders",
    tags=["Orders"],
)

app.include_router(
    payments.router,
    prefix="/api/v1/payments",
    tags=["Payments"],
)

app.include_router(
    reviews.router,
    prefix="/api/v1/reviews",
    tags=["Reviews"],
)

app.include_router(
    paystack_webhook.router,
    prefix="/api/v1/webhooks",
    tags=["Webhooks"],
)


@app.get("/")
async def root():
    return {"message": "Welcome to the E-commerce API"}
