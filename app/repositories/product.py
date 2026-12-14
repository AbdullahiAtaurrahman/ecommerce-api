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

    async def get_all(self, skip: int, limit: 20):
        result = await self.session.execute(
            select(Product).order_by(Product.id.desc()).offset(skip).limit(limit)
        )
        return result.scalars().all()

    async def update(self, product: Product):
        await self.session.commit()
        await self.session.refresh(product)
        return product

    async def delete(self, product: Product):
        await self.session.delete(product)
        await self.session.commit()
