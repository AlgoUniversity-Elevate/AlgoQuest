
import logging
from dataclasses import dataclass

from django.conf import settings

from .client import GroqClient, NimClient
from .exceptions import AiGatewayError

logger = logging.getLogger(__name__)
_clients = {}


@dataclass
class CompletionResult:
    text: str
    provider: str
    model: str


def _get_client(name: str, cls) -> object:
    if name not in _clients:
        _clients[name] = cls()
    return _clients[name]


def generate_completion_with_metadata(
    messages: list[dict],
    model: str | None = None,
    **kwargs,
) -> CompletionResult:
    """Generate a completion and return its text, provider, and model."""
    groq_kwargs = dict(kwargs)
    groq_kwargs.setdefault("max_tokens", settings.GROQ_MAX_TOKENS)

    try:
        client = _get_client("groq", GroqClient)
        response = client.chat_completion(messages, model=model, **groq_kwargs)
        return CompletionResult(
            text=response["choices"][0]["message"]["content"],
            provider="groq",
            model=model or client._config.default_model,
        )
    except AiGatewayError as groq_error:
        if not settings.NVIDIA_NIM_API_KEYS:
            raise
        logger.warning(
            "Groq unavailable (%s); falling back to NVIDIA NIM.",
            groq_error,
        )

    nim_kwargs = dict(kwargs)
    nim_kwargs.setdefault("max_tokens", settings.NVIDIA_NIM_MAX_TOKENS)
    client = _get_client("nim", NimClient)
    response = client.chat_completion(messages, model=model, **nim_kwargs)

    return CompletionResult(
        text=response["choices"][0]["message"]["content"],
        provider="nvidia_nim",
        model=model or client._config.default_model,
    )


def generate_completion(
    messages: list[dict],
    model: str | None = None,
    **kwargs,
) -> str:
    """Keep the existing text-only interface for current callers."""
    result = generate_completion_with_metadata(messages, model=model, **kwargs)
    return result.text
