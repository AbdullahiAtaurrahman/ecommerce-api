from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cart import Cart, CartItem


class CartRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_user_id(self, user_id: int):
        result = await self.session.execute(
            select(Cart)
            .options(selectinload(Cart.items).selectinload(CartItem.product))
            .where(Cart.user_id == user_id)
        )

        return result.scalar_one_or_none()

    async def create(self, cart: Cart):
        self.session.add(cart)
        await self.session.commit()
        await self.session.refresh(cart)

        return cart

    async def update(self, cart: Cart):
        await self.session.commit()
        await self.session.refresh(cart)

        return cart

    async def delete(self, cart: Cart):
        await self.session.delete(cart)
        await self.session.commit()

    async def get_item(
        self,
        cart_id: int,
        product_id: int,
    ):
        result = await self.session.execute(
            select(CartItem).where(
                CartItem.cart_id == cart_id,
                CartItem.product_id == product_id,
            )
        )

        return result.scalar_one_or_none()

    async def add_item(self, item: CartItem):
        self.session.add(item)
        await self.session.commit()
        await self.session.refresh(item)

        return item

    async def delete_item(self, item: CartItem):
        await self.session.delete(item)
        await self.session.commit()
