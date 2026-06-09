"""Unified embedding provider: OpenAI, Gemini, or local fallback."""

from __future__ import annotations

import time

import httpx
from langchain_openai import OpenAIEmbeddings

from app.core.config import Settings, get_settings
from app.core.logging_config import get_logger
from app.services.local_embeddings import LocalHashEmbeddings

logger = get_logger(__name__)


class GeminiEmbeddings:
    """Google AI Studio Gemini embeddings compatible with the local FAISS store."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-embedding-001",
        dimensions: int = 1536,
        batch_size: int = 75,
        timeout_seconds: float = 30.0,
        retries: int = 2,
    ):
        self.api_key = api_key
        self.model = model
        self.dimensions = dimensions
        self.batch_size = max(1, min(int(batch_size or 75), 100))
        self.retries = max(0, int(retries or 0))
        self._base_url = (
            "https://generativelanguage.googleapis.com/v1beta/"
            f"models/{self.model}:embedContent"
        )
        self._batch_url = (
            "https://generativelanguage.googleapis.com/v1beta/"
            f"models/{self.model}:batchEmbedContents"
        )
        self._client = httpx.Client(timeout=float(timeout_seconds or 30.0))

    def _post_with_retry(self, url: str, payload: dict) -> dict:
        last_error: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                response = self._client.post(
                    url,
                    params={"key": self.api_key},
                    json=payload,
                )
                response.raise_for_status()
                return response.json()
            except Exception as exc:
                last_error = exc
                if attempt >= self.retries:
                    break
                time.sleep(min(0.25 * (2 ** attempt), 2.0))
        raise last_error or RuntimeError("Gemini embedding request failed")

    def _embed_one(self, text: str, task_type: str) -> list[float]:
        payload = {
            "content": {"parts": [{"text": text or " "}]},
            "taskType": task_type,
            "outputDimensionality": self.dimensions,
        }
        started = time.perf_counter()
        data = self._post_with_retry(self._base_url, payload)
        logger.info(
            "gemini_embedding_request_complete",
            mode="single",
            count=1,
            elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        values = data.get("embedding", {}).get("values", [])
        if not values:
            raise ValueError("Gemini embedding response did not include embedding values")
        return [float(value) for value in values]

    def _embed_batch(self, texts: list[str], task_type: str) -> list[list[float]]:
        requests = [
            {
                "model": f"models/{self.model}",
                "content": {"parts": [{"text": text or " "}]},
                "taskType": task_type,
                "outputDimensionality": self.dimensions,
            }
            for text in texts
        ]
        started = time.perf_counter()
        data = self._post_with_retry(self._batch_url, {"requests": requests})
        embeddings = data.get("embeddings", [])
        logger.info(
            "gemini_embedding_request_complete",
            mode="batch",
            count=len(texts),
            elapsed_ms=round((time.perf_counter() - started) * 1000, 2),
        )
        if len(embeddings) != len(texts):
            raise ValueError("Gemini batch embedding response count did not match request count")
        vectors: list[list[float]] = []
        for embedding in embeddings:
            values = embedding.get("values", [])
            if not values:
                raise ValueError("Gemini batch embedding response did not include embedding values")
            vectors.append([float(value) for value in values])
        return vectors

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.batch_size):
            vectors.extend(self._embed_batch(texts[start:start + self.batch_size], "RETRIEVAL_DOCUMENT"))
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text, "RETRIEVAL_QUERY")


class EmbeddingService:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self._provider = self._build_provider()

    def _build_provider(self):
        provider = (getattr(self.settings, "embedding_provider", None) or "auto").lower()

        if provider == "local":
            logger.info("embedding_provider", mode="local")
            return LocalHashEmbeddings(dimensions=self.settings.local_embedding_dimensions)

        if provider == "gemini":
            if not self.settings.gemini_api_key:
                logger.warning("embedding_provider_gemini_missing_key_fallback", fallback="local")
                return LocalHashEmbeddings(dimensions=self.settings.local_embedding_dimensions)
            logger.info("embedding_provider", mode="gemini", model=self.settings.embedding_model)
            return GeminiEmbeddings(
                api_key=self.settings.gemini_api_key,
                model=self.settings.embedding_model or "gemini-embedding-001",
                dimensions=self.settings.embedding_dimensions,
                batch_size=self.settings.gemini_embedding_batch_size,
                timeout_seconds=self.settings.gemini_embedding_timeout_seconds,
                retries=self.settings.gemini_embedding_retries,
            )

        if provider == "openai":
            return OpenAIEmbeddings(
                model=self.settings.embedding_model,
                openai_api_key=self.settings.openai_api_key or None,
            )

        # auto: OpenAI if key present, Gemini if key present/model requested, else local
        model_name = (self.settings.embedding_model or "").lower()
        if model_name.startswith("gemini") and self.settings.gemini_api_key:
            logger.info("embedding_provider", mode="gemini_auto_model", model=self.settings.embedding_model)
            return GeminiEmbeddings(
                api_key=self.settings.gemini_api_key,
                model=self.settings.embedding_model,
                dimensions=self.settings.embedding_dimensions,
                batch_size=self.settings.gemini_embedding_batch_size,
                timeout_seconds=self.settings.gemini_embedding_timeout_seconds,
                retries=self.settings.gemini_embedding_retries,
            )

        if self.settings.openai_api_key:
            logger.info("embedding_provider", mode="openai")
            return OpenAIEmbeddings(
                model=self.settings.embedding_model,
                openai_api_key=self.settings.openai_api_key,
            )

        if self.settings.gemini_api_key:
            logger.info("embedding_provider", mode="gemini_auto", model="gemini-embedding-001")
            return GeminiEmbeddings(
                api_key=self.settings.gemini_api_key,
                model="gemini-embedding-001",
                dimensions=self.settings.embedding_dimensions,
                batch_size=self.settings.gemini_embedding_batch_size,
                timeout_seconds=self.settings.gemini_embedding_timeout_seconds,
                retries=self.settings.gemini_embedding_retries,
            )

        logger.info("embedding_provider", mode="local_no_key")
        return LocalHashEmbeddings(dimensions=self.settings.local_embedding_dimensions)

    @property
    def dimensions(self) -> int:
        if isinstance(self._provider, LocalHashEmbeddings):
            return self._provider.dimensions
        if isinstance(self._provider, GeminiEmbeddings):
            return self._provider.dimensions
        return self.settings.embedding_dimensions

    def _fallback_provider(self):
        if not isinstance(self._provider, GeminiEmbeddings) and self.settings.gemini_api_key:
            logger.warning("embedding_fallback", fallback="gemini")
            return GeminiEmbeddings(
                api_key=self.settings.gemini_api_key,
                model="gemini-embedding-001",
                dimensions=self.settings.embedding_dimensions,
                batch_size=self.settings.gemini_embedding_batch_size,
                timeout_seconds=self.settings.gemini_embedding_timeout_seconds,
                retries=self.settings.gemini_embedding_retries,
            )
        logger.warning("embedding_fallback", fallback="local")
        return LocalHashEmbeddings(dimensions=self.settings.embedding_dimensions)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        try:
            return self._provider.embed_documents(texts)
        except Exception as exc:
            if "insufficient_quota" in str(exc).lower() or "rate limit" in str(exc).lower():
                logger.warning("openai_embedding_quota_fallback", error=str(exc))
                self._provider = self._fallback_provider()
                return self._provider.embed_documents(texts)
            if isinstance(self._provider, GeminiEmbeddings):
                logger.warning("gemini_embedding_fallback", error=str(exc))
                self._provider = LocalHashEmbeddings(
                    dimensions=self.settings.embedding_dimensions
                )
                return self._provider.embed_documents(texts)
            raise

    def embed_query(self, text: str) -> list[float]:
        try:
            return self._provider.embed_query(text)
        except Exception as exc:
            if "insufficient_quota" in str(exc).lower() or "rate limit" in str(exc).lower():
                logger.warning("openai_embedding_quota_fallback", error=str(exc))
                self._provider = self._fallback_provider()
                return self._provider.embed_query(text)
            if isinstance(self._provider, GeminiEmbeddings):
                logger.warning("gemini_embedding_fallback", error=str(exc))
                self._provider = LocalHashEmbeddings(
                    dimensions=self.settings.embedding_dimensions
                )
                return self._provider.embed_query(text)
            raise


_embedding_service: EmbeddingService | None = None


def get_embedding_service() -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
