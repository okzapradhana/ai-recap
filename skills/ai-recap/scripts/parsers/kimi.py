"""Kimi local log parser (~/.kimi/sessions and ~/.kimi/user-history)."""

from __future__ import annotations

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

TOOL_ID = "kimi"
DISPLAY_NAME = "Kimi"


def parse_kimi(home_dir: Path, year: int = 2026) -> ToolScanResult:
    kimi_dir = home_dir / ".kimi"
    installed = kimi_dir.exists()
    if not installed:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, False, [])

    sessions: list[SessionRecord] = []
    sessions_dir = kimi_dir / "sessions"
    if sessions_dir.is_dir():
        for jsonl_path in sorted(sessions_dir.glob("*/*/context.jsonl")):
            sess = _parse_context_jsonl(jsonl_path, year)
            if sess is not None:
                sessions.append(sess)

        # Fallback to wire.jsonl when no context.jsonl yielded data for a session dir
        seen_ids = {s.session_id for s in sessions}
        for wire_path in sorted(sessions_dir.glob("*/*/wire.jsonl")):
            sid = wire_path.parent.name
            if sid in seen_ids:
                continue
            sess = _parse_context_jsonl(wire_path, year)
            if sess is not None:
                sessions.append(sess)

    return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, sessions)


def _parse_context_jsonl(path: Path, year: int) -> SessionRecord | None:
    if not path.is_file() or path.stat().st_size == 0:
        return None

    sid = path.parent.name
    timestamps: list[datetime] = []
    prompts: list[PromptRecord] = []
    token_records: list[TokenUsageRecord] = []
    models_used: list[str] = []
    total_assistant_turns = 0
    has_planning = False

    for obj in iter_jsonl(path):
        ts = parse_timestamp(obj.get("timestamp") or obj.get("ts"))
        if ts is not None:
            timestamps.append(ts)
        else:
            ts = timestamps[-1] if timestamps else None

        role = str(obj.get("role") or "").lower()
        text = extract_text_from_content(obj.get("content") or obj.get("text") or "")

        if role == "user" and ts is not None and text and not is_system_wrapper_prompt(text):
            if detect_planning_text(text):
                has_planning = True
            prompts.append(PromptRecord(ts, text, TOOL_ID, sid))
        elif role == "assistant" and ts is not None:
            model = str(obj.get("model") or "kimi-k2.5").strip()
            total_assistant_turns += 1
            models_used.append(model)
            tok_count = obj.get("token_count")
            if isinstance(tok_count, (int, float)) and tok_count > 0:
                token_records.append(
                    TokenUsageRecord(
                        timestamp=ts,
                        tool=TOOL_ID,
                        session_id=sid,
                        model=model,
                        input_tokens=int(tok_count),
                        output_tokens=0,
                        estimated=False,
                    )
                )
            elif text:
                est = estimate_tokens_from_text(text)
                token_records.append(
                    TokenUsageRecord(
                        timestamp=ts,
                        tool=TOOL_ID,
                        session_id=sid,
                        model=model,
                        input_tokens=est,
                        output_tokens=est,
                        estimated=True,
                    )
                )

    return finalize_session(
        session_id=sid,
        tool_id=TOOL_ID,
        timestamps=timestamps,
        prompts=prompts,
        token_records=token_records,
        models_used=models_used,
        total_assistant_turns=total_assistant_turns,
        has_planning_signal=has_planning,
        year=year,
    )
