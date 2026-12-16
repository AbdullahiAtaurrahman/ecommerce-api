from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.product import ProductRepository


class InventoryService:
    def __init__(self, session: AsyncSession):
        self.repository = ProductRepository(session)

    async def increase_stock(
        self,
        product_id: int,
        quantity: int,
    ):
        product = await self.repository.get_by_id_for_update(product_id)

        if product is None:
            return None

        previous_stock = product.stock_quantity

        product.stock_quantity += quantity

        await self.repository.update(product)

        return {
            "product_id": product.id,
            "previous_stock": previous_stock,
            "quantity_changed": quantity,
            "current_stock": product.stock_quantity,
            "message": "Stock increased successfully",
        }

    async def decrease_stock(
        self,
        product_id: int,
        quantity: int,
    ):
        product = await self.repository.get_by_id_for_update(product_id)

        if product is None:
            return None

        if product.stock_quantity < quantity:
            raise ValueError("Insufficient stock available")

        previous_stock = product.stock_quantity

        product.stock_quantity -= quantity

        await self.repository.update(product)

        return {
            "product_id": product.id,
            "previous_stock": previous_stock,
            "quantity_changed": quantity,
            "current_stock": product.stock_quantity,
            "message": "Stock decreased successfully",
        }
