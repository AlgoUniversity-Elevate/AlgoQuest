"""Exceptions raised by the NVIDIA NIM AI gateway."""


class AiGatewayError(Exception):
    """Base class for all ai_gateway errors."""


class NoKeysConfiguredError(AiGatewayError):
    """Raised when NVIDIA_NIM_API_KEYS is empty or unset."""


class AllKeysExhaustedError(AiGatewayError):
    """Raised when every configured key failed for a single request."""


class NimRequestError(AiGatewayError):
    """Raised for a non-retryable failure from the NVIDIA NIM API (e.g. a
    malformed request or unsupported model) — retrying with a different
    key would not help, so callers should not rotate keys for this."""
