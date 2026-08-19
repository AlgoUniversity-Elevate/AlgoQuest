
from .client import NimClient

_client = None


def _get_client() -> NimClient:
    global _client
    if _client is None:
        _client = NimClient()
    return _client


def generate_completion(messages: list[dict], model: str | None = None, **kwargs) -> str:

    response = _get_client().chat_completion(messages, model=model, **kwargs)
    return response["choices"][0]["message"]["content"]
