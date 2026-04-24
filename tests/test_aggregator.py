"""Aggregator tests."""

from __future__ import annotations

from datetime import datetime, timezone

from llm_usage_report.aggregator import GroupKey, aggregate, total
from llm_usage_report.models import Provider, UsageRecord


def _rec(
    model: str,
    provider: Provider,
    day: str = "2026-04-23",
    project: str | None = None,
    input_tokens: int = 100,
    output_tokens: int = 50,
) -> UsageRecord:
    return UsageRecord(
        provider=provider,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        timestamp=datetime.fromisoformat(f"{day}T10:00:00+00:00"),
        project=project,
    )


def test_aggregate_by_model_groups_correctly() -> None:
    recs = [
        _rec("claude-sonnet-4-5", Provider.ANTHROPIC),
        _rec("claude-sonnet-4-5", Provider.ANTHROPIC, input_tokens=200),
        _rec("gpt-4o", Provider.OPENAI),
    ]
    out = aggregate(recs, group_by=GroupKey.MODEL)
    keys = {s.key: s for s in out}
    assert "claude-sonnet-4-5" in keys
    assert "gpt-4o" in keys
    assert keys["claude-sonnet-4-5"].requests == 2
    assert keys["claude-sonnet-4-5"].input_tokens == 300


def test_aggregate_by_provider() -> None:
    recs = [
        _rec("claude-sonnet-4-5", Provider.ANTHROPIC),
        _rec("claude-opus-4-5", Provider.ANTHROPIC),
        _rec("gpt-4o", Provider.OPENAI),
    ]
    out = aggregate(recs, group_by=GroupKey.PROVIDER)
    keys = {s.key: s for s in out}
    assert keys["anthropic"].requests == 2
    assert keys["openai"].requests == 1


def test_aggregate_by_day() -> None:
    recs = [
        _rec("claude-sonnet-4-5", Provider.ANTHROPIC, day="2026-04-22"),
        _rec("claude-sonnet-4-5", Provider.ANTHROPIC, day="2026-04-23"),
        _rec("claude-sonnet-4-5", Provider.ANTHROPIC, day="2026-04-23"),
    ]
    out = aggregate(recs, group_by=GroupKey.DAY)
    keys = {s.key: s for s in out}
    assert keys["2026-04-22"].requests == 1
    assert keys["2026-04-23"].requests == 2


def test_aggregate_by_project_defaults_to_unassigned() -> None:
    recs = [
        _rec("gpt-4o", Provider.OPENAI, project="alpha"),
        _rec("gpt-4o", Provider.OPENAI),
    ]
    out = aggregate(recs, group_by=GroupKey.PROJECT)
    keys = {s.key: s for s in out}
    assert "alpha" in keys
    assert "unassigned" in keys


def test_total_sums_everything() -> None:
    recs = [
        _rec("claude-sonnet-4-5", Provider.ANTHROPIC, input_tokens=1000, output_tokens=500),
        _rec("gpt-4o", Provider.OPENAI, input_tokens=1000, output_tokens=500),
    ]
    summaries = aggregate(recs, group_by=GroupKey.MODEL)
    t = total(summaries)
    assert t.requests == 2
    assert t.input_tokens == 2000
    assert t.output_tokens == 1000
    assert t.estimated_cost_usd > 0


def test_output_sorted_by_cost_desc() -> None:
    recs = [
        _rec("gpt-4o-mini", Provider.OPENAI, input_tokens=100, output_tokens=100),  # very cheap
        _rec("claude-opus-4-5", Provider.ANTHROPIC, input_tokens=100_000, output_tokens=50_000),  # expensive
    ]
    out = aggregate(recs, group_by=GroupKey.MODEL)
    assert out[0].key == "claude-opus-4-5"
