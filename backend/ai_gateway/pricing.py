# Copyright 2026 AlgoUniversity YC S21
# SPDX-License-Identifier: Apache-2.0
"""Token pricing lookup and cost estimation for AI gateway models."""

from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings

# Default USD prices per 1,000,000 tokens: (input_per_1m, output_per_1m).
# Override or extend via settings.AI_MODEL_PRICING.
DEFAULT_MODEL_PRICING: dict[str, tuple[Decimal, Decimal]] = {
    # Groq models
    "openai/gpt-oss-120b": (Decimal("0.15"), Decimal("0.60")),
    "openai/gpt-oss-20b": (Decimal("0.075"), Decimal("0.30")),
    "llama-3.3-70b-versatile": (Decimal("0.59"), Decimal("0.79")),
    "llama-3.1-8b-instant": (Decimal("0.05"), Decimal("0.08")),
    "mixtral-8x7b-32768": (Decimal("0.24"), Decimal("0.24")),
    # NVIDIA NIM models (reference API-equivalent rates for cost tracking)
    "meta/llama-3.1-70b-instruct": (Decimal("0.59"), Decimal("0.79")),
    "meta/llama-3.1-8b-instruct": (Decimal("0.05"), Decimal("0.08")),
    "meta/llama-3.3-70b-instruct": (Decimal("0.59"), Decimal("0.79")),
}

DEFAULT_PROVIDER_PRICING: dict[str, tuple[Decimal, Decimal]] = {
    "groq": (Decimal("0.15"), Decimal("0.60")),
    "nim": (Decimal("0.59"), Decimal("0.79")),
}

_ONE_MILLION = Decimal("1000000")
_COST_QUANTUM = Decimal("0.000001")


def get_model_rates(provider: str, model: str) -> tuple[Decimal, Decimal]:
    """Return `(input_per_1m_usd, output_per_1m_usd)` for `model` or `provider`."""
    custom = getattr(settings, "AI_MODEL_PRICING", None) or {}
    if model in custom:
        inp, out = custom[model]
        return Decimal(str(inp)), Decimal(str(out))
    if model in DEFAULT_MODEL_PRICING:
        return DEFAULT_MODEL_PRICING[model]
    return DEFAULT_PROVIDER_PRICING.get(provider, (Decimal("0"), Decimal("0")))


def estimate_cost_usd(
    provider: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> Decimal:
    """Estimate request cost in USD, rounded to 6 decimal places."""
    prompt = max(0, int(prompt_tokens or 0))
    completion = max(0, int(completion_tokens or 0))
    if prompt == 0 and completion == 0:
        return Decimal("0.000000")

    in_rate, out_rate = get_model_rates(provider, model)
    cost = (Decimal(prompt) * in_rate + Decimal(completion) * out_rate) / _ONE_MILLION
    return cost.quantize(_COST_QUANTUM, rounding=ROUND_HALF_UP)
