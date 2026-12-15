from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.models.product import Product


class CategoryRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, category: Category):
        self.session.add(category)
        await self.session.commit()
        await self.session.refresh(category)
        return category

    async def has_products(self, category_id: int) -> bool:
        result = await self.session.execute(
            select(Product.id).where(Product.category_id == category_id).limit(1)
        )

        return result.scalar_one_or_none() is not None

    async def get_by_id(self, category_id: int):
        result = await self.session.execute(
            select(Category).where(Category.id == category_id)
        )
        return result.scalar_one_or_none()

    async def get_by_name(self, name: str):
        result = await self.session.execute(
            select(Category).where(Category.name == name)
        )
        return result.scalar_one_or_none()

    async def get_all(self):
        result = await self.session.execute(
            select(Category).order_by(Category.id.desc())
        )
        return result.scalars().all()

    async def update(self, category: Category):
        await self.session.commit()
        await self.session.refresh(category)
        return category

    async def delete(self, category: Category):
        await self.session.delete(category)
        await self.session.commit()
