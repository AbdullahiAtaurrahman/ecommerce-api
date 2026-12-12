from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate
from app.core.security import hash_password


class UserService:

    def __init__(self, session: AsyncSession):
        self.repository = UserRepository(session)

    async def register_user(self, user_data: UserCreate):

        existing_email = await self.repository.get_by_email(user_data.email)

        if existing_email:
            raise ValueError("Email is already registered")

        existing_username = await self.repository.get_by_username(user_data.username)

        if existing_username:
            raise ValueError("Username is already taken")

        hashed_password = hash_password(user_data.password)

        new_user = User(
            username=user_data.username,
            email=user_data.email,
            hashed_password=hashed_password,
        )

        return await self.repository.create(user_data)

    async def get_by_email(self, email: str):
        return await self.repository.get_by_email(email)

    async def get_by_username(self, username: str):
        return await self.repository.get_by_username(username)

    async def get_by_email(self, id: id):
        return await self.repository.get_by_id(id)
