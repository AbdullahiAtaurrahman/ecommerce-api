from sqlalchemy import select

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.review import Review


class ReviewRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, review: Review):

        self.session.add(review)
        await self.session.commit()
        await self.session.refresh(review)

        return review

    async def get_by_id(self, review_id: int):
        result = await self.session.execute(
            select(Review).where(Review.id == review_id)
        )
        return result.scalar_one_or_none()

    async def get_by_user_and_product(self, user_id: int, product_id: int):
        result = await self.session.execute(
            select(Review).where(
                Review.user_id == user_id,
                Review.product_id == product_id,
            )
        )

        return result.scalar_one_or_none()

    async def get_by_product(self, product_id: int):
        result = await self.session.execute(
            select(Review)
            .where(Review.product_id == product_id)
            .order_by(Review.created_at.desc())
        )

        return result.scalars().all()

    async def update(self, review: Review):
        await self.session.commit()
        await self.session.refresh(review)

        return review

    async def delete(self, review: Review):
        await self.session.delete(review)
        await self.session.commit()
