from sqlalchemy import select, func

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

    async def get_by_product(self, product_id: int, skip: int = 0, limit: int = 20):
        result = await self.session.execute(
            select(Review)
            .where(Review.product_id == product_id)
            .order_by(Review.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        return result.scalars().all()

    async def update(self, review: Review):
        await self.session.commit()
        await self.session.refresh(review)

        return review

    async def delete(self, review: Review):
        await self.session.delete(review)
        await self.session.commit()

    async def get_product_rating_stats(self, product_id: int):
        result = await self.session.execute(
            select(
                func.avg(Review.rating),
                func.count(Review.id),
            ).where(Review.product_id == product_id)
        )

        average_rating, total_reviews = result.one()

        distribution_result = await self.session.execute(
            select(
                Review.rating,
                func.count(Review.id),
            )
            .where(Review.product_id == product_id)
            .group_by(Review.rating)
        )

        rating_counts = dict(distribution_result.all())

        rating_distribution = {
            str(rating): rating_counts.get(rating, 0) for rating in range(1, 6)
        }

        return {
            "average_rating": (
                round(float(average_rating), 2) if average_rating is not None else 0.0
            ),
            "total_reviews": total_reviews,
            "rating_distribution": rating_distribution,
        }

    async def get_rating_stats_for_products(self, product_ids: list[int]):
        if not product_ids:
            return {}

        result = await self.session.execute(
            select(
                Review.product_id,
                func.avg(Review.rating),
                func.count(Review.id),
            )
            .where(Review.product_id.in_(product_ids))
            .group_by(Review.product_id)
        )

        rating_rows = result.all()

        distribution_result = await self.session.execute(
            select(
                Review.product_id,
                Review.rating,
                func.count(Review.id),
            )
            .where(Review.product_id.in_(product_ids))
            .group_by(Review.product_id, Review.rating)
        )

        distribution_rows = distribution_result.all()

        stats = {
            product_id: {
                "average_rating": round(float(average_rating), 2),
                "total_reviews": total_reviews,
                "rating_distribution": {
                    "1": 0,
                    "2": 0,
                    "3": 0,
                    "4": 0,
                    "5": 0,
                },
            }
            for product_id, average_rating, total_reviews in rating_rows
        }

        for product_id, rating, count in distribution_rows:
            stats[product_id]["rating_distribution"][str(rating)] = count

        return stats
