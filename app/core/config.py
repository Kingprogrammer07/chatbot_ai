"""Centralized settings loaded from .env via Pydantic."""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # App
    APP_NAME: str = "Mandarin Cargo AI"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = Field(..., min_length=32)  # >=32 bytes for HS256 JWT signing
    FERNET_KEY: str = ""

    # PostgreSQL
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # Redis
    REDIS_URL: str

    # Telegram
    TELEGRAM_API_ID: int
    TELEGRAM_API_HASH: str
    TELEGRAM_SESSION_NAME: str = "mandarin_cargo"
    TELEGRAM_PHONE_NUMBER: str
    ADMIN_GROUP_ID: int

    # Embedding
    EMBEDDING_PROVIDER: Literal["openai", "gemini", "kimi", "ollama", "local"] = "openai"
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSION: int = 1536
    SIMILARITY_THRESHOLD: float = 0.82
    # HNSW candidate list size for similarity search. Higher = better recall,
    # slightly more CPU. The Postgres default (40) silently drops recall as the
    # KB grows; scope this per-query via SET LOCAL in find_similar.
    SIMILARITY_EF_SEARCH: int = 100

    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = ""  # leave empty for default api.openai.com

    # Gemini (Google AI Studio)
    GEMINI_API_KEY: str = ""
    GEMINI_EMBEDDING_MODEL: str = "gemini-embedding-001"  # supports outputDimensionality
    GEMINI_CHAT_MODEL: str = "gemini-2.5-pro"  # top quality for query rewriting

    # Conversation context
    CONTEXT_HISTORY_TURNS: int = 6
    CONTEXT_REWRITE_ENABLED: bool = True
    CONTEXT_RESOLVER_PROVIDER: Literal["gemini", "ollama", "openai"] = "gemini"

    # Multilingual learning — translate admin-taught Q/A into all 4 languages so
    # the same question in any language matches. Falls back to original-only when
    # disabled or the selected provider has no API key.
    TRANSLATION_ENABLED: bool = True
    TRANSLATION_PROVIDER: Literal["gemini", "ollama", "openai"] = "gemini"

    # Ollama (local LLM — http://localhost:11434)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"
    OLLAMA_CHAT_MODEL: str = "qwen2.5:7b"

    # Kimi (Moonshot AI — OpenAI-compatible)
    KIMI_API_KEY: str = ""
    KIMI_BASE_URL: str = "https://api.moonshot.ai/v1"
    KIMI_EMBEDDING_MODEL: str = "moonshot-v1-8k"

    # Local sentence-transformers fallback
    LOCAL_EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    # Celery
    CELERY_BROKER_URL: str
    CELERY_RESULT_BACKEND: str

    # TTLs
    REDIS_SESSION_TTL: int = 86400
    PENDING_QUESTION_TTL: int = 604800
    EMBED_CACHE_TTL: int = 3600
    MAX_MESSAGES_PER_MINUTE: int = 10

    # Anti-ban / outbound send throttling (SendGuard)
    SEND_RATE_PER_SEC: float = 1.0        # global cap: ~1 send/sec account-wide
    SEND_MAX_RETRIES: int = 3             # attempts before giving up on a send
    SEND_MAX_FLOODWAIT: int = 300         # drop a send if Telegram demands > this many seconds
    SEND_PAUSE_SECONDS: int = 1800        # circuit-breaker cooldown after a PeerFlood
    SEND_TYPING_ACTION: bool = True       # show "typing…" + human delay before replying
    SEND_TYPING_BASE_DELAY: float = 0.8   # minimum pre-reply delay (seconds)
    SEND_TYPING_MAX_DELAY: float = 4.0    # cap on the length-scaled delay (seconds)
    SEND_TYPING_JITTER: float = 0.6       # extra random 0..N seconds so timing isn't robotic

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"
    LOG_JSON: bool = False

    # API
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440
    CORS_ORIGINS: str = "*"

    # Admin panel login (used by /api/v1/auth/login + /admin SPA)
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
