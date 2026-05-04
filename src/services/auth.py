"""Auth service sits between the route layer and the repository/security layers."""

import jwt

from src.core.exceptions import CredentialsError
from src.core.security import (
    TOKEN_TYPE_ACCESS,
    TOKEN_TYPE_REFRESH,
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
)
from src.models.models import User
from src.repository.user import UserRepository
from src.schemas.schemas import TokenPair, UserLogin, UserRegister


class AuthService:
    def __init__(self, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    async def register(self, payload: UserRegister) -> User:
        return await self._user_repo.create(payload)

    async def login(self, payload: UserLogin) -> TokenPair:
        user = await self._user_repo.get_by_email(payload.email, raise_if_missing=False)
        if user is None or not verify_password(payload.password, user.hashed_password):
            raise CredentialsError("Invalid email or password.")
        return TokenPair(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
        )

    async def refresh(self, refresh_token: str) -> TokenPair:
        try:
            claims = decode_token(refresh_token)
        except jwt.PyJWTError as exc:
            raise CredentialsError("Invalid or expired refresh token.") from exc

        if claims.get("type") != TOKEN_TYPE_REFRESH:
            raise CredentialsError("Token is not a refresh token.")

        user_id = int(claims["sub"])
        # Validate the user still exists
        await self._user_repo.get_by_id(user_id)

        return TokenPair(
            access_token=create_access_token(user_id),
            refresh_token=create_refresh_token(user_id),
        )

    async def get_current_user(self, token: str) -> User:
        try:
            claims = decode_token(token)
        except jwt.PyJWTError as exc:
            raise CredentialsError("Could not validate credentials.") from exc

        if claims.get("type") != TOKEN_TYPE_ACCESS:
            raise CredentialsError("Token is not an access token.")

        user_id = int(claims["sub"])
        return await self._user_repo.get_by_id(user_id)
