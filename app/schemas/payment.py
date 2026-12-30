from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    order_id: int


class PaymentResponse(BaseModel):
    id: int
    order_id: int
    amount: Decimal
    payment_method: str
    status: str
    transaction_reference: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PaymentInitializationResponse(BaseModel):
    payment: PaymentResponse
    authorization_url: str
    access_code: str


class PaymentVerificationResponse(BaseModel):
    payment: PaymentResponse
    message: str
