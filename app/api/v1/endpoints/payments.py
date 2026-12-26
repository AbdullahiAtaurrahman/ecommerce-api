from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.dependencies import get_current_user, get_current_admin
from app.models.user import User
from app.schemas.payment import (
    PaymentCreate,
    PaymentResponse,
    PaymentStatusUpdate,
)
from app.services.payment import PaymentService

router = APIRouter()


@router.post(
    "/",
    response_model=PaymentResponse,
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
            payment_method=payment_data.payment_method,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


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


@router.patch(
    "/{payment_id}/status",
    response_model=PaymentResponse,
)
async def update_payment_status(
    payment_id: int,
    payment_data: PaymentStatusUpdate,
    session: AsyncSession = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    service = PaymentService(session)

    payment = await service.update_payment_status(
        payment_id=payment_id,
        status=payment_data.status,
    )

    if payment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment not found",
        )

    return payment


@router.post(
    "/{payment_id}/confirm",
    response_model=PaymentResponse,
)
async def confirm_payment(
    payment_id: int,
    successful: bool,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = PaymentService(session)

    try:
        payment = await service.confirm_payment(
            payment_id=payment_id,
            user_id=current_user.id,
            successful=successful,
        )

        if payment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment not found",
            )

        return payment

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )
