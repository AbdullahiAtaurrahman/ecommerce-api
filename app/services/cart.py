from sqlalchemy.ext.asyncio import AsyncSession

from app.models.cart import Cart, CartItem
from app.repositories.cart import CartRepository
from app.repositories.product import ProductRepository


class CartService:
    def __init__(self, session: AsyncSession):
        self.repository = CartRepository(session)
        self.product_repository = ProductRepository(session)

    async def get_or_create_cart(self, user_id: int):
        cart = await self.repository.get_by_user_id(user_id)

        if cart is not None:
            return cart

        new_cart = Cart(user_id=user_id)
        await self.repository.create(new_cart)

        return await self.repository.get_by_user_id(user_id)

    async def add_item(
        self,
        user_id: int,
        product_id: int,
        quantity: int,
    ):
        product = await self.product_repository.get_by_id(product_id)

        if product is None or not product.is_active:
            raise ValueError("Product is unavailable")

        if product.stock_quantity < quantity:
            raise ValueError("Insufficient stock available")

        cart = await self.get_or_create_cart(user_id)

        existing_item = await self.repository.get_item(
            cart.id,
            product_id,
        )

        if existing_item:
            new_quantity = existing_item.quantity + quantity

            if new_quantity > product.stock_quantity:
                raise ValueError("Insufficient stock available")

            existing_item.quantity = new_quantity

            await self.repository.update(cart)

        else:
            item = CartItem(
                cart_id=cart.id,
                product_id=product_id,
                quantity=quantity,
            )

            cart.items.append(item)

            await self.repository.update(item)

        return await self.repository.get_by_user_id(user_id)

    async def update_item_quantity(
        self,
        user_id: int,
        product_id: int,
        quantity: int,
    ):
        cart = await self.repository.get_by_user_id(user_id)

        if cart is None:
            return None

        item = await self.repository.get_item(
            cart.id,
            product_id,
        )

        if item is None:
            return None

        product = await self.product_repository.get_by_id(product_id)

        if product is None or not product.is_active:
            raise ValueError("Product is unavailable")

        if quantity > product.stock_quantity:
            raise ValueError("Insufficient stock available")

        item.quantity = quantity

        await self.repository.update(cart)

        return await self.repository.get_by_user_id(user_id)

    async def remove_item(
        self,
        user_id: int,
        product_id: int,
    ):
        cart = await self.repository.get_by_user_id(user_id)

        if cart is None:
            return False

        item = await self.repository.get_item(
            cart.id,
            product_id,
        )

        if item is None:
            return False

        await self.repository.delete_item(item)

        return True
