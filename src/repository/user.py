from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ConflictError, NotFoundError
from src.core.security import hash_password
from src.models.models import User
from src.schemas.schemas import UserRegister


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, payload: UserRegister) -> User:
        if await self.get_by_email(payload.email, raise_if_missing=False):
            raise ConflictError(f"Email '{payload.email}' is already registered.")
        user = User(
            email=payload.email,
            display_name=payload.display_name,
            hashed_password=hash_password(payload.password),
        )
        self._session.add(user)
        await self._session.flush()
        await self._session.refresh(user)
        return user

    async def get_by_id(self, user_id: int) -> User:
        result = await self._session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            raise NotFoundError(f"User {user_id} not found.")
        return user

    async def get_by_email(self, email: str, *, raise_if_missing: bool = True) -> User | None:
        result = await self._session.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if user is None and raise_if_missing:
            raise NotFoundError(f"No user with email '{email}'.")
        return user
