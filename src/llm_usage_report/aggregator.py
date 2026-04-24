"""Group and summarize usage records."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from enum import Enum
from typing import Iterable

from llm_usage_report.models import Provider, UsageRecord
from llm_usage_report.pricing import estimate_cost_usd, load_pricing_override


class GroupKey(str, Enum):
    MODEL = "model"
    PROVIDER = "provider"
    DAY = "day"
    PROJECT = "project"
    USER = "user"


@dataclass
class Summary:
    key: str
    requests: int
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int
    cache_creation_tokens: int
    estimated_cost_usd: float

    @property
    def total_tokens(self) -> int:
        return (
            self.input_tokens
            + self.output_tokens
            + self.cache_read_tokens
            + self.cache_creation_tokens
        )


def _bucket_key(rec: UsageRecord, group: GroupKey) -> str:
    if group is GroupKey.MODEL:
        return rec.model or "unknown"
    if group is GroupKey.PROVIDER:
        return rec.provider.value
    if group is GroupKey.DAY:
        if rec.timestamp is None:
            return "unknown"
        return rec.timestamp.strftime("%Y-%m-%d")
    if group is GroupKey.PROJECT:
        return rec.project or "unassigned"
    if group is GroupKey.USER:
        return rec.user or "unassigned"
    return "unknown"  # pragma: no cover


def aggregate(
    records: Iterable[UsageRecord],
    group_by: GroupKey = GroupKey.MODEL,
    pricing: dict | None = None,
) -> list[Summary]:
    """Aggregate records by the given group key, computing cost per bucket."""
    table = pricing if pricing is not None else load_pricing_override()
    buckets: dict[str, Summary] = {}

    for rec in records:
        key = _bucket_key(rec, group_by)
        cost = estimate_cost_usd(
            rec.model,
            rec.input_tokens,
            rec.output_tokens,
            rec.cache_read_tokens,
            rec.cache_creation_tokens,
            pricing=table,
        )
        s = buckets.get(key)
        if s is None:
            buckets[key] = Summary(
                key=key,
                requests=1,
                input_tokens=rec.input_tokens,
                output_tokens=rec.output_tokens,
                cache_read_tokens=rec.cache_read_tokens,
                cache_creation_tokens=rec.cache_creation_tokens,
                estimated_cost_usd=cost,
            )
        else:
            s.requests += 1
            s.input_tokens += rec.input_tokens
            s.output_tokens += rec.output_tokens
            s.cache_read_tokens += rec.cache_read_tokens
            s.cache_creation_tokens += rec.cache_creation_tokens
            s.estimated_cost_usd += cost

    # Sort by cost desc, then key asc (deterministic for tests + readable output)
    return sorted(
        buckets.values(),
        key=lambda s: (-s.estimated_cost_usd, s.key),
    )


def total(summaries: Iterable[Summary]) -> Summary:
    """Sum all summaries into a single 'TOTAL' row."""
    out = Summary(
        key="TOTAL",
        requests=0,
        input_tokens=0,
        output_tokens=0,
        cache_read_tokens=0,
        cache_creation_tokens=0,
        estimated_cost_usd=0.0,
    )
    for s in summaries:
        out.requests += s.requests
        out.input_tokens += s.input_tokens
        out.output_tokens += s.output_tokens
        out.cache_read_tokens += s.cache_read_tokens
        out.cache_creation_tokens += s.cache_creation_tokens
        out.estimated_cost_usd += s.estimated_cost_usd
    return out
