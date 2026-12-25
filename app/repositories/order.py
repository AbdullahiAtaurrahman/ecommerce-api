from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.order import Order


class OrderRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, order: Order):
        self.session.add(order)
        await self.session.flush()
        return order

    async def get_by_id(self, order_id: int):
        result = await self.session.execute(
            select(Order).options(selectinload(Order.items)).where(Order.id == order_id)
        )

        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: int):
        result = await self.session.execute(
            select(Order)
            .options(selectinload(Order.items))
            .where(Order.id == user_id)
            .order_by(Order.created_at.desc())
        )

        return result.scalars().all()

    async def get_all(self):
        result = await self.session.execute(
            select(Order)
            .options(selectinload(Order.items))
            .order_by(Order.created_at.desc())
        )
        return result.scalars().all()

    async def update(self, order: Order):
        await self.session.flush()
        return order
