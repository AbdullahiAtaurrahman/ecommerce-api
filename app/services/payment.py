import uuid
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import Payment
from app.repositories.payment import PaymentRepository
from app.repositories.order import OrderRepository
from app.gateways.paystack import PaystackGateway, PaystackError


class PaymentService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = PaymentRepository(session)
        self.order_repository = OrderRepository(session)
        self.gateway = PaystackGateway()

    async def initiate_payment(self, order_id: int, user_id: int, user_email: str):
        try:
            order = await self.order_repository.get_by_id(order_id)

            if order is None:
                raise ValueError("Order not found")

            if order.user_id != user_id:
                raise ValueError("You cannot pay for another user's order")

            existing_payment = await self.repository.get_by_order_id(order_id)

            if existing_payment:
                raise ValueError("Payment already exists for this order")

            if order.status != "pending":
                raise ValueError("Only pending orders can be paid for")

            amount_in_kobo = int(order.total_amount * Decimal("100"))

            reference = str(uuid.uuid4())

            gateway_result = await self.gateway.initialize_transaction(
                email=user_email, amount=amount_in_kobo, reference=reference
            )

            payment = Payment(
                order_id=order.id,
                amount=order.total_amount,
                payment_method="paystack",
                status="pending",
                transaction_reference=gateway_result["reference"],
            )

            await self.repository.create(payment)
            await self.session.commit()

            return {
                "payment": await self.repository.get_by_id(payment.id),
                "authorization_url": gateway_result["authorization_url"],
                "access_code": gateway_result["access_code"],
            }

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
