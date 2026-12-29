from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.product import ProductRepository
from app.repositories.category import CategoryRepository
from app.repositories.review import ReviewRepository
from app.models.product import Product
from app.schemas.product import ProductUpdate, ProductCreate


class ProductService:
    def __init__(self, session: AsyncSession):
        self.repository = ProductRepository(session)
        self.category_repository = CategoryRepository(session)
        self.review_repository = ReviewRepository(session)

    async def create_product(
        self,
        product_data: ProductCreate,
        user_id: int,
    ):
        if product_data.category_id is not None:
            category = await self.category_repository.get_by_id(
                product_data.category_id
            )

            if category is None:
                raise ValueError("Category does not exist")

        product = Product(
            name=product_data.name,
            description=product_data.description,
            price=product_data.price,
            stock_quantity=product_data.stock_quantity,
            category_id=product_data.category_id,
            created_by=user_id,
        )

        return await self.repository.create(product)

    async def attach_rating_stats(self, products):
        product_ids = [product.id for product in products]

        rating_stats = await self.review_repository.get_rating_stats_for_products(
            product_ids
        )

        for product in products:
            stats = rating_stats.get(
                product.id,
                {
                    "average_rating": 0.0,
                    "total_reviews": 0,
                    "rating_distribution": {
                        "1": 0,
                        "2": 0,
                        "3": 0,
                        "4": 0,
                        "5": 0,
                    },
                },
            )

            product.average_rating = stats["average_rating"]
            product.total_reviews = stats["total_reviews"]
            product.rating_distribution = stats["rating_distribution"]

        return products

    async def get_products(
        self,
        skip: int = 0,
        limit: int = 20,
        category_id: int | None = None,
        search: str | None = None,
        sort_by: str = "id",
        order: str = "desc",
        active_only: bool = True,
    ):
        products = await self.repository.get_all(
            skip=skip,
            limit=limit,
            category_id=category_id,
            search=search,
            sort_by=sort_by,
            order=order,
            active_only=active_only,
        )

        return await self.attach_rating_stats(products)

    async def get_product_by_id(self, product_id: int):
        product = await self.repository.get_by_id(product_id)

        if product is None:
            return None

        products = await self.attach_rating_stats([product])

        return products[0]

    async def update_product(
        self,
        product_id: int,
        product_data: ProductUpdate,
    ):
        product = await self.repository.get_by_id(product_id)

        if product is None:
            return None

        update_data = product_data.model_dump(exclude_unset=True)

        if "category_id" in update_data:
            category_id = update_data["category_id"]

            if category_id is not None:
                category = await self.category_repository.get_by_id(category_id)

            if category is None:
                raise ValueError("Category does not exist")

        for field, value in update_data.items():
            setattr(product, field, value)

        return await self.repository.update(product)

    async def delete_product(self, product_id: int):
        product = await self.repository.get_by_id(product_id)

        if product is None:
            return False

        await self.repository.delete(product)
        return True
