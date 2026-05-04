from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from src.api.routes.auth import router as auth_router
from src.api.routes.projects import router as projects_router
from src.api.routes.tasks import router as tasks_router
from src.core.config import get_settings
from src.repository.database import Base, engine

# import models so metadata is populated before create_all
import src.models.models  # noqa: F401

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title="Taskflow API",
    description="Async project and task manager with JWT authentication.",
    version="0.1.0",
    lifespan=lifespan,
)

_V1 = "/api/v1"
app.include_router(auth_router, prefix=_V1)
app.include_router(projects_router, prefix=_V1)
app.include_router(tasks_router, prefix=_V1)
