# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

import logging
import time
from dataclasses import dataclass

import requests
from django.conf import settings

from .exceptions import AllKeysExhaustedError, ProviderRequestError
from .key_pool import KeyPool, get_groq_pool, get_pool, key_fingerprint

logger = logging.getLogger(__name__)


class _RetryableError(Exception):
    """Internal signal: this key failed in a way another key might not."""

    def __init__(self, message, cooldown_seconds):
        super().__init__(message)
        self.cooldown_seconds = cooldown_seconds


@dataclass(frozen=True)
class ProviderConfig:
    """Everything a provider-specific client needs, read once from settings."""

    display_name: str
    base_url: str
    default_model: str
    connect_timeout: float
    request_timeout: float
    total_timeout: float
    key_cooldown: float
    key_cooldown_auth_failure: float


class ChatCompletionClient:
    """Round-robin client for an OpenAI-compatible `/chat/completions` API.

    Rotates across a `KeyPool`, retrying on network errors, auth failures,
    rate limits, and 5xxs (cooling the offending key down), all within a
    wall-clock budget (`config.total_timeout`) so a caller always gets a
    definite answer well before an upstream reverse proxy's own timeout.
    """

    def __init__(self, config: ProviderConfig, pool: KeyPool):
        self._config = config
        self._pool = pool

    def chat_completion(self, messages, model=None, **kwargs) -> dict:
        """Run a chat completion, returning the provider's raw JSON response."""
        result, _fingerprint = self.chat_completion_with_key(messages, model=model, **kwargs)
        return result

    def chat_completion_with_key(self, messages, model=None, **kwargs):
        """Same as `chat_completion`, but also returns the fingerprint of
        the key that served the request — useful for verifying rotation
        and for per-key observability. Returns `(response_json, fingerprint)`.
        """
        cfg = self._config
        payload = {
            "model": model or cfg.default_model,
            "messages": messages,
            **kwargs,
        }
        deadline = time.monotonic() + cfg.total_timeout

        last_error = None
        for key in self._pool.candidates():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                logger.warning(
                    "%s request budget (%ss) exhausted before trying key %s; "
                    "aborting instead of risking an upstream timeout.",
                    cfg.display_name, cfg.total_timeout, key_fingerprint(key),
                )
                break

            read_timeout = min(remaining, cfg.request_timeout)
            try:
                result = self._post(key, payload, read_timeout)
            except _RetryableError as exc:
                self._pool.mark_failed(key, exc.cooldown_seconds)
                last_error = exc
                logger.warning(
                    "%s call failed on key %s (%s); rotating to next key.",
                    cfg.display_name, key_fingerprint(key), exc,
                )
                continue

            self._pool.mark_success(key)
            served_model = payload["model"]
            logger.info(
                "%s served the request (model=%s, key=%s).",
                cfg.display_name, served_model, key_fingerprint(key),
            )
            return result, key_fingerprint(key)

        raise AllKeysExhaustedError(
            f"All configured {cfg.display_name} API keys failed for this request."
        ) from last_error

    def _post(self, key: str, payload: dict, read_timeout: float) -> dict:
        cfg = self._config
        url = f"{cfg.base_url.rstrip('/')}/chat/completions"
        try:
            response = requests.post(
                url,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                json=payload,
                timeout=(cfg.connect_timeout, read_timeout),
            )
        except requests.RequestException as exc:
            raise _RetryableError(
                f"network error: {exc}", cfg.key_cooldown
            ) from exc

        if response.status_code in (401, 403):
            raise _RetryableError(
                f"authentication failed ({response.status_code})",
                cfg.key_cooldown_auth_failure,
            )
        if response.status_code == 429:
            raise _RetryableError(
                "rate limited (429)", cfg.key_cooldown
            )
        if response.status_code >= 500:
            raise _RetryableError(
                f"upstream server error ({response.status_code})",
                cfg.key_cooldown,
            )
        if not response.ok:
            raise ProviderRequestError(
                f"{cfg.display_name} returned {response.status_code}: {response.text[:500]}"
            )

        return response.json()


def _nim_config() -> ProviderConfig:
    return ProviderConfig(
        display_name="NVIDIA NIM",
        base_url=settings.NVIDIA_NIM_BASE_URL,
        default_model=settings.NVIDIA_NIM_DEFAULT_MODEL,
        connect_timeout=settings.NVIDIA_NIM_CONNECT_TIMEOUT_SECONDS,
        request_timeout=settings.NVIDIA_NIM_REQUEST_TIMEOUT_SECONDS,
        total_timeout=settings.NVIDIA_NIM_TOTAL_TIMEOUT_SECONDS,
        key_cooldown=settings.NVIDIA_NIM_KEY_COOLDOWN_SECONDS,
        key_cooldown_auth_failure=settings.NVIDIA_NIM_KEY_COOLDOWN_SECONDS_AUTH_FAILURE,
    )


