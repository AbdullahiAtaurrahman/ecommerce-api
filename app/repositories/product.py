from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product


class ProductRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, product: Product):
        self.session.add(product)

        await self.session.commit()
        await self.session.refresh(product)

        return product

    async def get_by_id(self, product_id: int):
        result = await self.session.execute(
            select(Product).where(Product.id == product_id)
        )

        return result.scalar_one_or_none()

    async def get_by_id_for_update(self, product_id: int):
        result = await self.session.execute(
            select(Product).where(Product.id == product_id).with_for_update()
        )

        return result.scalar_one_or_none()

    async def get_all(
        self,
        skip: int = 0,
        limit: int = 20,
        category_id: int | None = None,
        search: str | None = None,
        sort_by: str = "id",
        order: str = "desc",
        active_only: bool = True,
    ):
        query = select(Product)
        if active_only:
            query = query.where(Product.is_active == True)

        if category_id is not None:
            query = query.where(Product.category_id == category_id)

        if search:
            query = query.where(Product.name.ilike(f"%{search}%"))

        if sort_by == "price":
            sort_column = Product.price
        else:
            sort_column = Product.id

        if order == "asc":
            query = query.order_by(sort_column.asc())
        else:
            query = query.order_by(sort_column.desc())

        query = query.offset(skip).limit(limit)

        result = await self.session.execute(query)

        return result.scalars().all()

    async def update(self, product: Product):
        await self.session.commit()
        await self.session.refresh(product)
        return product

    async def delete(self, product: Product):
        await self.session.delete(product)
        await self.session.commit()
