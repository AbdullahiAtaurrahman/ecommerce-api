from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from typing import Literal

from app.database import get_db
from app.models.user import User
from app.services.product import ProductService
from app.schemas.product import ProductCreate, ProductResponse, ProductUpdate

from app.api.dependencies import get_current_user, get_current_admin

router = APIRouter()


def get_product_service(session: AsyncSession = Depends(get_db)):
    return ProductService(session)


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    product_data: ProductCreate,
    service: ProductService = Depends(get_product_service),
    current_user: User = Depends(get_current_user),
):
    try:
        return await service.create_product(
            product_data,
            current_user.id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )


@router.get(
    "",
    response_model=list[ProductResponse],
)
async def get_products(
    skip: int = 0,
    limit: int = 20,
    category_id: int | None = None,
    search: str | None = None,
    sort_by: Literal["id", "price"] = "id",
    order: Literal["asc", "desc"] = "desc",
    service: ProductService = Depends(get_product_service),
):
    return await service.get_products(
        skip=skip,
        limit=limit,
        category_id=category_id,
        search=search,
        sort_by=sort_by,
        order=order,
        active_only=True,
    )


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
)
async def get_product(
    product_id: int,
    service: ProductService = Depends(get_product_service),
):
    product = await service.get_product_by_id(product_id)

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found",
        )

    return product


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
)
async def update_product(
    product_id: int,
    product_data: ProductUpdate,
    service: ProductService = Depends(get_product_service),
    current_user: User = Depends(get_current_admin),
):
    try:
        product = await service.update_product(
            product_id,
            product_data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found",
        )

    return product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_product(
    product_id: int,
    service: ProductService = Depends(get_product_service),
    current_user: User = Depends(get_current_admin),
):
    deleted = await service.delete_product(product_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with ID {product_id} not found",
        )
