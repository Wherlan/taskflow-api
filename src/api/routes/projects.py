from fastapi import APIRouter, HTTPException, status

from src.api.dependencies.deps import CurrentUserDep, ProjectRepoDep
from src.core.exceptions import ForbiddenError, NotFoundError
from src.schemas.schemas import ProjectCreate, ProjectResponse, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    current_user: CurrentUserDep,
    repo: ProjectRepoDep,
) -> ProjectResponse:
    """Create a new project owned by the current user."""
    project = await repo.create(payload, owner_id=current_user.id)
    return ProjectResponse.model_validate(project)


@router.get("", response_model=list[ProjectResponse])
async def list_projects(current_user: CurrentUserDep, repo: ProjectRepoDep) -> list[ProjectResponse]:
    """List all projects belonging to the current user."""
    projects = await repo.list_for_owner(owner_id=current_user.id)
    return [ProjectResponse.model_validate(p) for p in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    current_user: CurrentUserDep,
    repo: ProjectRepoDep,
) -> ProjectResponse:
    try:
        project = await repo.get(project_id, owner_id=current_user.id)
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    except ForbiddenError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return ProjectResponse.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    payload: ProjectUpdate,
    current_user: CurrentUserDep,
    repo: ProjectRepoDep,
) -> ProjectResponse:
    try:
        project = await repo.update(project_id, owner_id=current_user.id, payload=payload)
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    except ForbiddenError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return ProjectResponse.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int,
    current_user: CurrentUserDep,
    repo: ProjectRepoDep,
) -> None:
    try:
        await repo.delete(project_id, owner_id=current_user.id)
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    except ForbiddenError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
