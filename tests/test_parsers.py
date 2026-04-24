"""Parser tests — covers Anthropic, OpenAI, and Google response shapes."""

from __future__ import annotations

import json

from llm_usage_report.models import Provider
from llm_usage_report.parsers import parse_line, parse_record, parse_stream


# ---------- Anthropic ----------


def test_anthropic_basic() -> None:
    payload = {
        "id": "msg_01",
        "type": "message",
        "model": "claude-sonnet-4-5-20260115",
        "usage": {"input_tokens": 100, "output_tokens": 50},
    }
    rec = parse_record(payload)
    assert rec is not None
    assert rec.provider is Provider.ANTHROPIC
    assert rec.model == "claude-sonnet-4-5-20260115"
    assert rec.input_tokens == 100
    assert rec.output_tokens == 50
    assert rec.total_tokens == 150


def test_anthropic_with_cache() -> None:
    payload = {
        "id": "msg_02",
        "type": "message",
        "model": "claude-opus-4-5",
        "usage": {
            "input_tokens": 10,
            "output_tokens": 5,
            "cache_creation_input_tokens": 200,
            "cache_read_input_tokens": 50,
        },
    }
    rec = parse_record(payload)
    assert rec is not None
    assert rec.cache_creation_tokens == 200
    assert rec.cache_read_tokens == 50
    assert rec.total_tokens == 265


# ---------- OpenAI ----------


def test_openai_chat_completion() -> None:
    payload = {
        "id": "chatcmpl-1",
        "object": "chat.completion",
        "model": "gpt-4o",
        "created": 1_700_000_000,
        "usage": {"prompt_tokens": 80, "completion_tokens": 40, "total_tokens": 120},
    }
    rec = parse_record(payload)
    assert rec is not None
    assert rec.provider is Provider.OPENAI
    assert rec.input_tokens == 80
    assert rec.output_tokens == 40
    assert rec.timestamp is not None


def test_openai_responses_api() -> None:
    payload = {
        "id": "resp_1",
        "object": "response",
        "model": "gpt-5",
        "usage": {
            "input_tokens": 100,
            "output_tokens": 50,
            "input_tokens_details": {"cached_tokens": 30},
        },
    }
    rec = parse_record(payload)
    assert rec is not None
    assert rec.provider is Provider.OPENAI
    assert rec.input_tokens == 100
    assert rec.output_tokens == 50
    assert rec.cache_read_tokens == 30


# ---------- Google ----------


def test_google_gemini_basic() -> None:
    payload = {
        "modelVersion": "gemini-2.5-pro",
        "usageMetadata": {
            "promptTokenCount": 200,
            "candidatesTokenCount": 100,
            "totalTokenCount": 300,
        },
    }
    rec = parse_record(payload)
    assert rec is not None
    assert rec.provider is Provider.GOOGLE
    assert rec.input_tokens == 200
    assert rec.output_tokens == 100


def test_google_with_cache() -> None:
    payload = {
        "model": "gemini-1.5-pro",
        "usageMetadata": {
            "promptTokenCount": 1000,
            "candidatesTokenCount": 500,
            "cachedContentTokenCount": 800,
        },
    }
    rec = parse_record(payload)
    assert rec is not None
    assert rec.cache_read_tokens == 800


# ---------- Edge cases ----------


def test_no_usage_returns_none() -> None:
    payload = {"model": "claude-opus-4-5", "type": "message"}
    assert parse_record(payload) is None


def test_unknown_provider_returns_none() -> None:
    payload = {"foo": "bar", "usage": {"x": 1}}
    assert parse_record(payload) is None


def test_parse_line_invalid_json() -> None:
    assert parse_line("{ not json") is None


def test_parse_line_empty() -> None:
    assert parse_line("") is None
    assert parse_line("   \n") is None


def test_parse_stream_multi() -> None:
    lines = [
        json.dumps({"type": "message", "model": "claude-sonnet-4-5", "usage": {"input_tokens": 1, "output_tokens": 1}}),
        "",
        "garbage",
        json.dumps({"object": "chat.completion", "model": "gpt-4o", "usage": {"prompt_tokens": 2, "completion_tokens": 2}}),
    ]
    records = list(parse_stream(lines))
    assert len(records) == 2
    assert records[0].provider is Provider.ANTHROPIC
    assert records[1].provider is Provider.OPENAI
