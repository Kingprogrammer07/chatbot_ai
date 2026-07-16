<div align="center">

# 🍊 Mandarin Cargo AI

**A self-learning Telegram userbot + FastAPI backend for a cargo company.**

Answers customers from a multilingual knowledge base, silently escalates what it
doesn't know to an admin group, and permanently learns every admin answer — so it
never has to ask twice.

![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL%2016-pgvector-4169E1?logo=postgresql&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7-DC382D?logo=redis&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0%20async-D71F00)
![Poetry](https://img.shields.io/badge/Poetry-managed-60A5FA?logo=poetry&logoColor=white)

</div>

---

## What it does

A customer sends a direct message to the userbot. `BrainService` detects the
language, classifies the intent, embeds the message, and runs a **pgvector cosine
similarity search** against a multilingual knowledge base.

- **Match above the threshold** → the bot replies instantly, in the customer's own
  language (Uzbek-Latin, Uzbek-Cyrillic, Russian, or English).
- **No match** → the bot stays silent to the customer and quietly forwards the
  question to an admin group. When an admin replies, `LearningService` embeds the
  Q/A and writes it to the knowledge base. The next customer with that question is
  answered automatically — no human involved.

It also reads **photos, PDFs, and DOCX** (OCR + text extraction), routes
tracking/pricing questions to **admin-configured external APIs**, and ships a
**FastAPI admin panel** with a live WebSocket feed.

```mermaid
flowchart TD
    U([Customer DM]) --> B{BrainService}
    B -->|detect lang · classify intent| B
    B -->|tracking keyword| EXT[External API<br/>tracking / pricing]
    B -->|embed + pgvector search| KB[(Knowledge Base)]
    KB -->|similarity ≥ 0.82| R([Reply in user's language])
    KB -->|no match| P[(pending_questions)]
    P --> AG[Admin group<br/>forwarded question]
    AG -->|admin replies| L{{LearningService}}
    L -->|embed + write KB row| KB
    L -.->|same question later| R
```

---

## Features

- 🧠 **Self-learning loop** — unknown questions become permanent knowledge from a single admin reply.
- 🌐 **4 languages** — every knowledge row stores `uz` (Latin), `uz_cyr` (Cyrillic), `ru`, `en`; a deterministic detector tells Uzbek-Latin from Uzbek-Cyrillic from Russian.
- 🔎 **Semantic search** — `vector(1536)` embeddings with an HNSW cosine index; tunable `SIMILARITY_THRESHOLD`.
- 🔌 **Swappable AI providers** — embeddings via OpenAI, Gemini, Kimi, Ollama, or a local SentenceTransformer, selected by env var. No concrete provider is imported anywhere.
- 💬 **Context-aware follow-ups** — an optional LLM rewriter turns "10 kg" into a self-contained query using recent history.
- 📎 **Media understanding** — image OCR (Tesseract), PDF (PyMuPDF, OCR fallback), DOCX; routed by MIME.
- 🛰️ **Runtime-configurable external APIs** — admins add tracking/pricing endpoints as DB rows; secrets encrypted at rest (Fernet).
- 🖥️ **Admin panel** — JWT-secured SPA for knowledge, pending questions, users, groups, external APIs, and a live event feed.
- ⏱️ **Background jobs** — Celery beat handles pending-expiry cleanup, embedding backfill, and a bot heartbeat.
- 🐳 **Container-ready** — Docker Compose for Postgres, Redis, API, bot, Celery worker + beat, and Nginx.

---

## Architecture

Strict, MVVM-adapted layering — each layer may only depend downward, and **views
contain zero business logic**:

| Layer | Path | Responsibility |
|---|---|---|
| **Model** | `app/db/models/`, `app/schemas/` | SQLAlchemy ORM + Pydantic I/O schemas |
| **ViewModel — data** | `app/repositories/` (+ `interfaces/`) | DB access only; no domain logic |
| **ViewModel — logic** | `app/services/` | All business logic; depends on repository **interfaces** |
| **View** | `app/telegram/handlers/`, `app/api/routes/` | Receive → call one service → return |

`BrainService` is an **orchestrator only** — it composes other services in order and
holds no detection, embedding, or template logic itself:

```
LanguageDetector → IntentClassifier → SessionService → ContextResolver
        → EmbeddingService → KnowledgeRepository → MessageBuilder / AdminNotifier
```

Both entry points (`app/bot_main.py`, `app/api/main.py`) hand-wire the dependency
graph. `bot_main.py` is the canonical example of construction order and which
concrete class satisfies which interface.

> Coding conventions and the hard rules are documented in [`CLAUDE.md`](CLAUDE.md);
> the full design spec lives in [`mandarin_cargo_ai_architecture.md`](mandarin_cargo_ai_architecture.md).

---

## Tech stack

| Area | Choices |
|---|---|
| **Runtime** | Python 3.11 / 3.12 / 3.13 (excludes 3.14+), Poetry |
| **API** | FastAPI, Uvicorn, PyJWT, WebSockets |
| **Telegram** | Pyrofork (a maintained Pyrogram 2.x fork — imports as `pyrogram`) as a **userbot** (real account) |
| **Database** | PostgreSQL 16 + pgvector, SQLAlchemy 2.0 async, asyncpg, Alembic |
| **Cache / queue** | Redis 7, Celery |
| **AI** | OpenAI / Gemini / Kimi / Ollama / SentenceTransformer embeddings; langdetect (+ optional Lingua) |
| **Media** | Tesseract (pytesseract) + Pillow, PyMuPDF, python-docx, python-magic |
| **Security** | Fernet (cryptography), pgcrypto, JWT |
| **Tooling** | pytest + pytest-asyncio, ruff, black, mypy |

> **Why Pyrofork?** Vanilla `pyrogram` 2.0.x has `cffi` build issues on Python 3.12+/
> Windows and ships no 3.13 wheels. `pyrofork` is a drop-in fork with prebuilt wheels;
> it imports as `pyrogram`, so no code changes are needed.

---

## Project layout

```
app/
├─ core/            # config, database, redis, logging, exceptions, celery, security
├─ db/models/       # SQLAlchemy ORM (knowledge_base, pending_questions, …)
├─ schemas/         # Pydantic I/O schemas
├─ repositories/    # DB access, with interfaces/
├─ services/
│  ├─ ai/           # language detector, intent classifier, embeddings, context resolver
│  ├─ knowledge/    # BrainService (orchestrator), LearningService, admin/template services
│  ├─ media/        # MIME-routed image/PDF/DOCX text extraction
│  ├─ external/     # runtime-configurable tracking/pricing API calls
│  ├─ messaging/    # response templates, message builder, admin notifier, operator guide
│  └─ session/      # Redis per-user state, history, rate limiting
├─ telegram/        # Pyrogram userbot: client, handlers/, filters/
├─ api/             # FastAPI: routes/, middleware/, static/ (admin SPA), main.py
├─ tasks/           # Celery jobs (cleanup, embedding backfill, heartbeat)
├─ bot_main.py      # userbot entry — wires the DI graph
alembic/            # migrations (001_initial_schema.py creates pgvector + tables)
scripts/            # seed_knowledge, create_admin, generate_fernet_key, import_template
tests/              # unit + integration + e2e (external deps mocked)
docker/             # Dockerfile.api, Dockerfile.bot, nginx.conf
```

---

## Getting started

### Prerequisites

- Python **3.11–3.13** and [Poetry](https://python-poetry.org/)
- Docker + Docker Compose (for Postgres and Redis)
- Telegram **API ID / API hash** (from [my.telegram.org](https://my.telegram.org)) and the phone number of the account the userbot will run as
- An embedding provider key (OpenAI by default) — or run Ollama / local embeddings with no key

### 1. Install

```bash
poetry install                              # default: skips heavy/optional deps
```

Optional extras (install only what you need):

```bash
poetry install --extras "local-embedding"   # offline SentenceTransformer embeddings
poetry install --extras "lingua"            # higher-accuracy language detector
poetry install --extras "tgcrypto"          # faster Telegram crypto (Linux/macOS)
poetry install --extras "windows-magic"     # libmagic on Windows (else mimetypes fallback)
```

### 2. Configure

```bash
cp .env.example .env
# generate the Fernet key used to encrypt external-API secrets at rest:
poetry run python -m scripts.generate_fernet_key   # paste into FERNET_KEY
```

Fill in `.env` — at minimum `SECRET_KEY`, `FERNET_KEY`, `DATABASE_URL`, `REDIS_URL`,
the `TELEGRAM_*` block, `ADMIN_GROUP_ID`, the Celery URLs, and your embedding
provider key. See [Configuration](#configuration) below.

### 3. Bring up infra + migrate + seed

```bash
docker compose up -d db redis
poetry run alembic upgrade head
poetry run python -m scripts.seed_knowledge
poetry run python -m scripts.create_admin        # admin-panel login
```

### 4. Run

```bash
# FastAPI (admin panel at /admin, docs at /docs)
poetry run uvicorn app.api.main:app --reload --port 8000

# Telegram userbot (separate shell) — first run will ask for the login code
poetry run python -m app.bot_main

# Celery worker + beat (separate shells)
poetry run celery -A app.core.celery_app:celery_app worker -l info
poetry run celery -A app.core.celery_app:celery_app beat   -l info
```

Open **http://localhost:8000/admin** to log in, or **http://localhost:8000/docs**
for the interactive API.

---

## Configuration

Settings load from `.env` via Pydantic `BaseSettings` (`app/core/config.py`,
cached through `get_settings()`). See `.env.example` for the fully annotated set.

**Always required**

| Var | Purpose |
|---|---|
| `SECRET_KEY` | JWT signing / app secret |
| `FERNET_KEY` | Encrypts `external_api_configs.auth_value` at rest |
| `DATABASE_URL` | `postgresql+asyncpg://…` DSN |
| `REDIS_URL` | Sessions, cache, pending map, rate limiting |
| `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_PHONE_NUMBER` | Userbot login |
| `ADMIN_GROUP_ID` | Group where unknown questions are forwarded and taught |
| `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | Celery (typically Redis DBs 1 and 2) |
| `ADMIN_USERNAME`, `ADMIN_PASSWORD` | Admin-panel login — **change from `admin`/`admin`** |

**Provider-dependent** — only the block matching `EMBEDDING_PROVIDER`
(`openai` \| `gemini` \| `kimi` \| `ollama` \| `local`) needs real values, e.g.
`OPENAI_API_KEY`, `GEMINI_API_KEY`, or `KIMI_API_KEY`. `ollama`/`local` need no key.
`CONTEXT_RESOLVER_PROVIDER` selects the optional follow-up rewriter.

**Tunable (safe defaults)** — `SIMILARITY_THRESHOLD` (0.82), `EMBEDDING_DIMENSION`
(1536), `MAX_MESSAGES_PER_MINUTE`, TTLs, `LOG_*`, `CORS_ORIGINS`.

> ⚠️ **`EMBEDDING_DIMENSION` must stay `1536`** to match the `vector(1536)` column and
> HNSW index. Switching to a model of a different dimension requires a schema migration,
> not just an env change. When using Gemini embeddings, a threshold near **0.72** tends
> to work better than the OpenAI-tuned 0.82.

---

## Running with Docker

The full stack — `db`, `redis`, `api`, `bot`, `celery_worker`, `celery_beat`,
`nginx` — is defined in `docker-compose.yml`:

```bash
docker compose up -d --build          # production-style: Nginx fronts the API on :80
```

For local development, overlay hot-reload and exposed ports:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up
# API on :8000 (reload), Postgres on :5432, Redis on :6379; ./app is bind-mounted
```

The API image (`docker/Dockerfile.api`) is `python:3.13-slim` with Tesseract
(`uzb`/`rus`/`eng`) and `libmagic` baked in, runs as a non-root user, and exposes a
`/health` healthcheck. Userbot session files persist in the `bot_sessions` volume.

---

## Using the bot

**Customer (DM):** send a message or a photo/PDF/DOCX. You get an answer only when
the bot is confident; otherwise it stays silent and asks an admin behind the scenes.

**Admin (teaching):** when a question lands in the admin group, **reply** to that
forwarded message with the answer. The bot confirms it learned the Q/A, and future
identical questions are answered automatically.

**Operator (control):** type slash commands to yourself in Telegram **Saved
Messages** — `/status` shows a live health card (Redis heartbeat, active knowledge
rows, waiting questions); `/guide` (or `/help`) re-sends the operator manual.

---

## Admin panel & API

- **Panel:** `GET /admin` — an Alpine.js + Tailwind + Chart.js SPA (dashboard,
  knowledge, pending, users, groups, external APIs, live feed).
- **Auth:** `POST /api/v1/auth/login` returns a JWT bearer token (single admin).
- **REST:** all routers under `/api/v1` — `knowledge`, `pending`, `conversations`,
  `external-apis`, `groups`, `templates`, `users`, `analytics`, `auth`.
- **Live feed:** `GET /ws/live` (WebSocket) streams new/answered pending questions
  from Redis pub/sub; authenticate with `?token=<jwt>`.
- **Docs:** Swagger at `/docs`, ReDoc at `/redoc`.

Knowledge and external-API rows are **soft-deleted** (deactivated), never removed.

---

## Testing

Tests never require real infrastructure — `tests/conftest.py` stubs the required env
vars, and DB/Redis-marked tests skip unless `TEST_DATABASE_URL` / `TEST_REDIS_URL`
are set.

```bash
poetry run pytest                         # unit + integration + e2e (mocked)
poetry run pytest tests/unit -v
poetry run pytest tests/unit/test_language_detector.py::test_name   # single test
poetry run pytest --cov=app --cov-report=html

# quality gates
poetry run ruff check app tests
poetry run black --check app tests
poetry run mypy app
```

---

## Database migrations

Every schema change ships an Alembic migration — never edit the database by hand.

```bash
poetry run alembic revision --autogenerate -m "add foo"
poetry run alembic upgrade head
poetry run alembic downgrade -1
```

The initial migration (`001_initial_schema.py`) enables the `pgcrypto` and `vector`
extensions and builds the HNSW index (`vector_cosine_ops`, `m=16`,
`ef_construction=64`) via raw SQL, since Alembic can't autogenerate it.

---

## Background jobs

Celery beat (`app/core/celery_app.py`) schedules:

| Task | Cadence | Purpose |
|---|---|---|
| `cleanup_expired_pending` | hourly | Expire stale `pending_questions` |
| `backfill_missing_embeddings` | 15 min | Embed knowledge rows missing a vector |
| `heartbeat` | 1 min | Write the `bot:status` Redis heartbeat |

---

## Project status

The codebase implements the full architecture across all planned phases — data
layer, AI services, the Brain/Learning knowledge loop, the Telegram userbot, media
processing, external APIs, the admin panel + WebSocket, Celery jobs, and Docker/CI
scaffolding. End-to-end verification against a live Telegram account and a real
Postgres/Redis deployment is the remaining sign-off work (see [`TASK.md`](TASK.md)
for the phase checklist).

---

## Documentation

| Doc | What's in it |
|---|---|
| [`mandarin_cargo_ai_architecture.md`](mandarin_cargo_ai_architecture.md) | Full spec — directory tree, DB DDL, per-file responsibilities, Redis keys, env vars |
| [`CLAUDE.md`](CLAUDE.md) | Commands + the load-bearing coding rules and conventions |
| [`TASK.md`](TASK.md) | Phased build plan and verification checklist |

---

<div align="center">
<sub>Built for Mandarin Cargo — teaches itself, one answer at a time.</sub>
</div>
