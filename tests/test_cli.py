"""CLI smoke tests."""

from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import pytest

from llm_usage_report.cli import main


@pytest.fixture()
def jsonl_file(tmp_path: Path) -> Path:
    p = tmp_path / "usage.jsonl"
    lines = [
        json.dumps({"type": "message", "model": "claude-sonnet-4-5", "usage": {"input_tokens": 1000, "output_tokens": 500}}),
        json.dumps({"type": "message", "model": "claude-sonnet-4-5", "usage": {"input_tokens": 2000, "output_tokens": 1000}}),
        json.dumps({"object": "chat.completion", "model": "gpt-4o", "usage": {"prompt_tokens": 3000, "completion_tokens": 1500}}),
    ]
    p.write_text("\n".join(lines) + "\n")
    return p


def test_cli_table_default(jsonl_file: Path, capsys: pytest.CaptureFixture) -> None:
    rc = main([str(jsonl_file)])
    assert rc == 0
    out = capsys.readouterr().out
    assert "model" in out
    assert "claude-sonnet-4-5" in out
    assert "TOTAL" in out


def test_cli_json_output(jsonl_file: Path, capsys: pytest.CaptureFixture) -> None:
    rc = main([str(jsonl_file), "--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert isinstance(data, list)
    assert any(row["key"] == "claude-sonnet-4-5" for row in data)


def test_cli_csv_output(jsonl_file: Path, capsys: pytest.CaptureFixture) -> None:
    rc = main([str(jsonl_file), "--format", "csv"])
    assert rc == 0
    out = capsys.readouterr().out
    assert out.startswith("key,requests,")
    assert "claude-sonnet-4-5" in out


def test_cli_group_by_provider(jsonl_file: Path, capsys: pytest.CaptureFixture) -> None:
    rc = main([str(jsonl_file), "--group-by", "provider", "--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    keys = {row["key"] for row in data}
    assert "anthropic" in keys
    assert "openai" in keys


def test_cli_stdin(jsonl_file: Path, capsys: pytest.CaptureFixture, monkeypatch: pytest.MonkeyPatch) -> None:
    content = jsonl_file.read_text()
    monkeypatch.setattr("sys.stdin", io.StringIO(content))
    rc = main(["--format", "json"])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data) > 0


def test_cli_pricing_override(tmp_path: Path, jsonl_file: Path, capsys: pytest.CaptureFixture) -> None:
    override_file = tmp_path / "pricing.json"
    override_file.write_text(
        json.dumps(
            {
                "claude-sonnet-4-5": {"input": 1000.0, "output": 1000.0},
                "gpt-4o": {"input": 1000.0, "output": 1000.0},
            }
        )
    )
    rc = main([str(jsonl_file), "--format", "json", "--pricing", str(override_file)])
    assert rc == 0
    data = json.loads(capsys.readouterr().out)
    # With $1000/1M override, 3000 tokens for claude-sonnet-4-5 should cost way more
    sonnet = next(r for r in data if r["key"] == "claude-sonnet-4-5")
    assert sonnet["estimated_cost_usd"] > 1.0


def test_cli_pricing_file_not_found(jsonl_file: Path) -> None:
    rc = main([str(jsonl_file), "--pricing", "/does/not/exist.json"])
    assert rc == 2
