from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.schemas.inventory import StockUpdate, StockResponse
from app.services.inventory import InventoryService
from app.api.dependencies import get_current_admin

router = APIRouter()


def get_inventory_service(
    session: AsyncSession = Depends(get_db),
):
    return InventoryService(session)


@router.post(
    "/{product_id}/increase",
    response_model=StockResponse,
)
async def increase_stock(
    product_id: int,
    stock_data: StockUpdate,
    service: InventoryService = Depends(get_inventory_service),
    current_user: User = Depends(get_current_admin),
):
    result = await service.increase_stock(
        product_id,
        stock_data.quantity,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found",
        )

    return result


@router.post(
    "/{product_id}/decrease",
    response_model=StockResponse,
)
async def decrease_stock(
    product_id: int,
    stock_data: StockUpdate,
    service: InventoryService = Depends(get_inventory_service),
    current_user: User = Depends(get_current_admin),
):
    try:
        result = await service.decrease_stock(
            product_id,
            stock_data.quantity,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found",
        )

    return result
