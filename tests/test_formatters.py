"""Formatter tests."""

from __future__ import annotations

import csv
import io
import json

from llm_usage_report.aggregator import Summary
from llm_usage_report.formatters import format_csv, format_json, format_table


def _sample() -> list[Summary]:
    return [
        Summary(
            key="claude-sonnet-4-5",
            requests=10,
            input_tokens=50_000,
            output_tokens=25_000,
            cache_read_tokens=0,
            cache_creation_tokens=0,
            estimated_cost_usd=0.5250,
        ),
        Summary(
            key="gpt-4o",
            requests=5,
            input_tokens=10_000,
            output_tokens=5_000,
            cache_read_tokens=0,
            cache_creation_tokens=0,
            estimated_cost_usd=0.0750,
        ),
    ]


def test_table_has_headers_and_total_row() -> None:
    out = format_table(_sample())
    assert "requests" in out
    assert "cost (USD)" in out
    assert "TOTAL" in out


def test_table_empty_input() -> None:
    assert "no usage records" in format_table([])


def test_json_is_valid() -> None:
    data = json.loads(format_json(_sample()))
    assert isinstance(data, list)
    assert data[0]["key"] == "claude-sonnet-4-5"
    assert "estimated_cost_usd" in data[0]


def test_csv_is_parseable() -> None:
    text = format_csv(_sample())
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    assert len(rows) == 2
    assert rows[0]["key"] == "claude-sonnet-4-5"
    assert float(rows[0]["estimated_cost_usd"]) > 0
