from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.order import Order, OrderItem
from app.models.cart import Cart, CartItem
from app.models.product import Product
from app.repositories.order import OrderRepository


class OrderService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = OrderRepository(session)

    async def checkout(self, user_id: int):
        try:
            cart_result = await self.session.execute(
                select(Cart).where(Cart.user_id == user_id).with_for_update()
            )
            cart = cart_result.scalar_one_or_none()

            if cart is None:
                raise ValueError("Shopping cart not found")

            cart_items_result = await self.session.execute(
                select(CartItem).where(CartItem.cart_id == cart.id).with_for_update()
            )

            cart_items = sorted(
                cart_items_result.scalars().all(),
                key=lambda item: item.product_id,
            )

            if not cart_items:
                raise ValueError("Shopping cart is empty")

            order = Order(
                user_id=user_id, status="pending", total_amount=Decimal("0.00")
            )

            total = Decimal("0.00")

            for cart_item in cart_items:
                product_result = await self.session.execute(
                    select(Product)
                    .where(Product.id == cart_item.product_id)
                    .with_for_update()
                )

                product = product_result.scalar_one_or_none()

                if product is None or not product.is_active:
                    raise ValueError("Product is unavailable")

                if product.stock_quantity < cart_item.quantity:
                    raise ValueError(f"Insufficient stock for {product.name}")

                subtotal = product.price * cart_item.quantity
                total += subtotal

                order_item = OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    unit_price=product.price,
                    quantity=cart_item.quantity,
                )

                order.items.append(order_item)

                product.stock_quantity -= cart_item.quantity

            order.total_amount = total

            await self.repository.create(order)

            await self.session.delete(cart)

            await self.session.commit()

            return await self.repository.get_by_id(order.id)

        except Exception:
            await self.session.rollback()
            raise

    async def get_my_orders(self, user_id: int):
        return await self.repository.get_by_user_id(user_id)

    async def get_order(self, order_id: int, user_id: int):
        order = await self.repository.get_by_id(order_id)

        if order is None or order.user_id != user_id:
            return None

        return order

    async def get_all_orders(self):
        return await self.repository.get_all()

    async def update_order_status(self, order_id: int, status: str):
        order = await self.repository.get_by_id(order_id)

        if order is None:
            return None

        order.status = status

        await self.session.commit()

        return await self.repository.get_by_id(order_id)
