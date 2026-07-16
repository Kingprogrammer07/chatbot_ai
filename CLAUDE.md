# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository state

This repo currently contains **only the architecture specification** (`mandarin_cargo_ai_architecture.md`, written in Uzbek). No source code, `pyproject.toml`, Dockerfiles, or `.env.example` exist yet — they are described in the spec but not committed. Treat the spec as the source of truth for structure, naming, and layering when scaffolding code.

There is no git repository, no test suite, no build/lint/run commands defined yet. When the user asks to "build", "test", or "run" something, first check whether the relevant code/tooling has been created; if not, scaffold it per Section 4 of the spec before inventing commands.

## Project: Mandarin Cargo AI

Self-learning Telegram userbot + FastAPI backend for a cargo company. Core loop:

1. User DMs the userbot.
2. `BrainService` detects language, classifies intent, embeds the message, runs pgvector similarity search against `knowledge_base`.
3. Match above `SIMILARITY_THRESHOLD` (0.82) → reply from KB. No match → forward to admin group, stay silent to user.
4. Admin replies in admin group → `LearningService` stores the Q/A in all supported languages with embedding; future identical questions are answered automatically.

## Architecture (MVVM-adapted, strict layering)

| Layer | Path | Allowed responsibility |
|---|---|---|
| Model | `app/db/models/`, `app/schemas/` | SQLAlchemy ORM + Pydantic I/O schemas |
| ViewModel — data | `app/repositories/` (with `interfaces/`) | DB access only; no domain logic |
| ViewModel — logic | `app/services/` | All business logic; depends only on repository **interfaces** |
| View | `app/telegram/handlers/`, `app/api/routes/` | Receive request, call service, return response. **No logic.** |

Hard rules from the spec — enforce these in reviews and when writing new code:

- **Handlers and routes contain zero business logic.** They call one service method and return. If logic creeps in, refactor into a service.
- **`BrainService` is an orchestrator only.** It composes other services in order (LanguageDetector → IntentClassifier → SessionService → EmbeddingService → KnowledgeRepository → MessageBuilder/AdminNotifier). No detection, embedding, or template work inside it.
- **Services depend on repository/service interfaces, not concrete classes.** New repos/services get a matching `I*` interface in `interfaces/`. Wire concrete classes via FastAPI `Depends()` or constructor injection.
- **Errors never surface to end users.** Handlers wrap calls in try/except, log via `loguru`, and stay silent on failure (admin group gets notified for unknowns, not for crashes).
- **Soft delete only.** Set `is_active = False`; never hard-delete knowledge rows.
- **All DB and HTTP I/O is async.** SQLAlchemy 2.0 async + asyncpg + httpx.

## Multilingual model (load-bearing)

Every `knowledge_base` row stores question + answer in 4 variants: `uz` (Latin), `uz_cyr` (Cyrillic), `ru`, `en`. `LanguageDetector` must distinguish Uzbek-Latin from Uzbek-Cyrillic from Russian — Cyrillic Uzbek is detected by presence of `ЎўҚқҒғҲҳ`; Latin Uzbek by markers like `sh`, `ch`, `o'`, `g'`. Templates (`response_templates.py`) must include all 4 languages; `get_template` falls back to English if a language is missing.

When adding a new template key or KB field, update **all four** language variants in the same change.

## Knowledge retrieval specifics

- `knowledge_base.question_embedding` is `vector(1536)` (OpenAI `text-embedding-3-small`). HNSW index with `vector_cosine_ops`, `m=16`, `ef_construction=64`.
- Similarity gate is `SIMILARITY_THRESHOLD` (default 0.82) — below threshold = treat as unknown, do not reply.
- `EmbeddingService` is swappable via `IEmbeddingService` (OpenAI vs local SentenceTransformer). Code must not import a concrete embedder.

## Learning flow (admin reply → KB write)

`pending_questions` rows are created when the bot can't answer. The admin group message ID is mapped in Redis at `pending:msg:{group_msg_id} → pending_uuid` (TTL 7d, mirrors DB `expires_at`). When an admin replies in the configured `ADMIN_GROUP_ID`:

1. `admin_reply_handler` reads `reply_to_message_id`, looks up the pending UUID via Redis.
2. `LearningService.learn_from_admin_reply` translates+embeds, inserts into `knowledge_base` with `source='admin_taught'`, marks the pending row `answered`.
3. The same question hitting the bot afterward is answered without admin involvement.

The Redis-DB pairing is the contract — when changing pending storage, update both sides together.

## Redis key conventions

All keys use prefixes (cluster-friendly):

- `session:{user_id}` — JSON `{lang, is_introduced, last_intent, state}`, TTL 24h
- `pending:msg:{group_msg_id}` — pending UUID string, TTL 7d
- `ratelimit:{user_id}` — counter, TTL 60s, cap from `MAX_MESSAGES_PER_MINUTE`
- `embed:{text_hash}` — cached embedding JSON, TTL 1h
- `bot:status`, `group:sync:{group_id}` — manual TTL

Use these exact prefixes when adding new keys; don't invent flat names.

## External APIs

`external_api_configs` is a runtime-configurable table — admins add tracking/pricing endpoints via the FastAPI panel rather than code. `auth_value` is encrypted at rest (Fernet). `trigger_keywords` (JSONB) drives intent routing: if a user message hits a keyword, `ExternalAPIService` calls the configured endpoint instead of the KB. Don't hardcode external endpoints in code; add them as DB rows.

## Env vars (from spec section 13)

Required: `DATABASE_URL` (asyncpg DSN), `REDIS_URL`, `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_PHONE_NUMBER`, `ADMIN_GROUP_ID`, `SECRET_KEY`, `OPENAI_API_KEY` (if `EMBEDDING_PROVIDER=openai`), `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND`. Loaded via Pydantic `BaseSettings` in `app/core/config.py`, accessed through `get_settings()` (lru_cached).

`.env`, `*.session` (Pyrogram), `__pycache__` must be gitignored. Telegram session files and API keys never enter the repo.

## When scaffolding new code

- Mirror Section 4 of the spec exactly for paths and filenames.
- Add Alembic migration for every schema change; never modify production DB by hand.
- Put templates/strings in `response_templates.py`, not inline in services.
- New media types: subclass `BaseMediaProcessor` and register in `MediaRouter` — don't add `if mime == ...` branches elsewhere.
- New languages: add a `Language` enum value, extend detector, extend all template dicts, add KB columns + migration.

## Reference

Full spec: `mandarin_cargo_ai_architecture.md`. Section 4 = directory tree, Section 5 = DB schema (DDL), Section 6 = per-file responsibilities with skeleton code, Section 12 = Redis keys, Section 13 = env vars, Section 14 = phased build plan.
