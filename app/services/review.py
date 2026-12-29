from sqlalchemy.ext.asyncio import AsyncSession

from app.models.review import Review

from app.repositories.review import ReviewRepository
from app.repositories.product import ProductRepository
from app.repositories.order import OrderRepository


class ReviewService:
    def __init__(self, session: AsyncSession):
        self.repository = ReviewRepository(session)
        self.product_repository = ProductRepository(session)
        self.order_repository = OrderRepository(session)

    async def create_review(
        self, user_id: int, product_id: int, rating: int, comment: str | None = None
    ):

        product = await self.product_repository.get_by_id(product_id)

        if not product or not product.is_active:
            raise ValueError("Product not found")

        existing_review = await self.repository.get_by_user_and_product(
            user_id, product_id
        )

        has_purchased = await self.order_repository.has_purchased_product(
            user_id=user_id, product_id=product_id
        )

        if not has_purchased:
            raise ValueError("You must purchase this product before reviewing it")

        if existing_review:
            raise ValueError("You have already reviewed this product")

        review = Review(
            user_id=user_id, product_id=product_id, rating=rating, comment=comment
        )

        return await self.repository.create(review)

    async def get_product_reviews(
        self, product_id: int, skip: int = 0, limit: int = 20
    ):
        product = await self.product_repository.get_by_id(product_id)

        if not product or not product.is_active:
            raise ValueError("Product not found")

        return await self.repository.get_by_product(product_id, skip=skip, limit=limit)

    async def update_review(
        self,
        review_id: int,
        user_id: int,
        rating: int | None = None,
        comment: str | None = None,
    ):
        review = await self.repository.get_by_id(review_id)

        if not review:
            return None

        if review.user_id != user_id:
            raise PermissionError("You cannot update another user's review")

        if rating is not None:
            review.rating = rating

        if comment is not None:
            review.comment = comment

        return await self.repository.update(review)

    async def delete_review(self, review_id: int, user_id: int):
        review = await self.repository.get_by_id(review_id)

        if not review:
            return False

        if review.user_id != user_id:
            raise PermissionError("You cannot delete another user's review")

        await self.repository.delete(review)

        return True

    async def get_product_rating_stats(self, product_id: int):
        product = await self.product_repository.get_by_id(product_id)

        if not product or not product.is_active:
            raise ValueError("Product not found")

        return await self.repository.get_product_rating_stats(product_id)
