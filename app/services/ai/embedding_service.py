"""Pluggable embedding providers — OpenAI / Gemini / Kimi (Moonshot) / Local.

Switch via `EMBEDDING_PROVIDER` env. Each provider implements `IEmbeddingService`.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
from typing import TYPE_CHECKING

import httpx

from app.core.config import get_settings
from app.core.exceptions import EmbeddingError
from app.core.logging import logger
from app.core.redis_client import embed_cache_key, get_redis
from app.services.ai.context_resolver import _redact
from app.services.ai.interfaces.i_embedding_service import IEmbeddingService

if TYPE_CHECKING:
    pass


def _hash_text(text: str, model: str) -> str:
    return hashlib.sha256(f"{model}::{text}".encode()).hexdigest()


class _CachedEmbeddingMixin:
    """Adds Redis caching around any IEmbeddingService.embed implementation."""

    model_id: str
    _ttl: int

    async def _cached_embed(self, text: str, compute_fn) -> list[float]:
        redis = get_redis()
        key = embed_cache_key(_hash_text(text, self.model_id))
        try:
            cached = await redis.get(key)
            if cached:
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Embedding cache read failed: {e}")
        vector = await compute_fn(text)
        try:
            await redis.set(key, json.dumps(vector), ex=self._ttl)
        except Exception as e:
            logger.warning(f"Embedding cache write failed: {e}")
        return vector

    async def _cached_embed_batch(self, texts: list[str], compute_missing) -> list[list[float]]:
        """Batch embed with per-text Redis caching: only cache-misses hit the
        provider, so re-seeding/importing overlapping content doesn't re-bill."""
        redis = get_redis()
        keys = [embed_cache_key(_hash_text(t, self.model_id)) for t in texts]
        results: list[list[float] | None] = [None] * len(texts)
        try:
            cached = await redis.mget(keys)
        except Exception as e:
            logger.warning(f"Embedding batch cache read failed: {e}")
            cached = [None] * len(texts)
        missing_idx: list[int] = []
        missing_texts: list[str] = []
        for i, cv in enumerate(cached or [None] * len(texts)):
            if cv:
                try:
                    results[i] = json.loads(cv)
                    continue
                except Exception:
                    pass
            missing_idx.append(i)
            missing_texts.append(texts[i])
        if missing_texts:
            computed = await compute_missing(missing_texts)
            for j, i in enumerate(missing_idx):
                results[i] = computed[j]
                try:
                    await redis.set(keys[i], json.dumps(computed[j]), ex=self._ttl)
                except Exception as e:
                    logger.warning(f"Embedding batch cache write failed: {e}")
        return [v for v in results if v is not None]


def _pad_or_truncate(vec: list[float], target_dim: int) -> list[float]:
    """Match the DB column width. Truncates if larger, zero-pads if smaller."""
    if len(vec) == target_dim:
        return vec
    if len(vec) > target_dim:
        return vec[:target_dim]
    return list(vec) + [0.0] * (target_dim - len(vec))


# ---------- OpenAI (and OpenAI-compatible base_url) ----------

class _OpenAICompatibleService(IEmbeddingService, _CachedEmbeddingMixin):
    """Generic OpenAI-compatible embedding caller. Subclasses pick key + base_url."""

    api_key_attr: str = "OPENAI_API_KEY"
    base_url_attr: str | None = "OPENAI_BASE_URL"
    model_attr: str = "EMBEDDING_MODEL"
    label: str = "openai"

    def __init__(self) -> None:
        settings = get_settings()
        self._client = None
        self.model_id = getattr(settings, self.model_attr) or "text-embedding-3-small"
        self._dim = settings.EMBEDDING_DIMENSION
        self._ttl = settings.EMBED_CACHE_TTL

    @property
    def dimension(self) -> int:
        return self._dim

    def _ensure_client(self):
        if self._client is None:
            from openai import AsyncOpenAI

            settings = get_settings()
            api_key = getattr(settings, self.api_key_attr) or ""
            if not api_key:
                raise EmbeddingError(f"{self.api_key_attr} not configured")
            kwargs: dict = {"api_key": api_key, "timeout": 15.0, "max_retries": 2}
            if self.base_url_attr:
                base = getattr(settings, self.base_url_attr) or ""
                if base:
                    kwargs["base_url"] = base
            self._client = AsyncOpenAI(**kwargs)
        return self._client

    async def embed(self, text: str) -> list[float]:
        text = (text or "").strip()
        if not text:
            raise EmbeddingError("Cannot embed empty text")
        return await self._cached_embed(text, self._compute_one)

    async def _compute_one(self, text: str) -> list[float]:
        client = self._ensure_client()
        try:
            resp = await client.embeddings.create(model=self.model_id, input=text)
            vec = list(resp.data[0].embedding)
        except Exception as e:
            logger.error(f"{self.label} embedding failed: {e}")
            raise EmbeddingError(f"{self.label} embedding failed: {e}") from e
        return _pad_or_truncate(vec, self._dim)

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        clean = [(t or "").strip() for t in texts]
        if not all(clean):
            raise EmbeddingError("Cannot batch-embed empty text")
        return await self._cached_embed_batch(clean, self._compute_batch)

    async def _compute_batch(self, texts: list[str]) -> list[list[float]]:
        client = self._ensure_client()
        try:
            resp = await client.embeddings.create(model=self.model_id, input=texts)
            return [_pad_or_truncate(list(d.embedding), self._dim) for d in resp.data]
        except Exception as e:
            logger.error(f"{self.label} batch embedding failed: {e}")
            raise EmbeddingError(f"{self.label} batch embedding failed") from e


