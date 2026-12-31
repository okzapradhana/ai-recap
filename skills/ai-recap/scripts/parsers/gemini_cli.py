"""Gemini CLI local log parser (~/.gemini/tmp/*/chats/*.json)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from ..models import PromptRecord, SessionRecord, TokenUsageRecord, ToolScanResult
from ..pricing import is_high_thinking_model
from .common import (
    detect_planning_text,
    estimate_tokens_from_text,
    extract_text_from_content,
    finalize_session,
    is_system_wrapper_prompt,
    parse_timestamp,
)

TOOL_ID = "gemini_cli"
DISPLAY_NAME = "Gemini CLI"


def parse_gemini_cli(home_dir: Path, year: int = 2026) -> ToolScanResult:
    tmp_dir = home_dir / ".gemini" / "tmp"
    installed = tmp_dir.exists()
    if not installed:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, False, [])

    sessions: list[SessionRecord] = []
    for json_path in sorted(tmp_dir.glob("*/chats/*.json")):
        sess = _parse_chat_json(json_path, year)
        if sess is not None:
            sessions.append(sess)

    return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, sessions)


def _parse_chat_json(path: Path, year: int) -> SessionRecord | None:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            obj = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(obj, dict):
        return None

    sid = str(obj.get("sessionId") or path.stem).strip()
    timestamps: list[datetime] = []
    for key in ("startTime", "lastUpdated"):
        ts = parse_timestamp(obj.get(key))
        if ts is not None:
            timestamps.append(ts)

    prompts: list[PromptRecord] = []
    token_records: list[TokenUsageRecord] = []
    models_used: list[str] = []
    high_thinking_turns = 0
    total_assistant_turns = 0
    has_planning = False

    for msg in obj.get("messages") or []:
        if not isinstance(msg, dict):
            continue
        ts = parse_timestamp(msg.get("timestamp"))
        if ts is not None:
            timestamps.append(ts)
        else:
            ts = timestamps[0] if timestamps else None
        if ts is None:
            continue

        mtype = str(msg.get("type") or "").lower()
        text = extract_text_from_content(msg.get("content"))

        if mtype == "user":
            if text and not is_system_wrapper_prompt(text):
                if detect_planning_text(text):
                    has_planning = True
                prompts.append(PromptRecord(ts, text, TOOL_ID, sid))
        elif mtype in ("gemini", "model", "assistant"):
            model = str(msg.get("model") or "gemini-2.5-flash").strip()
            total_assistant_turns += 1
            models_used.append(model)
            tokens = msg.get("tokens")
            if isinstance(tokens, dict):
                raw_in = int(tokens.get("input") or 0)
                cached = int(tokens.get("cached") or 0)
                out_tok = int(tokens.get("output") or 0)
                thoughts = int(tokens.get("thoughts") or 0)
                uncached_in = max(0, raw_in - cached) if raw_in >= cached else raw_in
                if is_high_thinking_model(model, reasoning_tokens=thoughts):
                    high_thinking_turns += 1
                token_records.append(
                    TokenUsageRecord(
                        timestamp=ts,
                        tool=TOOL_ID,
                        session_id=sid,
                        model=model,
                        input_tokens=uncached_in,
                        output_tokens=out_tok + thoughts,
                        cache_write_tokens=0,
                        cache_read_tokens=cached,
                        estimated=False,
                        reasoning_tokens=thoughts,
                    )
                )
            elif text:
                est_out = estimate_tokens_from_text(text)
                token_records.append(
                    TokenUsageRecord(
                        timestamp=ts,
                        tool=TOOL_ID,
                        session_id=sid,
                        model=model,
                        input_tokens=est_out,
                        output_tokens=est_out,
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
        high_thinking_turns=high_thinking_turns,
        total_assistant_turns=total_assistant_turns,
        has_planning_signal=has_planning,
        year=year,
    )
