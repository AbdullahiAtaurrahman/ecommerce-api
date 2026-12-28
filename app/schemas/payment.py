from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    order_id: int
    payment_method: str = Field(
        min_length=2,
        max_length=50,
    )

    simulate_status: str = Field(
        default="successful", pattern="^(successful|failed|cancelled)"
    )


class PaymentResponse(BaseModel):
    id: int
    order_id: int
    amount: Decimal
    payment_method: str
    status: str
    transaction_reference: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaymentStatusUpdate(BaseModel):
    status: str = Field(pattern="^(successful|failed|refunded)$")
