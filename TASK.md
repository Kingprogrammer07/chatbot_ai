# TASK.md — Mandarin Cargo AI Implementation Plan

Source: `mandarin_cargo_ai_architecture.md`. Phases follow spec §14.

Status legend: `[ ]` todo · `[~]` in progress · `[x]` done · `[!]` blocked

---

## Phase 0 — Project bootstrap

- [x] `pyproject.toml` (Poetry, Python 3.11+, all deps from spec §2)
- [x] `.env.example` (every var from spec §13)
- [x] `.gitignore` (`.env`, `*.session`, `__pycache__`, `.venv`, `*.pyc`, `.pytest_cache`, `.mypy_cache`, `dist`, `build`, `*.egg-info`, `htmlcov`, `.coverage`)
- [x] `README.md` (quickstart: install, env, migrate, run)
- [x] `alembic.ini` + `alembic/env.py` + `alembic/versions/`
- [x] Empty package skeleton per spec §4 (all `__init__.py`)

## Phase 1 — Core skeleton (knowledge loop end-to-end)

Goal: bot answers known Q from KB, escalates unknown to admin group, learns from admin reply.

### 1A — Core infra
- [ ] `app/core/config.py` — Pydantic `Settings` + `get_settings()` lru_cache
- [ ] `app/core/database.py` — async SQLAlchemy engine + `AsyncSessionLocal` + `get_db` dep
- [ ] `app/core/redis_client.py` — async Redis pool + helpers
- [ ] `app/core/logging.py` — Loguru config (file rotation, JSON in prod, no PII)
- [ ] `app/core/exceptions.py` — `AppException`, `NotFoundError`, `ValidationError`, `ExternalAPIError`
- [ ] `app/core/celery_app.py` — Celery app (broker+backend from settings)

### 1B — DB models (spec §5)
- [ ] `app/db/models/base.py` — `Base`, `TimestampMixin`
- [ ] `app/db/models/category.py`
- [ ] `app/db/models/knowledge.py` — `KnowledgeBase` with `vector(1536)`
- [ ] `app/db/models/pending_question.py`
- [ ] `app/db/models/conversation.py`
- [ ] `app/db/models/user.py` — `TelegramUser`
- [ ] `app/db/models/linked_group.py`
- [ ] `app/db/models/external_api.py` — `ExternalAPIConfig` (Fernet-encrypted `auth_value`)
- [ ] `app/db/models/template_import.py`
- [ ] Alembic initial migration `001_initial_schema.py` (incl. `vector`, `pgcrypto`, HNSW index)

### 1C — Pydantic schemas
- [ ] `app/schemas/common.py` — `Pagination`, `StatusResponse`, `ErrorResponse`
- [ ] `app/schemas/knowledge.py`
- [ ] `app/schemas/pending_question.py`
- [ ] `app/schemas/conversation.py`
- [ ] `app/schemas/user.py`
- [ ] `app/schemas/linked_group.py`
- [ ] `app/schemas/external_api.py`
- [ ] `app/schemas/template.py`

### 1D — Repositories
- [ ] `app/repositories/base.py` — generic CRUD
- [ ] `app/repositories/interfaces/i_knowledge_repository.py`
- [ ] `app/repositories/interfaces/i_pending_repository.py`
- [ ] `app/repositories/interfaces/i_user_repository.py`
- [ ] `app/repositories/interfaces/i_conversation_repository.py`
- [ ] `app/repositories/knowledge_repository.py` — pgvector cosine search via `<=>`
- [ ] `app/repositories/pending_repository.py`
- [ ] `app/repositories/user_repository.py`
- [ ] `app/repositories/conversation_repository.py`
- [ ] `app/repositories/group_repository.py`
- [ ] `app/repositories/api_config_repository.py`

### 1E — AI services
- [ ] `app/services/ai/interfaces/i_embedding_service.py`
- [ ] `app/services/ai/interfaces/i_language_detector.py`
- [ ] `app/services/ai/embedding_service.py` — `OpenAIEmbeddingService` + `LocalEmbeddingService`
- [ ] `app/services/ai/language_detector.py` — uz/uz_cyr/ru/en (Cyrillic-Uzbek + Latin markers)
- [ ] `app/services/ai/intent_classifier.py` — greeting/question/tracking/media

