from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserLogin
from app.core.security import hash_password, verify_password
from app.core.token import create_access_token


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

        return await self.repository.create(new_user)

    async def login_user(self, login_data: UserLogin):

        user = await self.repository.get_by_email(login_data.email)

        if not user:
            raise ValueError("Invalid email or passowrd")

        password_is_valid = verify_password(login_data.password, user.hashed_password)

        if not password_is_valid:
            raise ValueError("Invalid email or passowrd")

        access_token = create_access_token(data={"sub": str(user.id)})

        return {"access_token": access_token, "token_type": "bearer"}
