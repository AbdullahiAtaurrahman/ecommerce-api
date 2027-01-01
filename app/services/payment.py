import uuid
from decimal import Decimal
from sqlalchemy import select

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

    async def verify_payment(self, payment_id: int, user_id: int):
        try:
            payment = payment = await self.session.scalar(
                select(Payment).where(Payment.id == payment_id).with_for_update()
            )
            if payment is None:
                raise ValueError("Payment not found")

            order = await self.order_repository.get_by_id(payment.order_id)

            if order is None or order.user_id != user_id:
                raise ValueError("Payment not found")

            if payment.status != "pending":
                raise ValueError("Only pending payments can be verified")

            result = await self.gateway.verify_transaction(
                payment.transaction_reference
            )

            if not isinstance(result, dict):
                raise ValueError("Invalid Paystack verification response")

            # Confirm the transaction reference
            if result.get("reference") != payment.transaction_reference:
                raise ValueError("Payment reference mismatch")

            # Confirm the transaction amount
            expected_amount = int(payment.amount * Decimal("100"))

            if result.get("amount") != expected_amount:
                raise ValueError("Payment amount mismatch")

            # Confirm the transaction currency
            if result.get("currency") != "NGN":
                raise ValueError("Payment currency mismatch")

            # Update records only after validating Paystack's response.
            if result.get("status") == "success":
                payment.status = "successful"
                order.status = "processing"
                message = "Payment verified successfully"

            elif result.get("status") == "failed":
                payment.status = "failed"
                message = "Payment was not successful"

            else:
                raise ValueError("Payment is not yet complete")

            await self.session.commit()

            return {
                "payment": payment,
                "message": message,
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