### 1F — Knowledge services
- [ ] `app/services/knowledge/brain_service.py` — orchestrator only
- [ ] `app/services/knowledge/learning_service.py` — admin reply → KB row
- [ ] `app/services/knowledge/template_service.py` (stub for Phase 3)

### 1G — Messaging + session
- [ ] `app/services/messaging/response_templates.py` — full 4-lang templates
- [ ] `app/services/messaging/message_builder.py`
- [ ] `app/services/messaging/admin_notifier.py`
- [ ] `app/services/session/session_service.py` — Redis sessions

### 1H — Telegram layer
- [ ] `app/telegram/client.py` — Pyrogram client factory
- [ ] `app/telegram/middleware.py` — user upsert, session bootstrap
- [ ] `app/telegram/filters/is_private.py`
- [ ] `app/telegram/filters/is_admin_group.py`
- [ ] `app/telegram/filters/is_reply_to_bot.py`
- [ ] `app/telegram/handlers/private_handler.py`
- [ ] `app/telegram/handlers/admin_reply_handler.py`
- [ ] `app/telegram/handlers/group_handler.py` (passive learner stub)
- [ ] Bot entry point `app/bot_main.py` — wires DI + starts Pyrogram

### 1I — Minimal FastAPI
- [ ] `app/api/main.py` — health endpoint only for Phase 1
- [ ] `app/api/dependencies.py`

### 1J — Bootstrap scripts
- [ ] `scripts/seed_knowledge.py` — initial Q&A
- [ ] `scripts/create_admin.py` — first API key

### 1K — Phase 1 verification
- [ ] Manual: `alembic upgrade head` works on local Postgres
- [ ] Manual: bot starts, answers seeded Q, escalates unknown, learns from admin reply
- [ ] No PII in logs

## Phase 2 — Media + external APIs

### 2A — Media processors
- [x] `app/services/media/interfaces/i_media_processor.py`
- [x] `app/services/media/image_processor.py` — pytesseract OCR (uzb+rus+eng), Pillow preprocess
- [x] `app/services/media/pdf_processor.py` — pymupdf, MAX_PAGES=20, OCR fallback for image-only pages
- [x] `app/services/media/docx_processor.py` — python-docx, paragraphs + tables
- [x] `app/services/media/media_router.py` — python-magic MIME, exact + wildcard match

### 2B — External APIs
- [x] `app/services/external/api_caller.py` — httpx async, auth: none/bearer/api_key/header/query/basic
- [x] `app/services/external/tracking_service.py` — `ExternalAPIService` (matches by `trigger_keywords`, extracts code via regex)
- [x] `app/services/external/response_formatter.py` — `response_mapping` JSONB → text (mini JSONPath, per-language template)
- [x] Fernet encrypt/decrypt helper in `core/security.py` (already in Phase 1)

### 2C — Telegram media handler
- [x] `app/telegram/handlers/media_handler.py` — download to tmp, hand to BrainService.process_media, cleanup
- [x] `app/telegram/filters/is_media.py` — private + photo/document
- [x] `BrainService.process_media` — route media → process_message
- [x] `BrainService` tracking branch (Intent.TRACKING → ExternalAPIService.try_handle, fallback TRACKING_NOT_FOUND)
- [x] DI wired in `app/bot_main.py`

### 2D — Phase 2 verification
- [ ] Manual: image OCR returns text (sample receipt photo)
- [ ] Manual: PDF + DOCX text extraction
- [ ] Manual: tracking config row → user query → API hit → formatted reply

## Phase 3 — FastAPI admin panel backend

### 3A — Auth + middleware
- [x] `app/api/middleware/auth_middleware.py` — re-exports `auth_dep` (JWT bearer)
- [x] `app/api/middleware/cors_middleware.py` — `install_cors(app)`

### 3B-svc — Admin services (logic out of routes)
- [x] `app/services/knowledge/knowledge_admin_service.py` — create/update embed, search, soft-delete, bulk
- [x] `app/services/knowledge/pending_admin_service.py` — list/get/answer/cancel (answer = embed + KB row + mark answered)
- [x] `app/services/analytics_service.py` — overview/top-questions/unanswered SQL aggregates
- [x] `app/services/knowledge/template_service.py` — full impl: records `template_imports` row, embeds + inserts

