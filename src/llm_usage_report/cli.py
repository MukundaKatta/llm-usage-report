"""Command-line entry point for llm-usage-report."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable, Sequence

from llm_usage_report import __version__
from llm_usage_report.aggregator import GroupKey, aggregate, total
from llm_usage_report.formatters import format_csv, format_json, format_table
from llm_usage_report.parsers import parse_stream
from llm_usage_report.pricing import load_pricing_override


def _read_lines(paths: Sequence[str]) -> Iterable[str]:
    """Yield lines from each path, or from stdin if no paths (or '-') given."""
    if not paths or paths == ["-"]:
        yield from sys.stdin
        return
    for p_str in paths:
        p = Path(p_str)
        if p.is_dir():
            for child in sorted(p.rglob("*.jsonl")):
                with child.open("r", encoding="utf-8") as f:
                    yield from f
        elif p.exists():
            with p.open("r", encoding="utf-8") as f:
                yield from f
        else:
            print(f"warning: path not found: {p}", file=sys.stderr)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="llm-usage-report",
        description=(
            "Parse LLM API response logs (Anthropic, OpenAI, Google) and produce "
            "token + cost reports. Accepts JSONL files, a directory of JSONL files, "
            "or stdin."
        ),
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="JSONL file paths, or directories (scanned for *.jsonl). Omit or use '-' for stdin.",
    )
    parser.add_argument(
        "--group-by",
        choices=[g.value for g in GroupKey],
        default=GroupKey.MODEL.value,
        help="How to aggregate rows (default: model).",
    )
    parser.add_argument(
        "--format",
        choices=["table", "json", "csv"],
        default="table",
        help="Output format (default: table).",
    )
    parser.add_argument(
        "--pricing",
        default=None,
        help=(
            "Path to a JSON pricing override file. Shape: "
            '{"<model>": {"input": 1.0, "output": 2.0, ...}}. Rates are USD per 1M tokens.'
        ),
    )
    parser.add_argument(
        "--alert-at",
        type=float,
        default=None,
        metavar="USD",
        help=(
            "Exit with code 3 if total cost across all records is >= this threshold (USD). "
            "Useful as a CI budget alarm. Report output is still printed."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"llm-usage-report {__version__}",
    )
    args = parser.parse_args(argv)

    pricing = load_pricing_override()
    if args.pricing:
        import json as _json

        override_path = Path(args.pricing)
        if not override_path.exists():
            print(f"error: pricing file not found: {override_path}", file=sys.stderr)
            return 2
        user_data = _json.loads(override_path.read_text(encoding="utf-8"))
        if isinstance(user_data, dict):
            for model, rates in user_data.items():
                if isinstance(rates, dict):
                    pricing[model] = {k: float(v) for k, v in rates.items()}

    group_key = GroupKey(args.group_by)
    records = list(parse_stream(_read_lines(args.paths)))
    summaries = aggregate(records, group_by=group_key, pricing=pricing)

    if args.format == "json":
        print(format_json(summaries))
    elif args.format == "csv":
        print(format_csv(summaries), end="")
    else:
        print(format_table(summaries, group_label=group_key.value))

    if args.alert_at is not None:
        total_cost = total(summaries).estimated_cost_usd
        if total_cost >= args.alert_at:
            print(
                f"\n[alert] total cost ${total_cost:,.2f} >= threshold ${args.alert_at:,.2f}",
                file=sys.stderr,
            )
            return 3

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
