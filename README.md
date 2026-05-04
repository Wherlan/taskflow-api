# Taskflow API

A production-ready async **task and project management REST API** built with FastAPI, JWT authentication, and SQLAlchemy 2.0.

## Features

- User registration and login with **JWT access + refresh tokens**
- Projects: create, list, update, delete
- Tasks: scoped to projects, with status transitions and due dates
- **Ownership enforcement** — users only see and edit their own resources
- Repository pattern + service layer separation
- Alembic migrations
- Full test coverage with in-memory SQLite

## Tech Stack

| Layer | Library |
|---|---|
| Framework | FastAPI 0.115+ |
| Auth | PyJWT 2.9 + passlib bcrypt |
| ORM | SQLAlchemy 2.0 (async) |
| Validation | Pydantic v2 |
| Migrations | Alembic |
| Server | Uvicorn |
| Tests | pytest + httpx |

## Quick Start

```bash
cp .env.example .env
pip install -e ".[dev]"

alembic upgrade head
uvicorn src.main:app --reload
```

Swagger UI: `http://localhost:8000/docs`

## Auth Flow

```
POST /api/v1/auth/register   → create account
POST /api/v1/auth/login      → { access_token, refresh_token }
POST /api/v1/auth/refresh    → new access_token
```

All `/api/v1/projects` and `/api/v1/tasks` routes require `Authorization: Bearer <access_token>`.

## Project Layout

```
taskflow-api/
├── src/
│   ├── api/
│   │   ├── dependencies/   # Auth, DB session, repo deps
│   │   └── routes/         # auth, projects, tasks
│   ├── core/               # Settings, security helpers, exceptions
│   ├── models/             # SQLAlchemy table models
│   ├── repository/         # Data-access layer
│   ├── schemas/            # Pydantic I/O schemas
│   ├── services/           # Business logic (auth service)
│   └── main.py
├── tests/
├── alembic/
├── .env.example
└── pyproject.toml
```

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite+aiosqlite:///./taskflow.db` | Async DB connection string |
| `SECRET_KEY` | — | **Required.** Sign JWT tokens |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token lifetime |
| `DEBUG` | `false` | Enable SQLAlchemy echo |