### 3B — Routes (spec §11)
- [x] `app/api/routes/knowledge.py` — list/create/get/put/patch/delete/search/bulk
- [x] `app/api/routes/pending.py` — list/get/answer/cancel
- [x] `app/api/routes/conversations.py` — per-user paginated logs
- [x] `app/api/routes/users.py` — list/get/patch (block flag + preferred_language)
- [x] `app/api/routes/groups.py` — list/create/patch/deactivate
- [x] `app/api/routes/external_apis.py` — CRUD (auth_value Fernet-encrypted at rest, never returned)
- [x] `app/api/routes/templates.py` — JSON payload import + file (CSV/JSON) import + imports list + exports
- [x] `app/api/routes/analytics.py` — /overview /top-questions /unanswered

### 3C — WebSocket
- [x] `/ws/live` — JWT via `?token=`, Redis pub/sub bridge for `mc:pending:new` + `mc:pending:answered`
- [x] `app/core/redis_client.py` — `Channels` + `publish()` helper
- [x] `BrainService` publishes `PENDING_NEW` after pending row insert
- [x] `LearningService` publishes `PENDING_ANSWERED` after KB write

### 3D — Scripts
- [x] `scripts/import_template.py` — CLI for CSV/JSON imports

### 3E — Phase 3 verification
- [ ] Manual: `uvicorn app.api.main:app` boots, `/docs` shows all routers
- [ ] Manual: JWT (`scripts/create_admin.py admin`) → `Authorization: Bearer …` works
- [ ] Manual: `/ws/live?token=…` receives `{channel,data}` envelope when bot escalates pending

## Phase 4 — Quality + ops

### 4A — Celery tasks
- [x] `app/tasks/cleanup_tasks.py` — `cleanup_expired_pending` (hourly via beat)
- [x] `app/tasks/embedding_tasks.py` — `embed_knowledge`, `backfill_missing_embeddings` (15-min beat)
- [x] `app/tasks/sync_tasks.py` — `heartbeat` (1-min beat, writes `bot:status`), `sync_group_messages` stub
- [x] `app/core/celery_app.py` — beat schedule wired

### 4B — Tests
- [x] `tests/conftest.py` — env defaults, opt-in DB/Redis markers
- [x] `tests/unit/test_language_detector.py`
- [x] `tests/unit/test_intent_classifier.py`
- [x] `tests/unit/test_response_formatter.py`
- [x] `tests/unit/test_message_builder.py`
- [x] `tests/unit/test_media_router.py`
- [x] `tests/unit/test_security_crypto.py` — Fernet + JWT round-trip
- [x] `tests/integration/test_api_caller.py` — httpx MockTransport
- [x] `tests/integration/test_tracking_service.py` — DB + caller mocked
- [x] `tests/e2e/test_brain_service_flow.py` — orchestration with mocked repos

### 4C — Rate limiting + polish
- [x] `app/api/middleware/rate_limit.py` — per-IP, Redis-backed, 120/min cap, exempts /health + /ws
- [x] Graceful shutdown — `SIGINT`/`SIGTERM` handlers in `bot_main.py` (POSIX `add_signal_handler`, Windows fallback)
- [x] Telegram-side rate limit already in `SessionService.hit_rate_limit`

### 4D — Ops
- [x] `docker/Dockerfile.api` — Python 3.11-slim, libmagic, tesseract uzb+rus+eng
- [x] `docker/Dockerfile.bot` — same base + sessions volume
- [x] `docker/nginx.conf` — reverse proxy + WebSocket upgrade
- [x] `docker-compose.yml` (api, bot, db pgvector/pg16, redis, celery_worker, celery_beat, nginx)
- [x] `docker-compose.dev.yml` (volume mounts, uvicorn --reload, ports exposed)
- [x] `.github/workflows/ci.yml` — ruff + black + pytest

### 4E — Phase 4 verification
- [ ] `poetry run pytest tests/unit tests/integration tests/e2e` green
- [ ] `docker compose up` boots all 7 services healthy
- [ ] Celery worker + beat fires `cleanup_expired_pending` and `heartbeat`

---

## Cross-cutting rules (apply every phase)

- Handlers/routes = thin. All logic in services.
- Services depend on **interfaces**, not concrete classes. Wire via DI.
- Every KB write covers all 4 langs (uz/uz_cyr/ru/en) + embedding.
- Soft delete only (`is_active=False`).
- Async everywhere (DB + HTTP).
- Loguru only. No `print`. No PII (phone, full text) in logs.
- Redis keys: prefixes from spec §12.
- Every schema change = new Alembic migration.
- Encrypted at rest: `external_api_configs.auth_value` (Fernet).
