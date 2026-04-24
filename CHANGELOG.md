# Changelog

## [0.1.1] - 2026-04-24

### Added
- `--alert-at USD` flag for the CLI. When total cost across the report meets or exceeds the threshold, the process exits with code `3` and prints an alert line to stderr. Useful as a CI budget alarm:

  ```bash
  llm-usage-report logs/ --alert-at 50 --format table
  # exits 3 if total cost is $50 or more
  ```

  Report output is still printed before the alert, so CI logs show what tripped the alarm.

## [0.1.0] - 2026-04-24

### Added
- Initial release.
- CLI `llm-usage-report` that reads JSONL API logs (from files, directories, or stdin) and prints a token + cost report.
- Library API: `parse_stream`, `parse_line`, `aggregate`, `Summary`, `GroupKey`, `UsageRecord`, `Provider`, `estimate_cost_usd`, `PRICING`.
- Parsers for Anthropic (messages API, including cache tokens), OpenAI (chat.completion + responses API, including cached_tokens detail), and Google Gemini (`usageMetadata`).
- Pricing snapshot for Claude Opus / Sonnet / Haiku 4.5, GPT-5 / 5-mini / 4.1 / 4.1-mini / 4o / 4o-mini, and Gemini 2.5 Pro / Flash / 2.0 Flash / 1.5 Pro / 1.5 Flash.
- Grouping: by model, provider, day, project, user.
- Output formats: aligned table, JSON, CSV.
- Pricing override via `--pricing FILE` flag or `LLM_USAGE_REPORT_PRICING` env var.
- 35 tests covering parsers, pricing math, aggregation, formatters, and the CLI.
