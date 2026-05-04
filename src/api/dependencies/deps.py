from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import CredentialsError, ForbiddenError, NotFoundError
from src.models.models import User
from src.repository.database import get_session
from src.repository.project_task import ProjectRepository, TaskRepository
from src.repository.user import UserRepository
from src.services.auth import AuthService

SessionDep = Annotated[AsyncSession, Depends(get_session)]
_bearer = HTTPBearer()


def get_user_repo(session: SessionDep) -> UserRepository:
    return UserRepository(session)


def get_auth_service(user_repo: Annotated[UserRepository, Depends(get_user_repo)]) -> AuthService:
    return AuthService(user_repo)


def get_project_repo(session: SessionDep) -> ProjectRepository:
    return ProjectRepository(session)


def get_task_repo(
    session: SessionDep,
    project_repo: Annotated[ProjectRepository, Depends(get_project_repo)],
) -> TaskRepository:
    return TaskRepository(session, project_repo)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(_bearer)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> User:
    try:
        return await auth_service.get_current_user(credentials.credentials)
    except (CredentialsError, NotFoundError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


# Typed aliases for cleaner route signatures
UserRepoDep = Annotated[UserRepository, Depends(get_user_repo)]
AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]
ProjectRepoDep = Annotated[ProjectRepository, Depends(get_project_repo)]
TaskRepoDep = Annotated[TaskRepository, Depends(get_task_repo)]
CurrentUserDep = Annotated[User, Depends(get_current_user)]
