"""Provider-specific parsers that normalize API responses into UsageRecord."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Iterable, Iterator

from llm_usage_report.models import Provider, UsageRecord


def _parse_timestamp(ts: Any) -> datetime | None:
    if ts is None:
        return None
    if isinstance(ts, (int, float)):
        # Unix seconds or milliseconds heuristic
        if ts > 10_000_000_000:
            ts = ts / 1000.0
        try:
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    if isinstance(ts, str):
        # ISO 8601
        try:
            return datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            return None
    return None


def _detect_provider(payload: dict) -> Provider:
    """Figure out which API produced this response."""
    # Anthropic: top-level 'type': 'message' and 'model' with 'claude-' prefix,
    # or 'usage' with 'input_tokens' / 'output_tokens'.
    usage = payload.get("usage") or {}
    model = (payload.get("model") or "").lower()

    if payload.get("type") == "message" or model.startswith("claude"):
        if "input_tokens" in usage or "output_tokens" in usage:
            return Provider.ANTHROPIC
        if payload.get("type") == "message":
            return Provider.ANTHROPIC

    if model.startswith(("gpt-", "o1", "o3", "text-", "dall-")):
        return Provider.OPENAI
    if payload.get("object") in ("chat.completion", "text_completion", "response"):
        return Provider.OPENAI

    # Google: usageMetadata field or modelVersion, or gemini model
    if model.startswith("gemini") or "usageMetadata" in payload or "modelVersion" in payload:
        return Provider.GOOGLE

    return Provider.UNKNOWN


def _parse_anthropic(payload: dict) -> UsageRecord:
    usage = payload.get("usage") or {}
    return UsageRecord(
        provider=Provider.ANTHROPIC,
        model=payload.get("model") or "unknown",
        input_tokens=int(usage.get("input_tokens") or 0),
        output_tokens=int(usage.get("output_tokens") or 0),
        cache_read_tokens=int(usage.get("cache_read_input_tokens") or 0),
        cache_creation_tokens=int(usage.get("cache_creation_input_tokens") or 0),
        timestamp=_parse_timestamp(payload.get("timestamp") or payload.get("created_at")),
        project=payload.get("project"),
        user=payload.get("user"),
        raw=payload,
    )


def _parse_openai(payload: dict) -> UsageRecord:
    usage = payload.get("usage") or {}
    # OpenAI sometimes uses prompt_tokens / completion_tokens; for the newer
    # "responses" API it uses input_tokens / output_tokens.
    input_tokens = int(usage.get("prompt_tokens") or usage.get("input_tokens") or 0)
    output_tokens = int(usage.get("completion_tokens") or usage.get("output_tokens") or 0)
    cache_read = 0
    details = usage.get("prompt_tokens_details") or usage.get("input_tokens_details") or {}
    if isinstance(details, dict):
        cache_read = int(details.get("cached_tokens") or 0)
    created = payload.get("created") or payload.get("created_at")
    return UsageRecord(
        provider=Provider.OPENAI,
        model=payload.get("model") or "unknown",
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_read_tokens=cache_read,
        cache_creation_tokens=0,
        timestamp=_parse_timestamp(created),
        project=payload.get("project"),
        user=payload.get("user"),
        raw=payload,
    )


def _parse_google(payload: dict) -> UsageRecord:
    usage = payload.get("usageMetadata") or payload.get("usage_metadata") or {}
    in_tokens = int(usage.get("promptTokenCount") or usage.get("prompt_token_count") or 0)
    out_tokens = int(
        usage.get("candidatesTokenCount")
        or usage.get("candidates_token_count")
        or usage.get("outputTokenCount")
        or 0
    )
    cache_read = int(usage.get("cachedContentTokenCount") or usage.get("cached_content_token_count") or 0)
    model = payload.get("modelVersion") or payload.get("model") or "unknown"
    return UsageRecord(
        provider=Provider.GOOGLE,
        model=model,
        input_tokens=in_tokens,
        output_tokens=out_tokens,
        cache_read_tokens=cache_read,
        cache_creation_tokens=0,
        timestamp=_parse_timestamp(
            payload.get("timestamp") or payload.get("created") or payload.get("createTime")
        ),
        project=payload.get("project"),
        user=payload.get("user"),
        raw=payload,
    )


def parse_record(payload: dict) -> UsageRecord | None:
    """Parse a single API response dict. Returns None if no usage info found."""
    if not isinstance(payload, dict):
        return None
    provider = _detect_provider(payload)
    if provider is Provider.ANTHROPIC:
        rec = _parse_anthropic(payload)
    elif provider is Provider.OPENAI:
        rec = _parse_openai(payload)
    elif provider is Provider.GOOGLE:
        rec = _parse_google(payload)
    else:
        return None
    if rec.total_tokens == 0:
        return None
    return rec


def parse_line(line: str) -> UsageRecord | None:
    """Parse a single JSONL line into a UsageRecord, or return None if unparseable."""
    line = line.strip()
    if not line:
        return None
    try:
        payload = json.loads(line)
    except json.JSONDecodeError:
        return None
    return parse_record(payload)


def parse_stream(lines: Iterable[str]) -> Iterator[UsageRecord]:
    """Parse an iterable of JSONL lines, yielding one UsageRecord per parseable line."""
    for line in lines:
        rec = parse_line(line)
        if rec is not None:
            yield rec
