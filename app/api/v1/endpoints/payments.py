from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.dependencies import get_current_user, get_current_admin
from app.models.user import User
from app.schemas.payment import (
    PaymentCreate,
    PaymentResponse,
    PaymentInitializationResponse,
    PaymentVerificationResponse,
)
from app.services.payment import PaymentService
from app.gateways.paystack import PaystackError

router = APIRouter()


@router.post(
    "/initialize",
    response_model=PaymentInitializationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def initiate_payment(
    payment_data: PaymentCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = PaymentService(session)

    try:
        return await service.initiate_payment(
            order_id=payment_data.order_id,
            user_id=current_user.id,
            user_email=current_user.email,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except PaystackError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Payment provider is temporarily unavailable",
        ) from error


@router.post("/{payment_id}/verify", response_model=PaymentVerificationResponse)
async def verify_payment(
    payment_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = PaymentService(session)

    try:
        return await service.verify_payment(
            payment_id=payment_id,
            user_id=current_user.id,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except PaystackError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to verify payment with Paystack",
        ) from error


@router.get(
    "/{payment_id}",
    response_model=PaymentResponse,
)
async def get_payment(
    payment_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = PaymentService(session)

    payment = await service.get_payment(
        payment_id=payment_id,
        user_id=current_user.id,
    )

    if payment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )

    return payment


@router.get(
    "/",
    response_model=list[PaymentResponse],
)
async def get_all_payments(
    session: AsyncSession = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    service = PaymentService(session)
    return await service.get_all_payments()
