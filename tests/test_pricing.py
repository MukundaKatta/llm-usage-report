"""Pricing and cost estimation tests."""

from __future__ import annotations

from llm_usage_report.pricing import (
    PRICING,
    estimate_cost_usd,
    pricing_lookup,
)


def test_pricing_table_loaded() -> None:
    assert "claude-sonnet-4-5" in PRICING
    assert PRICING["claude-sonnet-4-5"]["input"] > 0


def test_lookup_strips_date_suffix() -> None:
    # Anthropic embeds dates like claude-sonnet-4-5-20260115
    assert pricing_lookup("claude-sonnet-4-5-20260115") is not None


def test_unknown_model_returns_zero_cost() -> None:
    cost = estimate_cost_usd("made-up-model", 1000, 1000)
    assert cost == 0.0


def test_cost_for_1m_tokens_matches_rate() -> None:
    # 1_000_000 input tokens on a $3/1M input model should be $3 exactly.
    cost = estimate_cost_usd("claude-sonnet-4-5", 1_000_000, 0)
    assert abs(cost - 3.0) < 1e-9


def test_cost_output_rate_applied() -> None:
    # 1M output tokens on sonnet-4-5 at $15/1M = $15.
    cost = estimate_cost_usd("claude-sonnet-4-5", 0, 1_000_000)
    assert abs(cost - 15.0) < 1e-9


def test_cache_read_cheaper_than_input() -> None:
    full = estimate_cost_usd("claude-sonnet-4-5", 1_000_000, 0)
    cached = estimate_cost_usd("claude-sonnet-4-5", 0, 0, cache_read_tokens=1_000_000)
    assert cached < full


def test_override_pricing_dict() -> None:
    override = {"my-model": {"input": 99.0, "output": 99.0}}
    cost = estimate_cost_usd("my-model", 1_000_000, 0, pricing=override)
    assert abs(cost - 99.0) < 1e-9
