"""Discovery and lightweight parsers for Windsurf, Cline, Roo, Aider, and DeepSeek CLI."""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from ..models import PromptRecord, SessionRecord, TokenUsageRecord, ToolScanResult
from .common import (
    detect_planning_text,
    estimate_tokens_from_text,
    extract_text_from_content,
    finalize_session,
    is_system_wrapper_prompt,
    iter_jsonl,
    parse_timestamp,
)

_AIDER_START_RE = re.compile(r"^#\s*aider chat started at\s+(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})")


def parse_windsurf(home_dir: Path, year: int = 2026) -> ToolScanResult:
    candidates = (
        home_dir / ".windsurf",
        home_dir / ".codeium" / "windsurf",
        home_dir / "Library" / "Application Support" / "Windsurf",
    )
    installed = any(p.exists() for p in candidates)
    return ToolScanResult("windsurf", "Windsurf", installed, [])


def _parse_task_history_tool(
    tool_id: str,
    display_name: str,
    task_roots: tuple[Path, ...],
    marker_paths: tuple[Path, ...],
    year: int,
) -> ToolScanResult:
    installed = any(p.exists() for p in (*task_roots, *marker_paths))
    if not installed:
        return ToolScanResult(tool_id, display_name, False, [])

    sessions: list[SessionRecord] = []
    for root in task_roots:
        if not root.is_dir():
            continue
        for task_dir in sorted(root.iterdir()):
            if not task_dir.is_dir():
                continue
            hist_path = task_dir / "api_conversation_history.json"
            if not hist_path.is_file():
                continue
            try:
                with open(hist_path, "r", encoding="utf-8", errors="replace") as fh:
                    rows = json.load(fh)
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(rows, list):
                continue

            sid = task_dir.name
            timestamps: list[datetime] = []
            prompts: list[PromptRecord] = []
            token_records: list[TokenUsageRecord] = []
            total_assistant_turns = 0
            has_planning = False

            for item in rows:
                if not isinstance(item, dict):
                    continue
                ts = parse_timestamp(item.get("ts") or item.get("timestamp"))
                if ts is not None:
                    timestamps.append(ts)
                else:
                    ts = timestamps[-1] if timestamps else None
                role = str(item.get("role") or "").lower()
                text = extract_text_from_content(item.get("content"))
                if role == "user" and ts is not None and text and not is_system_wrapper_prompt(text):
                    if detect_planning_text(text):
                        has_planning = True
                    prompts.append(PromptRecord(ts, text, tool_id, sid))
                    est = estimate_tokens_from_text(text)
                    token_records.append(
                        TokenUsageRecord(
                            timestamp=ts,
                            tool=tool_id,
                            session_id=sid,
                            model="claude-sonnet",
                            input_tokens=est,
                            output_tokens=0,
                            estimated=True,
                        )
                    )
                elif role == "assistant" and ts is not None:
                    total_assistant_turns += 1
                    if text:
                        est = estimate_tokens_from_text(text)
                        token_records.append(
                            TokenUsageRecord(
                                timestamp=ts,
                                tool=tool_id,
                                session_id=sid,
                                model="claude-sonnet",
                                input_tokens=0,
                                output_tokens=est,
                                estimated=True,
                            )
                        )

            sess = finalize_session(
                session_id=sid,
                tool_id=tool_id,
                timestamps=timestamps,
                prompts=prompts,
                token_records=token_records,
                models_used=["claude-sonnet"] if total_assistant_turns else [],
                total_assistant_turns=total_assistant_turns,
                has_planning_signal=has_planning,
                year=year,
            )
            if sess is not None:
                sessions.append(sess)

    return ToolScanResult(tool_id, display_name, True, sessions)


def parse_cline(home_dir: Path, year: int = 2026) -> ToolScanResult:
    roots = (
        home_dir / "Library" / "Application Support" / "Code" / "User" / "globalStorage" / "saoudrizwan.claude-dev" / "tasks",
        home_dir / ".config" / "Code" / "User" / "globalStorage" / "saoudrizwan.claude-dev" / "tasks",
        home_dir / ".cline" / "tasks",
    )
    markers = (home_dir / ".cline",)
    return _parse_task_history_tool("cline", "Cline", roots, markers, year)


def parse_roo(home_dir: Path, year: int = 2026) -> ToolScanResult:
    roots = (
        home_dir / "Library" / "Application Support" / "Code" / "User" / "globalStorage" / "rooveterinaryinc.roo-cline" / "tasks",
        home_dir / ".config" / "Code" / "User" / "globalStorage" / "rooveterinaryinc.roo-cline" / "tasks",
        home_dir / ".roo" / "tasks",
    )
    markers = (home_dir / ".roo",)
    return _parse_task_history_tool("roo", "Roo", roots, markers, year)