class OpenAIEmbeddingService(_OpenAICompatibleService):
    api_key_attr = "OPENAI_API_KEY"
    base_url_attr = "OPENAI_BASE_URL"
    model_attr = "EMBEDDING_MODEL"
    label = "openai"


class KimiEmbeddingService(_OpenAICompatibleService):
    """Moonshot AI (Kimi). OpenAI-compatible at a custom base URL.

    Note: as of this writing, Moonshot focuses on chat completion. If their
    embedding endpoint is unavailable, you'll get a 4xx — switch provider then.
    """

    api_key_attr = "KIMI_API_KEY"
    base_url_attr = "KIMI_BASE_URL"
    model_attr = "KIMI_EMBEDDING_MODEL"
    label = "kimi"


# ---------- Gemini (Google AI Studio REST) ----------

class GeminiEmbeddingService(IEmbeddingService, _CachedEmbeddingMixin):
    """Google Gemini embeddings via REST. `gemini-embedding-001` supports
    outputDimensionality, so we ask for exactly EMBEDDING_DIMENSION dims."""

    BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self) -> None:
        settings = get_settings()
        self.model_id = settings.GEMINI_EMBEDDING_MODEL
        self._dim = settings.EMBEDDING_DIMENSION
        self._ttl = settings.EMBED_CACHE_TTL

    @property
    def dimension(self) -> int:
        return self._dim

    def _api_key(self) -> str:
        key = get_settings().GEMINI_API_KEY
        if not key:
            raise EmbeddingError("GEMINI_API_KEY not configured")
        return key

    async def embed(self, text: str) -> list[float]:
        text = (text or "").strip()
        if not text:
            raise EmbeddingError("Cannot embed empty text")
        return await self._cached_embed(text, self._compute_one)

    async def _compute_one(self, text: str) -> list[float]:
        url = f"{self.BASE}/{self.model_id}:embedContent"
        payload = {
            "content": {"parts": [{"text": text}]},
            "outputDimensionality": self._dim,
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as cli:
                resp = await cli.post(
                    url, params={"key": self._api_key()}, json=payload
                )
                if resp.status_code >= 400:
                    raise EmbeddingError(
                        f"gemini embedding HTTP {resp.status_code}: {resp.text[:300]}"
                    )
                data = resp.json()
        except httpx.HTTPError as e:
            logger.error(f"gemini embedding HTTP error: {_redact(str(e))}")
            raise EmbeddingError("gemini embedding HTTP error") from e

        values = (data.get("embedding") or {}).get("values")
        if not values:
            raise EmbeddingError(f"gemini embedding empty response: {data}")
        return _pad_or_truncate(list(values), self._dim)

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        clean = [(t or "").strip() for t in texts]
        if not all(clean):
            raise EmbeddingError("Cannot batch-embed empty text")
        return await self._cached_embed_batch(clean, self._compute_batch)

    async def _compute_batch(self, texts: list[str]) -> list[list[float]]:
        clean = texts
        url = f"{self.BASE}/{self.model_id}:batchEmbedContents"
        payload = {
            "requests": [
                {
                    "model": f"models/{self.model_id}",
                    "content": {"parts": [{"text": t}]},
                    "outputDimensionality": self._dim,
                }
                for t in clean
            ]
        }
        try:
            async with httpx.AsyncClient(timeout=60.0) as cli:
                resp = await cli.post(
                    url, params={"key": self._api_key()}, json=payload
                )
                if resp.status_code >= 400:
                    raise EmbeddingError(
                        f"gemini batch embedding HTTP {resp.status_code}: {resp.text[:300]}"
                    )
                data = resp.json()
        except httpx.HTTPError as e:
            logger.error(f"gemini batch embedding HTTP error: {_redact(str(e))}")
            raise EmbeddingError("gemini batch embedding HTTP error") from e

        embeddings = data.get("embeddings") or []
        out: list[list[float]] = []
        for item in embeddings:
            values = item.get("values") or []
            out.append(_pad_or_truncate(list(values), self._dim))
        if len(out) != len(clean):
            raise EmbeddingError(
                f"gemini batch size mismatch: got {len(out)}, expected {len(clean)}"
            )
        return out


# ---------- Ollama (local REST — http://localhost:11434) ----------

class OllamaEmbeddingService(IEmbeddingService, _CachedEmbeddingMixin):
    """Local Ollama embeddings via REST (`POST /api/embeddings`).

    Pads/truncates to EMBEDDING_DIMENSION since Ollama models often return
    768 (nomic-embed-text) or 1024 (mxbai-embed-large) dims.
    """

    def __init__(self) -> None:
        s = get_settings()
        self.model_id = s.OLLAMA_EMBEDDING_MODEL
        self._base = s.OLLAMA_BASE_URL.rstrip("/")
        self._dim = s.EMBEDDING_DIMENSION
        self._ttl = s.EMBED_CACHE_TTL

    @property
    def dimension(self) -> int:
        return self._dim

    async def embed(self, text: str) -> list[float]:
        text = (text or "").strip()
        if not text:
            raise EmbeddingError("Cannot embed empty text")
        return await self._cached_embed(text, self._compute_one)

    async def _compute_one(self, text: str) -> list[float]:
        url = f"{self._base}/api/embeddings"
        payload = {"model": self.model_id, "prompt": text}
        try:
            async with httpx.AsyncClient(timeout=60.0) as cli:
                resp = await cli.post(url, json=payload)
                if resp.status_code >= 400:
                    raise EmbeddingError(
                        f"ollama embedding HTTP {resp.status_code}: {resp.text[:300]}"
                    )
                data = resp.json()
        except httpx.HTTPError as e:
            logger.error(f"ollama embedding HTTP error: {e}")
            raise EmbeddingError(f"ollama embedding HTTP error: {e}") from e

        vec = data.get("embedding") or []
        if not vec:
            raise EmbeddingError(f"ollama embedding empty response: {data}")
        return _pad_or_truncate(list(vec), self._dim)

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        clean = [(t or "").strip() for t in texts]
        if not all(clean):
            raise EmbeddingError("Cannot batch-embed empty text")
        # Ollama's REST API has no batch endpoint — fan out sequentially.
        return [await self._compute_one(t) for t in clean]


# ---------- Local sentence-transformers ----------

class LocalEmbeddingService(IEmbeddingService, _CachedEmbeddingMixin):
    """SentenceTransformer fallback. Loads lazily. Pads to EMBEDDING_DIMENSION."""

    def __init__(self) -> None:
        settings = get_settings()
        self.model_id = settings.LOCAL_EMBEDDING_MODEL
        self._ttl = settings.EMBED_CACHE_TTL
        self._dim = settings.EMBEDDING_DIMENSION
        self._model = None
        self._lock = asyncio.Lock()

    @property
    def dimension(self) -> int:
        return self._dim

    async def _ensure_loaded(self):
        if self._model is None:
            async with self._lock:
                if self._model is None:
                    try:
                        from sentence_transformers import SentenceTransformer

                        loop = asyncio.get_running_loop()
                        self._model = await loop.run_in_executor(
                            None, SentenceTransformer, self.model_id
                        )
                    except Exception as e:
                        raise EmbeddingError(
                            f"Failed loading local embedding model: {e}"
                        ) from e
        return self._model

    async def embed(self, text: str) -> list[float]:
        text = (text or "").strip()
        if not text:
            raise EmbeddingError("Cannot embed empty text")
        return await self._cached_embed(text, self._compute_one)

    async def _compute_one(self, text: str) -> list[float]:
        model = await self._ensure_loaded()
        loop = asyncio.get_running_loop()
        vec = await loop.run_in_executor(None, lambda: model.encode(text).tolist())
        return _pad_or_truncate(list(vec), self._dim)

    async def embed_batch(self, texts: list[str]) -> list[list[float]]:
        model = await self._ensure_loaded()
        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(
            None, lambda: model.encode(texts, batch_size=32).tolist()
        )
        return [_pad_or_truncate(list(v), self._dim) for v in result]


# ---------- Factory ----------

def build_embedding_service() -> IEmbeddingService:
    settings = get_settings()
    provider = settings.EMBEDDING_PROVIDER
    if provider == "openai":
        return OpenAIEmbeddingService()
    if provider == "gemini":
        return GeminiEmbeddingService()
    if provider == "kimi":
        return KimiEmbeddingService()
    if provider == "ollama":
        return OllamaEmbeddingService()
    if provider == "local":
        return LocalEmbeddingService()
    raise EmbeddingError(f"Unknown EMBEDDING_PROVIDER={provider!r}")
