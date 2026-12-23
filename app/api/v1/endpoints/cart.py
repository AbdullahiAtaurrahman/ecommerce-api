from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.cart import (
    CartItemCreate,
    CartItemUpdate,
    CartResponse,
)
from app.services.cart import CartService
from app.api.dependencies import get_current_user

router = APIRouter()


def get_cart_service(
    session: AsyncSession = Depends(get_db),
):
    return CartService(session)


@router.get(
    "",
    response_model=CartResponse,
)
async def get_cart(
    service: CartService = Depends(get_cart_service),
    current_user: User = Depends(get_current_user),
):
    return await service.get_or_create_cart(current_user.id)


@router.post(
    "/items",
    response_model=CartResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_cart_item(
    item_data: CartItemCreate,
    service: CartService = Depends(get_cart_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return await service.add_item(
            user_id=current_user.id,
            product_id=item_data.product_id,
            quantity=item_data.quantity,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


@router.patch(
    "/items/{product_id}",
    response_model=CartResponse,
)
async def update_cart_item(
    product_id: int,
    item_data: CartItemUpdate,
    service: CartService = Depends(get_cart_service),
    current_user: User = Depends(get_current_user),
):
    try:
        cart = await service.update_item_quantity(
            user_id=current_user.id,
            product_id=product_id,
            quantity=item_data.quantity,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    if cart is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found",
        )

    return cart


@router.delete(
    "/items/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_cart_item(
    product_id: int,
    service: CartService = Depends(get_cart_service),
    current_user: User = Depends(get_current_user),
):
    deleted = await service.remove_item(
        user_id=current_user.id,
        product_id=product_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Cart item not found",
        )

    return None
