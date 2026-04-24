"""Core dataclasses."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Provider(str, Enum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    GOOGLE = "google"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class UsageRecord:
    """A single normalized usage record derived from one API response."""

    provider: Provider
    model: str
    input_tokens: int
    output_tokens: int
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0
    timestamp: datetime | None = None
    project: str | None = None
    user: str | None = None
    raw: dict = field(default_factory=dict, repr=False, compare=False)

    @property
    def total_tokens(self) -> int:
        return (
            self.input_tokens
            + self.output_tokens
            + self.cache_read_tokens
            + self.cache_creation_tokens
        )
