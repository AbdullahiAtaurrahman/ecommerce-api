from sqlalchemy.ext.asyncio import AsyncSession

from app.models.category import Category
from app.repositories.category import CategoryRepository
from app.schemas.category import CategoryCreate, CategoryUpdate


class CategoryService:
    def __init__(self, session: AsyncSession):
        self.repository = CategoryRepository(session)

    async def create_category(self, category_data: CategoryCreate):
        existing_category = await self.repository.get_by_name(category_data.name)

        if existing_category:
            raise ValueError("Category name already exists")

        category = Category(
            name=category_data.name,
            description=category_data.description,
        )

        return await self.repository.create(category)

    async def get_categories(self):
        return await self.repository.get_all()

    async def get_category_by_id(self, category_id: int):
        return await self.repository.get_by_id(category_id)

    async def update_category(
        self,
        category_id: int,
        category_data: CategoryUpdate,
    ):
        category = await self.repository.get_by_id(category_id)

        if category is None:
            return None

        update_data = category_data.model_dump(exclude_unset=True)

        if "name" in update_data:
            existing_category = await self.repository.get_by_name(update_data["name"])

            if existing_category and existing_category.id != category_id:
                raise ValueError("Category name already exists")

        for field, value in update_data.items():
            setattr(category, field, value)

        return await self.repository.update(category)

    async def delete_category(self, category_id: int):
        category = await self.repository.get_by_id(category_id)

        if category is None:
            return False

        if await self.repository.has_products(category_id):
            raise ValueError("Cannot delete a category that contains products")
        await self.repository.delete(category)
        return True
