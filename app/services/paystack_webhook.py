from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.payment import PaymentRepository
from app.repositories.order import OrderRepository


class PaystackWebhookService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.payment_repository = PaymentRepository(session)
        self.order_repository = OrderRepository(session)

    async def process_successful_payment(self, data: dict):
        try:
            reference = data.get("reference")

            if not reference:
                raise ValueError("Transaction reference is missing")

            payment = await self.payment_repository.get_by_reference(
                reference, for_update=True
            )

            if payment is None:
                raise ValueError("Payment not found")

            # Ignore duplicate notifications.
            if payment.status == "successful":
                return payment

            if payment.status != "pending":
                raise ValueError("Payment is not pending")

            expected_amount = int(payment.amount * Decimal("100"))

            if data.get("amount") != expected_amount:
                raise ValueError("Payment amount mismatch")

            if data.get("currency") != "NGN":
                raise ValueError("Payment currency mismatch")

            order = await self.order_repository.get_by_id(payment.order_id)

            if order is None:
                raise ValueError("Order not found")

            payment.status = "successful"
            order.status = "processing"

            await self.session.commit()

            return payment

        except Exception:
            await self.session.rollback()
            raise
