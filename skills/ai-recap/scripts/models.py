"""Shared data models for ai-recap local log scanning."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class PromptRecord:
    timestamp: datetime
    text: str
    tool: str
    session_id: str
    repo: str | None = None


@dataclass
class TokenUsageRecord:
    timestamp: datetime
    tool: str
    session_id: str
    model: str
    input_tokens: int
    output_tokens: int
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    estimated: bool = False
    reasoning_tokens: int = 0
    effort: str | None = None


@dataclass
class SessionRecord:
    session_id: str
    tool: str
    start_time: datetime
    end_time: datetime
    event_timestamps: list[datetime] = field(default_factory=list)
    repo: str | None = None
    cwd: str | None = None
    prompts: list[PromptRecord] = field(default_factory=list)
    token_records: list[TokenUsageRecord] = field(default_factory=list)
    models_used: list[str] = field(default_factory=list)
    high_thinking_turns: int = 0
    total_assistant_turns: int = 0
    has_planning_signal: bool = False
    subagent_spawns: int = 0
    is_subagent_session: bool = False


@dataclass
class ToolScanResult:
    tool_id: str
    display_name: str
    installed: bool
    sessions: list[SessionRecord] = field(default_factory=list)
