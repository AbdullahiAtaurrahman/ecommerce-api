from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.product import ProductRepository
from app.repositories.category import CategoryRepository
from app.models.product import Product
from app.schemas.product import ProductUpdate, ProductCreate


class ProductService:
    def __init__(self, session: AsyncSession):
        self.repository = ProductRepository(session)
        self.category_repository = CategoryRepository(session)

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
        return await self.repository.get_all(
            skip=skip,
            limit=limit,
            category_id=category_id,
            search=search,
            sort_by=sort_by,
            order=order,
            active_only=active_only,
        )

    async def get_product_by_id(self, product_id: int):
        return await self.repository.get_by_id(product_id)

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
