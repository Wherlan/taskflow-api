from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import ForbiddenError, NotFoundError
from src.models.models import Project, Task
from src.schemas.schemas import ProjectCreate, ProjectUpdate, TaskCreate, TaskUpdate


class ProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, payload: ProjectCreate, owner_id: int) -> Project:
        project = Project(name=payload.name, description=payload.description, owner_id=owner_id)
        self._session.add(project)
        await self._session.flush()
        await self._session.refresh(project)
        return project

    async def list_for_owner(self, owner_id: int) -> list[Project]:
        result = await self._session.execute(
            select(Project)
            .where(Project.owner_id == owner_id)
            .order_by(Project.created_at.desc())
        )
        return list(result.scalars().all())

    async def get(self, project_id: int, owner_id: int) -> Project:
        project = await self._get_or_404(project_id)
        if project.owner_id != owner_id:
            raise ForbiddenError("You do not own this project.")
        return project

    async def update(self, project_id: int, owner_id: int, payload: ProjectUpdate) -> Project:
        project = await self.get(project_id, owner_id)
        if payload.name is not None:
            project.name = payload.name
        if payload.description is not None:
            project.description = payload.description
        await self._session.flush()
        await self._session.refresh(project)
        return project

    async def delete(self, project_id: int, owner_id: int) -> None:
        project = await self.get(project_id, owner_id)
        await self._session.delete(project)

    async def _get_or_404(self, project_id: int) -> Project:
        result = await self._session.execute(select(Project).where(Project.id == project_id))
        project = result.scalar_one_or_none()
        if project is None:
            raise NotFoundError(f"Project {project_id} not found.")
        return project


class TaskRepository:
    def __init__(self, session: AsyncSession, project_repo: ProjectRepository) -> None:
        self._session = session
        self._project_repo = project_repo

    async def create(self, project_id: int, owner_id: int, payload: TaskCreate) -> Task:
        # Validates ownership
        await self._project_repo.get(project_id, owner_id)
        task = Task(
            title=payload.title,
            description=payload.description,
            status=payload.status,
            due_date=payload.due_date,
            project_id=project_id,
        )
        self._session.add(task)
        await self._session.flush()
        await self._session.refresh(task)
        return task

    async def list_for_project(self, project_id: int, owner_id: int) -> list[Task]:
        await self._project_repo.get(project_id, owner_id)
        result = await self._session.execute(
            select(Task)
            .where(Task.project_id == project_id)
            .order_by(Task.created_at.desc())
        )
        return list(result.scalars().all())

    async def get(self, task_id: int, owner_id: int) -> Task:
        task = await self._get_or_404(task_id)
        # Verify project ownership
        await self._project_repo.get(task.project_id, owner_id)
        return task

    async def update(self, task_id: int, owner_id: int, payload: TaskUpdate) -> Task:
        task = await self.get(task_id, owner_id)
        if payload.title is not None:
            task.title = payload.title
        if payload.description is not None:
            task.description = payload.description
        if payload.status is not None:
            task.status = payload.status
        if payload.due_date is not None:
            task.due_date = payload.due_date
        await self._session.flush()
        await self._session.refresh(task)
        return task

    async def delete(self, task_id: int, owner_id: int) -> None:
        task = await self.get(task_id, owner_id)
        await self._session.delete(task)

    async def _get_or_404(self, task_id: int) -> Task:
        result = await self._session.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()
        if task is None:
            raise NotFoundError(f"Task {task_id} not found.")
        return task
