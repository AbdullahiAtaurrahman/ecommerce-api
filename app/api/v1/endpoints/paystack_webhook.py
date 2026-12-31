import json

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.webhook_security import verify_paystack_signature
from app.services.paystack_webhook import PaystackWebhookService

router = APIRouter()


@router.post("/paystack")
async def paystack_webhook(
    request: Request,
    x_paystack_signature: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
):
    payload = await request.body()

    if not x_paystack_signature:
        raise HTTPException(
            status_code=401,
            detail="Missing Paystack signature",
        )

    if not verify_paystack_signature(
        payload,
        x_paystack_signature,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid Paystack signature",
        )

    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload",
        )

    if event.get("event") != "charge.success":
        return {"message": "Event ignored"}

    data = event.get("data")

    if not isinstance(data, dict):
        raise HTTPException(
            status_code=400,
            detail="Invalid event data",
        )

    service = PaystackWebhookService(session)

    try:
        await service.process_successful_payment(data)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    return {"message": "Webhook processed successfully"}
