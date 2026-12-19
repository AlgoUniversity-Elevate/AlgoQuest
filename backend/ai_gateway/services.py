# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0

import hashlib
import logging
import math
import re

from django.conf import settings

from .client import EmbeddingClient, GroqClient, NimClient
from .exceptions import AiGatewayError

logger = logging.getLogger(__name__)

_clients = {}
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for",
    "from", "how", "i", "in", "is", "it", "of", "on", "or", "that", "the",
    "this", "to", "was", "what", "when", "where", "which", "who", "why",
    "with", "you", "your",
})


def _get_client(name: str, cls) -> object:
    if name not in _clients:
        _clients[name] = cls()
    return _clients[name]


def generate_completion(messages: list[dict], model: str | None = None, **kwargs) -> str:
    """Generate a chat completion.

    Tries Groq first. If every configured Groq key is unconfigured or
    exhausted (`AiGatewayError`), falls back to NVIDIA NIM — provided
    `NVIDIA_NIM_API_KEYS` is set — so a single provider's outage doesn't take
    down AI features entirely. `model`, if given, is passed through to
    whichever provider ends up serving the request; pass `None` (the
    default) to let each provider use its own configured default model.
    """
    groq_kwargs = dict(kwargs)
    groq_kwargs.setdefault("max_tokens", settings.GROQ_MAX_TOKENS)
    try:
        client = _get_client("groq", GroqClient)
        response = client.chat_completion(messages, model=model, **groq_kwargs)
        return response["choices"][0]["message"]["content"]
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
    return response["choices"][0]["message"]["content"]


def generate_local_embedding(text: str, dimensions: int | None = None) -> list[float]:
    """Deterministic L2-normalized feature-hashing embedding for offline dev & tests.

    Hashes unigrams, bigrams, and 4-char subword n-grams into a fixed-length
    vector so cosine similarity reliably ranks topically relevant chunks above
    unrelated ones without calling any external API.
    """
    dim = dimensions or getattr(settings, "RAG_EMBEDDING_DIMENSION", 1024)
    vec = [0.0] * dim
    tokens = [t for t in _TOKEN_RE.findall((text or "").lower()) if t not in _STOPWORDS]
    if not tokens:
        return vec

    features: list[tuple[str, float]] = []
    for tok in tokens:
        features.append((f"w:{tok}", 2.0))
        if len(tok) >= 4:
            for i in range(len(tok) - 3):
                features.append((f"c:{tok[i:i+4]}", 0.5))
    for i in range(len(tokens) - 1):
        features.append((f"b:{tokens[i]}_{tokens[i+1]}", 1.5))

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        h = int.from_bytes(digest, "little")
        idx = h % dim
        sign = 1.0 if ((h >> 63) & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


def generate_embeddings(
    texts: list[str],
    *,
    input_type: str = "passage",
    model: str | None = None,
    dimensions: int | None = None,
) -> list[list[float]]:
    """Generate dense vector embeddings for a batch of texts.

    Uses the configured remote OpenAI-compatible `/embeddings` provider (NVIDIA
    NIM by default) when `RAG_EMBEDDING_BACKEND` is `'nim'` or `'auto'` with
    keys configured, and falls back to `generate_local_embedding` when
    `RAG_EMBEDDING_BACKEND == 'local'` or when no remote keys are configured.
    """
    if not texts:
        return []

    backend = getattr(settings, "RAG_EMBEDDING_BACKEND", "auto").lower()
    dim = dimensions or getattr(settings, "RAG_EMBEDDING_DIMENSION", 1024)
    has_keys = bool(getattr(settings, "RAG_EMBEDDING_API_KEYS", None))

    if backend == "local" or (backend == "auto" and not has_keys):
        return [generate_local_embedding(t, dimensions=dim) for t in texts]

    try:
        client = _get_client("embeddings", EmbeddingClient)
        return client.create_embeddings(texts, model=model, input_type=input_type)
    except AiGatewayError as exc:
        if backend == "nim":
            raise
        logger.warning(
            "Remote embeddings unavailable (%s); falling back to local embeddings.",
            exc,
        )
        return [generate_local_embedding(t, dimensions=dim) for t in texts]
