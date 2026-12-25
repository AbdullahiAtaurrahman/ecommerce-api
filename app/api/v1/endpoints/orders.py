from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.dependencies import get_current_user, get_current_admin
from app.models.user import User
from app.schemas.order import OrderResponse, OrderStatusUpdate
from app.services.order import OrderService

router = APIRouter()


@router.post(
    "/checkout", response_model=OrderResponse, status_code=status.HTTP_202_CREATED
)
async def checkout(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
):
    service = OrderService(db)

    try:
        return await service.checkout(current_user.id)

    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/my-orders", response_model=list[OrderResponse])
async def get_my_orders(
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)
):
    service = OrderService(db)
    return await service.get_my_orders(current_user.id)


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = OrderService(db)

    order = await service.get_order(order_id, current_user.id)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found"
        )

    return order


@router.get("/", response_model=list[OrderResponse])
async def get_all_orders(
    db: AsyncSession = Depends(get_db), current_admin=Depends(get_current_admin)
):

    service = OrderService(db)

    return await service.get_all_orders()


@router.patch("/{order_id}/status", response_model=OrderResponse)
async def update_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    service = OrderService(db)

    order = await service.update_order_status(order_id, data.status)

    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Order not found"
        )

    return order
