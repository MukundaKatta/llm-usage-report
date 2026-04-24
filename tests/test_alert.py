"""Tests for the --alert-at budget alarm."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from llm_usage_report.cli import main


@pytest.fixture()
def big_cost_log(tmp_path: Path) -> Path:
    """A log that produces a recognizable total cost with the built-in pricing."""
    p = tmp_path / "usage.jsonl"
    # 2M input tokens on claude-sonnet-4-5 at $3/1M = $6 input
    # plus 1M output tokens at $15/1M = $15 output
    # total ≈ $21 for this single record
    lines = [
        json.dumps(
            {
                "type": "message",
                "model": "claude-sonnet-4-5",
                "usage": {"input_tokens": 2_000_000, "output_tokens": 1_000_000},
            }
        )
    ]
    p.write_text("\n".join(lines) + "\n")
    return p


def test_alert_at_triggers_when_exceeded(
    big_cost_log: Path, capsys: pytest.CaptureFixture
) -> None:
    rc = main([str(big_cost_log), "--alert-at", "10", "--format", "json"])
    assert rc == 3
    captured = capsys.readouterr()
    assert "[alert]" in captured.err
    # JSON report still printed
    data = json.loads(captured.out)
    assert isinstance(data, list)


def test_alert_at_passes_when_under_threshold(
    big_cost_log: Path, capsys: pytest.CaptureFixture
) -> None:
    rc = main([str(big_cost_log), "--alert-at", "1000", "--format", "json"])
    assert rc == 0


def test_no_alert_flag_behaves_as_before(
    big_cost_log: Path, capsys: pytest.CaptureFixture
) -> None:
    rc = main([str(big_cost_log), "--format", "json"])
    assert rc == 0


def test_alert_at_exact_threshold_triggers(
    tmp_path: Path, capsys: pytest.CaptureFixture
) -> None:
    # 1M input tokens on claude-sonnet-4-5 at $3/1M = exactly $3
    log = tmp_path / "u.jsonl"
    log.write_text(
        json.dumps(
            {
                "type": "message",
                "model": "claude-sonnet-4-5",
                "usage": {"input_tokens": 1_000_000, "output_tokens": 0},
            }
        )
        + "\n"
    )
    rc = main([str(log), "--alert-at", "3", "--format", "json"])
    # >= threshold, alert triggers
    assert rc == 3
