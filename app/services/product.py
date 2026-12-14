from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.product import ProductRepository
from app.models.product import Product


class ProductService:
    def __init__(self, session: AsyncSession):
        self.repository = ProductRepository(session)
