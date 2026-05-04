from fastapi import APIRouter, HTTPException, status

from src.api.dependencies.deps import AuthServiceDep, UserRepoDep
from src.core.exceptions import ConflictError, CredentialsError, NotFoundError
from src.schemas.schemas import RefreshRequest, TokenPair, UserLogin, UserRegister, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, auth_service: AuthServiceDep) -> UserResponse:
    """Create a new user account."""
    try:
        user = await auth_service.register(payload)
    except ConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenPair)
async def login(payload: UserLogin, auth_service: AuthServiceDep) -> TokenPair:
    """Authenticate and receive JWT access + refresh tokens."""
    try:
        return await auth_service.login(payload)
    except CredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/refresh", response_model=TokenPair)
async def refresh(payload: RefreshRequest, auth_service: AuthServiceDep) -> TokenPair:
    """Exchange a valid refresh token for a new token pair."""
    try:
        return await auth_service.refresh(payload.refresh_token)
    except (CredentialsError, NotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
