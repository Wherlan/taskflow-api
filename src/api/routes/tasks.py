from fastapi import APIRouter, HTTPException, status

from src.api.dependencies.deps import CurrentUserDep, TaskRepoDep
from src.core.exceptions import ForbiddenError, NotFoundError
from src.schemas.schemas import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/projects/{project_id}/tasks", tags=["tasks"])


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    project_id: int,
    payload: TaskCreate,
    current_user: CurrentUserDep,
    repo: TaskRepoDep,
) -> TaskResponse:
    """Create a task inside a project you own."""
    try:
        task = await repo.create(project_id, owner_id=current_user.id, payload=payload)
    except (NotFoundError, ForbiddenError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return TaskResponse.model_validate(task)


@router.get("", response_model=list[TaskResponse])
async def list_tasks(
    project_id: int,
    current_user: CurrentUserDep,
    repo: TaskRepoDep,
) -> list[TaskResponse]:
    try:
        tasks = await repo.list_for_project(project_id, owner_id=current_user.id)
    except (NotFoundError, ForbiddenError) as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return [TaskResponse.model_validate(t) for t in tasks]


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(
    project_id: int,
    task_id: int,
    payload: TaskUpdate,
    current_user: CurrentUserDep,
    repo: TaskRepoDep,
) -> TaskResponse:
    try:
        task = await repo.update(task_id, owner_id=current_user.id, payload=payload)
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
    except ForbiddenError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return TaskResponse.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    project_id: int,
    task_id: int,
    current_user: CurrentUserDep,
    repo: TaskRepoDep,
) -> None:
    try:
        await repo.delete(task_id, owner_id=current_user.id)
    except NotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found.")
    except ForbiddenError:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
