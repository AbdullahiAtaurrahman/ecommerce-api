from fastapi import APIRouter, status, HTTPException, Depends, Response, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.api.dependencies import get_current_admin, get_current_user

from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewUpdate, ReviewResponse

from app.services.review import ReviewService

router = APIRouter()


@router.post("/", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    payload: ReviewCreate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ReviewService(session)

    try:
        return await service.create_review(
            user_id=current_user.id,
            product_id=payload.product_id,
            rating=payload.rating,
            comment=payload.comment,
        )
    except ValueError as exc:

        message = str(exc)

        if message == "Product not found":
            status_code = status.HTTP_404_NOT_FOUND
        elif message == "You must purchase this product before reviewing it":
            status_code = status.HTTP_403_FORBIDDEN
        elif message == "You have already reviewed this product":
            status_code = status.HTTP_409_CONFLICT
        else:
            status_code = status.HTTP_400_BAD_REQUEST

        raise HTTPException(
            status_code=status_code,
            detail=message,
        ) from exc


@router.get("/product/{product_id}")
async def get_product_reviews(
    product_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    session: AsyncSession = Depends(get_db),
):
    service = ReviewService(session)

    try:
        return await service.get_product_reviews(product_id, skip=skip, limit=limit)

    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))


@router.patch("/{review_id}")
async def update_review(
    review_id: int,
    payload: ReviewUpdate,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ReviewService(session)
    try:
        review = await service.update_review(
            review_id=review_id,
            user_id=current_user.id,
            rating=payload.rating,
            comment=payload.comment,
        )

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)
        ) from exc

    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found"
        )

    return review


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    review_id: int,
    session: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = ReviewService(session)

    try:
        deleted = await service.delete_review(
            review_id=review_id, user_id=current_user.id
        )

        return Response(status_code=status.HTTP_204_NO_CONTENT)

    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc))

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found"
        )


@router.get("/product/{product_id}/stats")
async def get_product_rating_stats(
    product_id: int,
    db: AsyncSession = Depends(get_db),
):
    service = ReviewService(db)

    try:
        return await service.get_product_rating_stats(product_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
