
import logging

import requests
from django.conf import settings

from .exceptions import AllKeysExhaustedError, NimRequestError
from .key_pool import get_pool, key_fingerprint

logger = logging.getLogger(__name__)


class _RetryableError(Exception):
    """Internal signal: this key failed in a way another key might not."""

    def __init__(self, message, cooldown_seconds):
        super().__init__(message)
        self.cooldown_seconds = cooldown_seconds


class NimClient:
    """Round-robin client for NVIDIA NIM chat completions."""

    def __init__(self, pool=None):
        self._pool = pool or get_pool()

    def chat_completion(self, messages, model=None, **kwargs) -> dict:
        """Run a chat completion, returning NVIDIA's raw JSON response."""
        result, _fingerprint = self.chat_completion_with_key(messages, model=model, **kwargs)
        return result

    def chat_completion_with_key(self, messages, model=None, **kwargs):
        """Same as `chat_completion`, but also returns the fingerprint of
        the key that served the request — useful for verifying rotation
        and for per-key observability. Returns `(response_json, fingerprint)`.
        """
        payload = {
            "model": model or settings.NVIDIA_NIM_DEFAULT_MODEL,
            "messages": messages,
            **kwargs,
        }

        last_error = None
        for key in self._pool.candidates():
            try:
                result = self._post(key, payload)
            except _RetryableError as exc:
                self._pool.mark_failed(key, exc.cooldown_seconds)
                last_error = exc
                logger.warning(
                    "NVIDIA NIM call failed on key %s (%s); rotating to next key.",
                    key_fingerprint(key), exc,
                )
                continue

            self._pool.mark_success(key)
            return result, key_fingerprint(key)

        raise AllKeysExhaustedError(
            "All configured NVIDIA NIM API keys failed for this request."
        ) from last_error

    def _post(self, key: str, payload: dict) -> dict:
        url = f"{settings.NVIDIA_NIM_BASE_URL.rstrip('/')}/chat/completions"
        try:
            response = requests.post(
                url,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                json=payload,
                timeout=settings.NVIDIA_NIM_REQUEST_TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise _RetryableError(
                f"network error: {exc}", settings.NVIDIA_NIM_KEY_COOLDOWN_SECONDS
            ) from exc

        if response.status_code in (401, 403):
            raise _RetryableError(
                f"authentication failed ({response.status_code})",
                settings.NVIDIA_NIM_KEY_COOLDOWN_SECONDS_AUTH_FAILURE,
            )
        if response.status_code == 429:
            raise _RetryableError(
                "rate limited (429)", settings.NVIDIA_NIM_KEY_COOLDOWN_SECONDS
            )
        if response.status_code >= 500:
            raise _RetryableError(
                f"upstream server error ({response.status_code})",
                settings.NVIDIA_NIM_KEY_COOLDOWN_SECONDS,
            )
        if not response.ok:
            raise NimRequestError(
                f"NVIDIA NIM returned {response.status_code}: {response.text[:500]}"
            )

        return response.json()