def _groq_config() -> ProviderConfig:
    return ProviderConfig(
        display_name="Groq",
        base_url=settings.GROQ_BASE_URL,
        default_model=settings.GROQ_DEFAULT_MODEL,
        connect_timeout=settings.GROQ_CONNECT_TIMEOUT_SECONDS,
        request_timeout=settings.GROQ_REQUEST_TIMEOUT_SECONDS,
        total_timeout=settings.GROQ_TOTAL_TIMEOUT_SECONDS,
        key_cooldown=settings.GROQ_KEY_COOLDOWN_SECONDS,
        key_cooldown_auth_failure=settings.GROQ_KEY_COOLDOWN_SECONDS_AUTH_FAILURE,
    )


class NimClient(ChatCompletionClient):
    """Round-robin client for NVIDIA NIM chat completions."""

    def __init__(self, pool=None):
        super().__init__(_nim_config(), pool or get_pool())


class GroqClient(ChatCompletionClient):
    """Round-robin client for Groq chat completions (OpenAI-compatible API).

    Used as a fallback provider when every NVIDIA NIM key is unconfigured or
    exhausted — see `ai_gateway.services.generate_completion`.
    """

    def __init__(self, pool=None):
        super().__init__(_groq_config(), pool or get_groq_pool())


class EmbeddingClient:
    """Round-robin client for an OpenAI-compatible `/embeddings` API.

    Reuses the same `KeyPool` retry + cooldown pattern as `ChatCompletionClient`.
    Supports NVIDIA NIM's asymmetric `input_type` parameter (`passage` / `query`)
    when calling NIM embedding models such as `nvidia/nv-embedqa-e5-v5`.
    """

    def __init__(self, config: ProviderConfig | None = None, pool: KeyPool | None = None):
        self._config = config or ProviderConfig(
            display_name="Embeddings",
            base_url=settings.RAG_EMBEDDING_BASE_URL,
            default_model=settings.RAG_EMBEDDING_MODEL,
            connect_timeout=settings.NVIDIA_NIM_CONNECT_TIMEOUT_SECONDS,
            request_timeout=settings.NVIDIA_NIM_REQUEST_TIMEOUT_SECONDS,
            total_timeout=settings.NVIDIA_NIM_TOTAL_TIMEOUT_SECONDS,
            key_cooldown=settings.NVIDIA_NIM_KEY_COOLDOWN_SECONDS,
            key_cooldown_auth_failure=settings.NVIDIA_NIM_KEY_COOLDOWN_SECONDS_AUTH_FAILURE,
        )
        self._pool = pool or KeyPool(settings.RAG_EMBEDDING_API_KEYS)

    def create_embeddings(
        self,
        texts: list[str],
        *,
        model: str | None = None,
        input_type: str = "passage",
    ) -> list[list[float]]:
        if not texts:
            return []

        cfg = self._config
        resolved_model = model or cfg.default_model
        payload = {
            "model": resolved_model,
            "input": texts,
        }
        # NVIDIA NIM E5/BGE embedding models expect `input_type` ("passage" or "query")
        if "nvidia/" in resolved_model or "integrate.api.nvidia.com" in cfg.base_url:
            payload["input_type"] = input_type
            payload["truncate"] = "END"

        deadline = time.monotonic() + cfg.total_timeout
        last_error = None
        for key in self._pool.candidates():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            read_timeout = min(remaining, cfg.request_timeout)
            try:
                result = self._post(key, payload, read_timeout)
            except _RetryableError as exc:
                self._pool.mark_failed(key, exc.cooldown_seconds)
                last_error = exc
                logger.warning(
                    "%s embedding call failed on key %s (%s); rotating.",
                    cfg.display_name, key_fingerprint(key), exc,
                )
                continue

            self._pool.mark_success(key)
            data = sorted(result.get("data", []), key=lambda item: item.get("index", 0))
            return [item["embedding"] for item in data]

        raise AllKeysExhaustedError(
            f"All configured {cfg.display_name} API keys failed for this embedding request."
        ) from last_error

    def _post(self, key: str, payload: dict, read_timeout: float) -> dict:
        cfg = self._config
        url = f"{cfg.base_url.rstrip('/')}/embeddings"
        try:
            response = requests.post(
                url,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                json=payload,
                timeout=(cfg.connect_timeout, read_timeout),
            )
        except requests.RequestException as exc:
            raise _RetryableError(f"network error: {exc}", cfg.key_cooldown) from exc

        if response.status_code in (401, 403):
            raise _RetryableError(
                f"authentication failed ({response.status_code})",
                cfg.key_cooldown_auth_failure,
            )
        if response.status_code == 429:
            raise _RetryableError("rate limited (429)", cfg.key_cooldown)
        if response.status_code >= 500:
            raise _RetryableError(
                f"upstream server error ({response.status_code})",
                cfg.key_cooldown,
            )
        if not response.ok:
            raise ProviderRequestError(
                f"{cfg.display_name} returned {response.status_code}: {response.text[:500]}"
            )
        return response.json()