def parse_aider(home_dir: Path, year: int = 2026) -> ToolScanResult:
    hist_path = home_dir / ".aider.chat.history.md"
    aider_dir = home_dir / ".aider"
    installed = hist_path.exists() or aider_dir.exists()
    if not installed or not hist_path.is_file():
        return ToolScanResult("aider", "Aider", installed, [])

    sessions: list[SessionRecord] = []
    cur_ts: datetime | None = None
    cur_idx = 0
    cur_prompts: list[PromptRecord] = []
    cur_tokens: list[TokenUsageRecord] = []
    cur_planning = False

    def _flush() -> None:
        if cur_ts is None or not cur_prompts:
            return
        sess = finalize_session(
            session_id=f"aider-{cur_idx}",
            tool_id="aider",
            timestamps=[cur_ts],
            prompts=cur_prompts,
            token_records=cur_tokens,
            models_used=["gpt-4.1"],
            total_assistant_turns=len(cur_prompts),
            has_planning_signal=cur_planning,
            year=year,
        )
        if sess is not None:
            sessions.append(sess)

    try:
        with open(hist_path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                start_match = _AIDER_START_RE.match(line.strip())
                if start_match:
                    _flush()
                    cur_idx += 1
                    cur_ts = parse_timestamp(start_match.group(1))
                    cur_prompts = []
                    cur_tokens = []
                    cur_planning = False
                    continue
                if cur_ts is not None and line.startswith("#### "):
                    text = line[5:].strip()
                    if text and not is_system_wrapper_prompt(text):
                        if detect_planning_text(text):
                            cur_planning = True
                        cur_prompts.append(PromptRecord(cur_ts, text, "aider", f"aider-{cur_idx}"))
                        est = estimate_tokens_from_text(text)
                        cur_tokens.append(
                            TokenUsageRecord(
                                timestamp=cur_ts,
                                tool="aider",
                                session_id=f"aider-{cur_idx}",
                                model="gpt-4.1",
                                input_tokens=est,
                                output_tokens=est * 3,
                                estimated=True,
                            )
                        )
        _flush()
    except OSError:
        return ToolScanResult("aider", "Aider", True, [])

    return ToolScanResult("aider", "Aider", True, sessions)


def parse_deepseek_cli(home_dir: Path, year: int = 2026) -> ToolScanResult:
    ds_dir = home_dir / ".deepseek"
    installed = ds_dir.exists()
    if not installed:
        return ToolScanResult("deepseek_cli", "DeepSeek CLI", False, [])

    sessions: list[SessionRecord] = []
    files: list[Path] = []
    sessions_dir = ds_dir / "sessions"
    if sessions_dir.is_dir():
        files.extend(sorted(sessions_dir.rglob("*.jsonl")))
    hist = ds_dir / "history.jsonl"
    if hist.is_file():
        files.append(hist)

    for path in files:
        sid = path.stem
        timestamps: list[datetime] = []
        prompts: list[PromptRecord] = []
        token_records: list[TokenUsageRecord] = []
        has_planning = False
        for obj in iter_jsonl(path):
            ts = parse_timestamp(obj.get("timestamp") or obj.get("ts"))
            if ts is None:
                continue
            timestamps.append(ts)
            role = str(obj.get("role") or "user").lower()
            text = extract_text_from_content(obj.get("content") or obj.get("text") or "")
            if role == "user" and text and not is_system_wrapper_prompt(text):
                if detect_planning_text(text):
                    has_planning = True
                prompts.append(PromptRecord(ts, text, "deepseek_cli", sid))
                est = estimate_tokens_from_text(text)
                token_records.append(
                    TokenUsageRecord(
                        timestamp=ts,
                        tool="deepseek_cli",
                        session_id=sid,
                        model="deepseek",
                        input_tokens=est,
                        output_tokens=est * 3,
                        estimated=True,
                    )
                )
        sess = finalize_session(
            session_id=sid,
            tool_id="deepseek_cli",
            timestamps=timestamps,
            prompts=prompts,
            token_records=token_records,
            models_used=["deepseek"] if prompts else [],
            total_assistant_turns=len(prompts),
            has_planning_signal=has_planning,
            year=year,
        )
        if sess is not None:
            sessions.append(sess)

    return ToolScanResult("deepseek_cli", "DeepSeek CLI", True, sessions)
