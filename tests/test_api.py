"""
Integration tests for Taskflow API.

Run with:  pytest tests/ -v
"""

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from src.main import app
from src.repository.database import Base, get_session

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, future=True)
TestSessionFactory = async_sessionmaker(bind=test_engine, expire_on_commit=False)


async def override_get_session():
    async with TestSessionFactory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@pytest.fixture(autouse=True)
async def setup_db():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client():
    app.dependency_overrides[get_session] = override_get_session
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

_USER = {"email": "alice@example.com", "display_name": "Alice", "password": "s3cr3tpass"}


async def _register_and_login(client: AsyncClient, user: dict = _USER) -> str:
    await client.post("/api/v1/auth/register", json=user)
    resp = await client.post(
        "/api/v1/auth/login", json={"email": user["email"], "password": user["password"]}
    )
    return resp.json()["access_token"]


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ------------------------------------------------------------------
# Auth tests
# ------------------------------------------------------------------


async def test_register_returns_201(client: AsyncClient):
    resp = await client.post("/api/v1/auth/register", json=_USER)
    assert resp.status_code == 201
    assert resp.json()["email"] == _USER["email"]


async def test_duplicate_email_returns_409(client: AsyncClient):
    await client.post("/api/v1/auth/register", json=_USER)
    resp = await client.post("/api/v1/auth/register", json=_USER)
    assert resp.status_code == 409


async def test_login_returns_tokens(client: AsyncClient):
    await client.post("/api/v1/auth/register", json=_USER)
    resp = await client.post(
        "/api/v1/auth/login", json={"email": _USER["email"], "password": _USER["password"]}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "access_token" in body
    assert "refresh_token" in body


async def test_wrong_password_returns_401(client: AsyncClient):
    await client.post("/api/v1/auth/register", json=_USER)
    resp = await client.post(
        "/api/v1/auth/login", json={"email": _USER["email"], "password": "wrong"}
    )
    assert resp.status_code == 401


# ------------------------------------------------------------------
# Project tests
# ------------------------------------------------------------------


async def test_create_project(client: AsyncClient):
    token = await _register_and_login(client)
    resp = await client.post(
        "/api/v1/projects",
        json={"name": "My Project", "description": "A test project"},
        headers=_auth(token),
    )
    assert resp.status_code == 201
    assert resp.json()["name"] == "My Project"


async def test_list_projects_scoped_to_owner(client: AsyncClient):
    token_a = await _register_and_login(client, _USER)
    token_b = await _register_and_login(
        client, {"email": "bob@example.com", "display_name": "Bob", "password": "s3cr3tpass"}
    )

    await client.post("/api/v1/projects", json={"name": "Alice's"}, headers=_auth(token_a))
    await client.post("/api/v1/projects", json={"name": "Bob's"}, headers=_auth(token_b))

    resp_a = await client.get("/api/v1/projects", headers=_auth(token_a))
    assert len(resp_a.json()) == 1
    assert resp_a.json()[0]["name"] == "Alice's"


async def test_delete_project(client: AsyncClient):
    token = await _register_and_login(client)
    create = await client.post("/api/v1/projects", json={"name": "Temp"}, headers=_auth(token))
    pid = create.json()["id"]
    resp = await client.delete(f"/api/v1/projects/{pid}", headers=_auth(token))
    assert resp.status_code == 204


# ------------------------------------------------------------------
# Task tests
# ------------------------------------------------------------------


async def test_create_task(client: AsyncClient):
    token = await _register_and_login(client)
    proj = await client.post("/api/v1/projects", json={"name": "P1"}, headers=_auth(token))
    pid = proj.json()["id"]

    resp = await client.post(
        f"/api/v1/projects/{pid}/tasks",
        json={"title": "Do the thing", "status": "todo"},
        headers=_auth(token),
    )
    assert resp.status_code == 201
    assert resp.json()["title"] == "Do the thing"
    assert resp.json()["status"] == "todo"


async def test_update_task_status(client: AsyncClient):
    token = await _register_and_login(client)
    proj = await client.post("/api/v1/projects", json={"name": "P2"}, headers=_auth(token))
    pid = proj.json()["id"]
    task = await client.post(
        f"/api/v1/projects/{pid}/tasks", json={"title": "Task"}, headers=_auth(token)
    )
    tid = task.json()["id"]

    resp = await client.patch(
        f"/api/v1/projects/{pid}/tasks/{tid}",
        json={"status": "done"},
        headers=_auth(token),
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"


async def test_unauthenticated_request_returns_403(client: AsyncClient):
    resp = await client.get("/api/v1/projects")
    assert resp.status_code in (401, 403)
