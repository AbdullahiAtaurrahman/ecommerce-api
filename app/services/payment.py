import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment
from app.repositories.payment import PaymentRepository
from app.repositories.order import OrderRepository

from app.gateways.mock_payment import MockPaymentGateway


class PaymentService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = PaymentRepository(session)
        self.order_repository = OrderRepository(session)
        self.gateway = MockPaymentGateway()

    async def initiate_payment(
        self,
        order_id: int,
        user_id: int,
        payment_method: str,
        simulate_status: str = "successful",
    ):
        try:
            order = await self.order_repository.get_by_id(order_id)

            if order is None:
                raise ValueError("Order not found")

            if order.user_id != user_id:
                raise ValueError("You cannot pay for another user's order")

            if order.status != "pending":
                raise ValueError("Only pending orders can be paid for")

            existing_payment = await self.repository.get_by_order_id(order_id)

            if existing_payment:
                raise ValueError("Payment already exists for this order")

            gateway_result = await self.gateway.process_payment(
                amount=order.total_amount,
                payment_method=payment_method,
                simulate_status=simulate_status,
            )

            payment = Payment(
                order_id=order.id,
                amount=order.total_amount,
                payment_method=payment_method,
                status=gateway_result["status"],
                transaction_reference=gateway_result["transaction_reference"],
            )

            if gateway_result["status"] == "successful":
                order.status = "processing"

            await self.repository.create(payment)
            await self.session.commit()

            return await self.repository.get_by_id(payment.id)

        except Exception:
            await self.session.rollback()
            raise

    async def get_payment(self, payment_id: int, user_id: int):
        payment = await self.repository.get_by_id(payment_id)

        if payment is None:
            return None

        order = await self.order_repository.get_by_id(payment.order_id)

        if order is None or order.user_id != user_id:
            return None

        return payment

    async def get_all_payments(self):
        return await self.repository.get_all()

    async def update_payment_status(
        self,
        payment_id: int,
        status: str,
    ):
        payment = await self.repository.get_by_id(payment_id)

        if payment is None:
            return None

        payment.status = status

        await self.session.commit()

        return await self.repository.get_by_id(payment_id)

    async def confirm_payment(
        self,
        payment_id: int,
        successful: bool,
    ):
        try:
            payment = await self.repository.get_by_id(payment_id)

            if payment is None:
                return None

            if payment.status != "pending":
                raise ValueError("Payment has already been processed")
            order = await self.order_repository.get_by_id(payment.order_id)
            if order is None:
                raise ValueError("Order not found")
            if order.status != "pending":
                raise ValueError("Only pending orders can receive payment confirmation")

            payment.status = "successful" if successful else "failed"

            if successful:
                order.status = "processing"

            await self.session.commit()

            return await self.repository.get_by_id(payment_id)

        except Exception:
            await self.session.rollback()
            raise
