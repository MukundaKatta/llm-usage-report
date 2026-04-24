"""Output formatters: terminal table, JSON, CSV."""

from __future__ import annotations

import csv
import io
import json
from typing import Iterable

from llm_usage_report.aggregator import Summary, total


def _fmt_int(n: int) -> str:
    return f"{n:,}"


def _fmt_usd(x: float) -> str:
    if x == 0:
        return "$0.00"
    if x < 0.01:
        return f"${x:.4f}"
    return f"${x:,.2f}"


def format_table(summaries: list[Summary], group_label: str = "group") -> str:
    """Render as an aligned monospaced table. Includes a TOTAL row."""
    if not summaries:
        return "(no usage records found)"

    headers = [
        group_label,
        "requests",
        "input",
        "output",
        "cache_read",
        "cache_new",
        "cost (USD)",
    ]
    rows: list[list[str]] = []
    for s in summaries:
        rows.append(
            [
                s.key,
                _fmt_int(s.requests),
                _fmt_int(s.input_tokens),
                _fmt_int(s.output_tokens),
                _fmt_int(s.cache_read_tokens),
                _fmt_int(s.cache_creation_tokens),
                _fmt_usd(s.estimated_cost_usd),
            ]
        )
    tot = total(summaries)
    rows.append(
        [
            tot.key,
            _fmt_int(tot.requests),
            _fmt_int(tot.input_tokens),
            _fmt_int(tot.output_tokens),
            _fmt_int(tot.cache_read_tokens),
            _fmt_int(tot.cache_creation_tokens),
            _fmt_usd(tot.estimated_cost_usd),
        ]
    )

    widths = [max(len(h), max((len(r[i]) for r in rows), default=0)) for i, h in enumerate(headers)]

    def render(row: list[str]) -> str:
        parts = []
        for i, cell in enumerate(row):
            if i == 0:
                parts.append(cell.ljust(widths[i]))
            else:
                parts.append(cell.rjust(widths[i]))
        return "  ".join(parts)

    sep = "  ".join("-" * w for w in widths)
    lines = [render(headers), sep]
    for r in rows[:-1]:
        lines.append(render(r))
    lines.append(sep)
    lines.append(render(rows[-1]))
    return "\n".join(lines)


def format_json(summaries: list[Summary]) -> str:
    """Render as a JSON array of objects."""
    out = [
        {
            "key": s.key,
            "requests": s.requests,
            "input_tokens": s.input_tokens,
            "output_tokens": s.output_tokens,
            "cache_read_tokens": s.cache_read_tokens,
            "cache_creation_tokens": s.cache_creation_tokens,
            "estimated_cost_usd": round(s.estimated_cost_usd, 6),
        }
        for s in summaries
    ]
    return json.dumps(out, indent=2)


def format_csv(summaries: Iterable[Summary]) -> str:
    """Render as CSV (suitable for spreadsheet import)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "key",
            "requests",
            "input_tokens",
            "output_tokens",
            "cache_read_tokens",
            "cache_creation_tokens",
            "estimated_cost_usd",
        ]
    )
    for s in summaries:
        writer.writerow(
            [
                s.key,
                s.requests,
                s.input_tokens,
                s.output_tokens,
                s.cache_read_tokens,
                s.cache_creation_tokens,
                f"{s.estimated_cost_usd:.6f}",
            ]
        )
    return buf.getvalue()
