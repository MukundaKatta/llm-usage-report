"""Per-model pricing snapshot.

Prices are USD per 1M tokens. This snapshot is dated and may drift — publish
date and source URL are embedded so users know when to refresh.

Override via an external JSON file passed to the CLI (``--pricing FILE``)
or via the ``LLM_USAGE_REPORT_PRICING`` environment variable pointing at
a JSON file with the same shape as ``PRICING``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

# Snapshot date: 2026-04
# Source: provider pricing pages. These are approximate and will drift.
PRICING: dict[str, dict[str, float]] = {
    # Anthropic
    "claude-opus-4-5": {
        "input": 15.00,
        "output": 75.00,
        "cache_read": 1.50,
        "cache_creation": 18.75,
    },
    "claude-sonnet-4-5": {
        "input": 3.00,
        "output": 15.00,
        "cache_read": 0.30,
        "cache_creation": 3.75,
    },
    "claude-haiku-4-5": {
        "input": 0.80,
        "output": 4.00,
        "cache_read": 0.08,
        "cache_creation": 1.00,
    },
    "claude-sonnet-4": {
        "input": 3.00,
        "output": 15.00,
        "cache_read": 0.30,
        "cache_creation": 3.75,
    },
    "claude-haiku-3-5": {
        "input": 0.80,
        "output": 4.00,
        "cache_read": 0.08,
        "cache_creation": 1.00,
    },
    # OpenAI
    "gpt-5": {"input": 15.00, "output": 60.00},
    "gpt-5-mini": {"input": 1.50, "output": 6.00},
    "gpt-4.1": {"input": 10.00, "output": 40.00},
    "gpt-4.1-mini": {"input": 0.60, "output": 2.40},
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    # Google
    "gemini-2.5-pro": {"input": 2.50, "output": 10.00},
    "gemini-2.5-flash": {"input": 0.35, "output": 1.40},
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
}


def load_pricing_override() -> dict[str, dict[str, float]]:
    """Load pricing from the env-var path if set, merging on top of PRICING."""
    path_str = os.environ.get("LLM_USAGE_REPORT_PRICING")
    if not path_str:
        return dict(PRICING)
    p = Path(path_str)
    if not p.exists():
        return dict(PRICING)
    merged: dict[str, dict[str, float]] = {k: dict(v) for k, v in PRICING.items()}
    user_data: Any = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(user_data, dict):
        for model, rates in user_data.items():
            if isinstance(rates, dict):
                merged[model] = {k: float(v) for k, v in rates.items()}
    return merged


def _normalize_model(model: str) -> str:
    """Strip date suffixes from model names so claude-opus-4-5-20260115 maps to claude-opus-4-5."""
    m = model.strip().lower()
    # Remove trailing -YYYYMMDD
    parts = m.rsplit("-", 1)
    if len(parts) == 2 and parts[1].isdigit() and len(parts[1]) == 8:
        m = parts[0]
    return m


def estimate_cost_usd(
    model: str,
    input_tokens: int,
    output_tokens: int,
    cache_read_tokens: int = 0,
    cache_creation_tokens: int = 0,
    pricing: dict[str, dict[str, float]] | None = None,
) -> float:
    """Estimate USD cost for a single call given token counts.

    Returns 0.0 if the model is not in the pricing table, so callers can
    aggregate freely without losing data. Call ``pricing_lookup(model)`` first
    if you need to know whether a price is known.
    """
    table = pricing if pricing is not None else load_pricing_override()
    rates = table.get(_normalize_model(model))
    if not rates:
        return 0.0
    in_rate = rates.get("input", 0.0)
    out_rate = rates.get("output", 0.0)
    cr_rate = rates.get("cache_read", in_rate * 0.1)
    cc_rate = rates.get("cache_creation", in_rate * 1.25)
    million = 1_000_000
    return (
        (input_tokens * in_rate)
        + (output_tokens * out_rate)
        + (cache_read_tokens * cr_rate)
        + (cache_creation_tokens * cc_rate)
    ) / million


def pricing_lookup(model: str, pricing: dict[str, dict[str, float]] | None = None) -> dict[str, float] | None:
    """Return the rate dict for a model, or None if not known."""
    table = pricing if pricing is not None else load_pricing_override()
    return table.get(_normalize_model(model))
