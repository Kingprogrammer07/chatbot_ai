# Mandarin Cargo AI

Self-learning Telegram userbot + FastAPI backend. Architecture: see `mandarin_cargo_ai_architecture.md`. Build plan: see `TASK.md`. Coding rules: see `CLAUDE.md`.

## Stack

Python **3.11 / 3.12 / 3.13** (excluding 3.14+), FastAPI, Pyrofork (Pyrogram fork), SQLAlchemy 2.0 async, PostgreSQL 16 + pgvector, Redis 7, Celery, Alembic, Docker.

> **Pyrogram note:** the project depends on `pyrofork` — a maintained fork that imports as `pyrogram` (no code change needed) and ships pre-built wheels for 3.13. Vanilla `pyrogram` 2.0.x has no 3.13 wheels.

## Quickstart (local dev)

```bash
# 1. Install deps (default: skips heavy/optional packages)
poetry install

# Optional extras:
poetry install --extras "tgcrypto"          # speed up Telegram crypto (Linux/Mac)
poetry install --extras "windows-magic"     # libmagic on Windows (else mimetypes fallback)
poetry install --extras "local-embedding"   # sentence-transformers (offline embeddings)
poetry install --extras "lingua"            # extra language detector

# 2. Copy env and fill in values
cp .env.example .env

# 3. Generate Fernet key (used for encrypting external_api_configs.auth_value)
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# paste into FERNET_KEY in .env

# 4. Bring up Postgres + Redis (Docker)
docker compose up -d db redis

# 5. Apply migrations
poetry run alembic upgrade head

# 6. Seed initial knowledge
poetry run python -m scripts.seed_knowledge

# 7. Run API
poetry run uvicorn app.api.main:app --reload --host 0.0.0.0 --port 8000

# 8. Run Telegram userbot (in another shell)
poetry run python -m app.bot_main

# 9. Run Celery worker (Phase 4)
poetry run celery -A app.core.celery_app worker -l info
```

## Project layout

See spec §4 for full tree. Top-level:

- `app/core/` — config, database, redis, logging, exceptions, celery
- `app/db/models/` — SQLAlchemy ORM
- `app/schemas/` — Pydantic I/O
- `app/repositories/` — DB access (with `interfaces/`)
- `app/services/` — business logic (ai/, knowledge/, media/, external/, messaging/, session/)
- `app/telegram/` — Pyrogram userbot (handlers, filters)
- `app/api/` — FastAPI routes
- `app/tasks/` — Celery jobs
- `alembic/` — migrations
- `scripts/` — seeders, importers
- `tests/` — unit + integration + e2e

## Critical rules

1. Handlers and routes contain **zero** business logic.
2. `BrainService` orchestrates only — no detection/embedding inside.
3. Services depend on **interfaces**, not concrete classes.
4. Every KB write covers all 4 languages: `uz`, `uz_cyr`, `ru`, `en`.
5. Soft delete only.
6. Async everywhere. Loguru only. No PII in logs.

## Migrations

```bash
# Create
poetry run alembic revision --autogenerate -m "add foo"

# Apply
poetry run alembic upgrade head

# Rollback one
poetry run alembic downgrade -1
```

## Testing (Phase 4)

```bash
poetry run pytest                                  # unit + integration + e2e (mocked)
poetry run pytest tests/unit -v
poetry run pytest --cov=app --cov-report=html
```

## If `poetry run alembic` fails with `ModuleNotFoundError`

Means Poetry never installed deps into the active venv. Two fixes:

```bash
# Option A — Poetry-managed venv (recommended)
deactivate                            # leave hand-rolled venv
Remove-Item -Recurse -Force venv      # PowerShell — or `rm -rf venv` on bash
poetry env use 3.13                   # or 3.11/3.12
poetry install
poetry run alembic upgrade head

# Option B — install via pip into existing venv
poetry export -f requirements.txt --without-hashes -o requirements.txt
pip install -r requirements.txt
alembic upgrade head
```
  Quick test now (no bot needed): http://localhost:8000/docs — click Authorize, paste:
  Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJhZG1pbiIsImV4cCI6MTc3ODA3MDE4MSwiaWF0IjoxNzc3OTgzNzgxfQ.ujF44rlPMmxvzmsqROcYfKdXLojjDeHlyAogPpXjVYA
  Try /api/v1/knowledge/search with body {"query":"yetkazib berish","threshold":0.7,"limit":5}.

  Want me to drop threshold to 0.72 in .env + restart API now?