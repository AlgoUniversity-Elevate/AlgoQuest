# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Round-robin pool over multiple API keys for one AI provider.
"""
import hashlib
import itertools
import threading
import time

from django.conf import settings
from django.core.cache import cache

from .exceptions import NoKeysConfiguredError


def key_fingerprint(key: str) -> str:
    """Short, non-reversible identifier for a key, safe to log."""
    return hashlib.sha256(key.encode()).hexdigest()[:8]


class KeyPool:
    """Thread-safe round-robin selector over a provider's API keys.

    Subclassed per-provider (see `NimKeyPool`, `GroqKeyPool`) purely to give
    each provider its own `NoKeysConfiguredError` message pointing at the
    right environment variable.
    """

    _provider_name = "default"
    _unconfigured_message = (
        "No API keys configured for this provider's key pool."
    )

    def __init__(self, keys):
        keys = [k.strip() for k in keys if k and k.strip()]
        if not keys:
            raise NoKeysConfiguredError(self._unconfigured_message)
        self._keys = keys
        self._cycle = itertools.cycle(self._keys)
        self._lock = threading.Lock()
        self._cooldowns = {}

    def _cache_cooldown_key(self, fp: str) -> str:
        return f"ai_gateway:key_cooldown:{self._provider_name}:{fp}"

    def _next_raw(self) -> str:
        with self._lock:
            return next(self._cycle)

    def _cooldown_remaining_locked(self, fp: str, now_mono: float, now_wall: float) -> float:
        local_until = self._cooldowns.get(fp, 0.0)
        remaining = max(0.0, local_until - now_mono)
        try:
            shared_until = cache.get(self._cache_cooldown_key(fp))
        except Exception:
            shared_until = None
        if isinstance(shared_until, (int, float)) and shared_until > now_wall:
            remaining = max(remaining, shared_until - now_wall)
        return remaining

    def _cooldown_until(self, key: str) -> float:
        fp = key_fingerprint(key)
        now_mono = time.monotonic()
        now_wall = time.time()
        with self._lock:
            remaining = self._cooldown_remaining_locked(fp, now_mono, now_wall)
        return now_mono + remaining if remaining > 0 else 0.0

    def _is_cooling_down(self, key: str) -> bool:
        return self._cooldown_until(key) > time.monotonic()

    def mark_failed(self, key: str, cooldown_seconds: float) -> None:
        """Take `key` out of rotation for `cooldown_seconds` (local + shared cache)."""
        fp = key_fingerprint(key)
        with self._lock:
            self._cooldowns[fp] = time.monotonic() + cooldown_seconds
        try:
            cache.set(
                self._cache_cooldown_key(fp),
                time.time() + cooldown_seconds,
                timeout=max(1, int(cooldown_seconds) + 1),
            )
        except Exception:
            pass

    def mark_success(self, key: str) -> None:
        """Clear any cooldown on `key` after a successful call."""
        fp = key_fingerprint(key)
        with self._lock:
            self._cooldowns.pop(fp, None)
        try:
            cache.delete(self._cache_cooldown_key(fp))
        except Exception:
            pass

    def candidates(self):

        healthy_yielded = False
        fallback_key = None
        fallback_until = None
        for _ in range(len(self._keys)):
            key = self._next_raw()
            if not self._is_cooling_down(key):
                healthy_yielded = True
                yield key
                continue
            until = self._cooldown_until(key)
            if fallback_until is None or until < fallback_until:
                fallback_key, fallback_until = key, until
        if not healthy_yielded and fallback_key is not None:
            yield fallback_key

    @property
    def size(self) -> int:
        return len(self._keys)

    def status_snapshot(self) -> list[dict]:
        """Return safe, non-secret status metadata for every key in this pool."""
        now_mono = time.monotonic()
        now_wall = time.time()
        with self._lock:
            snapshot = []
            for key in self._keys:
                fp = key_fingerprint(key)
                remaining_f = self._cooldown_remaining_locked(fp, now_mono, now_wall)
                remaining = max(0, int(remaining_f)) if remaining_f > 0 else 0
                snapshot.append({
                    "fingerprint": fp,
                    "cooling_down": remaining > 0,
                    "cooldown_remaining_seconds": remaining,
                })
            return snapshot


class NimKeyPool(KeyPool):
    """Round-robin selector over NVIDIA NIM API keys."""

    _provider_name = "nim"
    _unconfigured_message = (
        "NVIDIA_NIM_API_KEYS is not configured. Set it in the environment "
        "as a comma-separated list of keys before using the AI gateway."
    )


class GroqKeyPool(KeyPool):
    """Round-robin selector over Groq API keys."""

    _provider_name = "groq"
    _unconfigured_message = (
        "GROQ_API_KEYS is not configured. Set it in the environment as a "
        "comma-separated list of keys before using the Groq fallback."
    )


_nim_pool = None
_groq_pool = None
_pool_lock = threading.Lock()


def get_pool() -> NimKeyPool:
    """Backward-compatible accessor for the NVIDIA NIM pool."""
    return get_nim_pool()


def get_nim_pool() -> NimKeyPool:
    global _nim_pool
    if _nim_pool is None:
        with _pool_lock:
            if _nim_pool is None:
                _nim_pool = NimKeyPool(settings.NVIDIA_NIM_API_KEYS)
    return _nim_pool


def get_groq_pool() -> GroqKeyPool:
    global _groq_pool
    if _groq_pool is None:
        with _pool_lock:
            if _groq_pool is None:
                _groq_pool = GroqKeyPool(settings.GROQ_API_KEYS)
    return _groq_pool
