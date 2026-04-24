"""llm-usage-report: parse LLM API logs and generate usage / cost reports."""

from llm_usage_report.aggregator import aggregate, GroupKey, Summary
from llm_usage_report.models import Provider, UsageRecord
from llm_usage_report.parsers import parse_line, parse_stream
from llm_usage_report.pricing import PRICING, estimate_cost_usd

__all__ = [
    "Provider",
    "UsageRecord",
    "parse_line",
    "parse_stream",
    "aggregate",
    "GroupKey",
    "Summary",
    "PRICING",
    "estimate_cost_usd",
]

__version__ = "0.1.1"
