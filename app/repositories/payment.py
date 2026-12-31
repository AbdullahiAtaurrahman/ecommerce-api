from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment


class PaymentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, payment: Payment):
        self.session.add(payment)
        await self.session.flush()
        return payment

    async def get_by_id(self, payment_id: int):
        result = await self.session.execute(
            select(Payment).where(Payment.id == payment_id)
        )
        return result.scalar_one_or_none()

    async def get_by_reference(self, reference: str):
        result = await self.session.execute(
            select(Payment).where(Payment.transaction_reference == reference)
        )

        return result.scalar_one_or_none()

    async def get_by_order_id(self, order_id: int):
        result = await self.session.execute(
            select(Payment).where(Payment.order_id == order_id)
        )
        return result.scalar_one_or_none()

    async def get_all(self):
        result = await self.session.execute(
            select(Payment).order_by(Payment.created_at.desc())
        )
        return result.scalars().all()

    async def update(self, payment: Payment):
        await self.session.flush()
        return payment
