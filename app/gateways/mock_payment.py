import uuid
from decimal import Decimal


class MockPaymentGateway:
    async def process_payment(
        self,
        amount: Decimal,
        payment_method: str,
        simulate_status: str = "successful",
    ):
        allowed_statuses = {"successful", "failed", "cancelled"}

        if simulate_status not in allowed_statuses:
            raise ValueError("Invalid simulated payment status")

        return {
            "transaction_reference": str(uuid.uuid4()),
            "amount": amount,
            "payment_method": payment_method,
            "status": simulate_status,
            "message": f"Payment {simulate_status}",
        }
