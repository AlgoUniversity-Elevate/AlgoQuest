# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

from dataclasses import dataclass
from decimal import Decimal
import logging
import threading
import time

from django.conf import settings

from .client import GroqClient, NimClient
from .exceptions import AiGatewayError
from .pricing import estimate_cost_usd

logger = logging.getLogger(__name__)

_clients = {}
_last_completion = threading.local()


@dataclass(frozen=True)
class CompletionResult:
    """Chat completion text along with provider, token usage, and cost metadata."""

    content: str
    provider: str
    model: str
    key_fingerprint: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: Decimal
    latency_ms: int


def _get_client(name: str, cls) -> object:
    if name not in _clients:
        _clients[name] = cls()
    return _clients[name]


def consume_last_completion_meta() -> CompletionResult | None:
    """Return and clear the metadata from the most recent completion on this thread."""
    meta = getattr(_last_completion, "result", None)
    _last_completion.result = None
    return meta


def _build_result(
    provider: str,
    client: object,
    response: dict,
    requested_model: str | None,
    default_model: str,
    elapsed_ms: int,
) -> CompletionResult:
    content = response["choices"][0]["message"]["content"]
    usage = response.get("usage") if isinstance(response, dict) else None
    if not isinstance(usage, dict):
        usage = {}

    prompt_tokens = int(usage.get("prompt_tokens") or 0)
    completion_tokens = int(usage.get("completion_tokens") or 0)
    total_tokens = int(usage.get("total_tokens") or (prompt_tokens + completion_tokens))

    resp_model = response.get("model") if isinstance(response, dict) else None
    client_model = getattr(client, "last_model", None)
    served_model = (
        resp_model if isinstance(resp_model, str) and resp_model
        else client_model if isinstance(client_model, str) and client_model
        else (requested_model or default_model)
    )

    client_fp = getattr(client, "last_key_fingerprint", None)
    fingerprint = client_fp if isinstance(client_fp, str) else ""

    cost = estimate_cost_usd(provider, served_model, prompt_tokens, completion_tokens)
    return CompletionResult(
        content=content,
        provider=provider,
        model=served_model,
        key_fingerprint=fingerprint,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=cost,
        latency_ms=max(0, elapsed_ms),
    )


def generate_completion_with_meta(
    messages: list[dict], model: str | None = None, **kwargs
) -> CompletionResult:
    """Generate a chat completion and return text + provider/usage/cost metadata."""
    start = time.monotonic()
    groq_kwargs = dict(kwargs)
    groq_kwargs.setdefault("max_tokens", settings.GROQ_MAX_TOKENS)
    try:
        client = _get_client("groq", GroqClient)
        response = client.chat_completion(messages, model=model, **groq_kwargs)
        result = _build_result(
            provider="groq",
            client=client,
            response=response,
            requested_model=model,
            default_model=settings.GROQ_DEFAULT_MODEL,
            elapsed_ms=int((time.monotonic() - start) * 1000),
        )
        _last_completion.result = result
        return result
    except AiGatewayError as groq_error:
        if not settings.NVIDIA_NIM_API_KEYS:
            raise
        logger.warning(
            "Groq unavailable (%s); falling back to NVIDIA NIM.", groq_error
        )

    nim_kwargs = dict(kwargs)
    nim_kwargs.setdefault("max_tokens", settings.NVIDIA_NIM_MAX_TOKENS)
    client = _get_client("nim", NimClient)
    response = client.chat_completion(messages, model=model, **nim_kwargs)
    result = _build_result(
        provider="nim",
        client=client,
        response=response,
        requested_model=model,
        default_model=settings.NVIDIA_NIM_DEFAULT_MODEL,
        elapsed_ms=int((time.monotonic() - start) * 1000),
    )
    _last_completion.result = result
    return result


def generate_completion(messages: list[dict], model: str | None = None, **kwargs) -> str:
    """Generate a chat completion.

    Tries Groq first. If every configured Groq key is unconfigured or
    exhausted (`AiGatewayError`), falls back to NVIDIA NIM — provided
    `NVIDIA_NIM_API_KEYS` is set — so a single provider's outage doesn't take
    down AI features entirely. `model`, if given, is passed through to
    whichever provider ends up serving the request; pass `None` (the
    default) to let each provider use its own configured default model.
    """
    return generate_completion_with_meta(messages, model=model, **kwargs).content
