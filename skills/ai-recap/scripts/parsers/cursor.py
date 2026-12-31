"""Cursor local log parser (~/.cursor and Cursor Application Support)."""

from __future__ import annotations

import json
import sqlite3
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
    open_sqlite_readonly,
    parse_timestamp,
)

TOOL_ID = "cursor"
DISPLAY_NAME = "Cursor"

def _decode_object(value) -> dict:
    try:
        raw = json.loads(value)
        return raw if isinstance(raw, dict) else {}
    except (TypeError, ValueError):
        return {}


def parse_cursor(home_dir: Path, year: int = 2026) -> ToolScanResult:
    dot_cursor = home_dir / ".cursor"
    app_support = home_dir / "Library" / "Application Support" / "Cursor"
    linux_cfg = home_dir / ".config" / "Cursor"
    installed = dot_cursor.exists() or app_support.exists() or linux_cfg.exists()
    if not installed:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, False, [])

    sessions: list[SessionRecord] = []
    seen_ids: set[str] = set()

    # 1. Agent transcripts (JSONL / JSON)
    projects_dir = dot_cursor / "projects"
    if projects_dir.is_dir():
        for tx_file in sorted(projects_dir.glob("*/agent-transcripts/*")):
            if not tx_file.is_file():
                continue
            if tx_file.suffix == ".jsonl":
                sess = _parse_transcript_jsonl(tx_file, year)
                if sess is not None and sess.session_id not in seen_ids:
                    seen_ids.add(sess.session_id)
                    sessions.append(sess)

    # Composer titles and entries with empty headers are metadata, not prompts.
    for base in (app_support, linux_cfg):
        state_db = base / "User" / "globalStorage" / "state.vscdb"
        con = open_sqlite_readonly(state_db)
        if con is None:
            continue
        try:
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_schema")}
            if "cursorDiskKV" not in tables:
                continue
            rows = con.execute(
                "SELECT key, value FROM cursorDiskKV WHERE key LIKE 'composerData:%' AND value IS NOT NULL"
            )
            for key, value in rows:
                sid = key.split(":", 1)[1]
                if sid in seen_ids:
                    continue
                obj = _decode_object(value)
                start = parse_timestamp(obj.get("createdAt"))
                if start is None:
                    continue
                messages = []
                for header in obj.get("fullConversationHeadersOnly") or []:
                    bubble = header.get("bubbleId") if isinstance(header, dict) else None
                    if bubble:
                        item = con.execute("SELECT value FROM cursorDiskKV WHERE key = ?", (f"bubbleId:{sid}:{bubble}",)).fetchone()
                        if item:
                            messages.append(_decode_object(item[0]))
                prompts = []
                timestamps = [start]
                turns = 0
                models = []
                for msg in messages:
                    ts = parse_timestamp(msg.get("createdAt")) or start
                    timestamps.append(ts)
                    text = str(msg.get("text") or "").strip()
                    if msg.get("type") == 1 and text and not is_system_wrapper_prompt(text):
                        prompts.append(PromptRecord(ts, text, TOOL_ID, sid))
                    if msg.get("type") == 2 and text:
                        turns += 1
                        if isinstance(msg.get("model"), str):
                            models.append(msg["model"])
                if not prompts:
                    text = str(obj.get("text") or "").strip()
                    if text and not is_system_wrapper_prompt(text):
                        prompts.append(PromptRecord(start, text, TOOL_ID, sid))
                session = finalize_session(
                    session_id=sid, tool_id=TOOL_ID, timestamps=timestamps,
                    prompts=prompts, token_records=[], models_used=models,
                    total_assistant_turns=turns,
                    has_planning_signal=any(detect_planning_text(prompt.text) for prompt in prompts),
                    year=year,
                )
                if session:
                    seen_ids.add(sid)
                    sessions.append(session)
        except sqlite3.Error:
            pass
        finally:
            con.close()

    return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, sessions)


def _parse_transcript_jsonl(path: Path, year: int) -> SessionRecord | None:
    sid = path.stem
    timestamps: list[datetime] = []
    prompts: list[PromptRecord] = []
    token_records: list[TokenUsageRecord] = []
    total_assistant_turns = 0
    has_planning = False

    for obj in iter_jsonl(path):
        ts = parse_timestamp(obj.get("timestamp") or obj.get("ts"))
        if ts is not None:
            timestamps.append(ts)
        else:
            ts = timestamps[-1] if timestamps else None
        role = str(obj.get("role") or obj.get("type") or "").lower()
        text = extract_text_from_content(obj.get("text") or obj.get("content") or "")
        if role == "user" and ts is not None and text and not is_system_wrapper_prompt(text):
            if detect_planning_text(text):
                has_planning = True
            prompts.append(PromptRecord(ts, text, TOOL_ID, sid))
            est = estimate_tokens_from_text(text)
            token_records.append(
                TokenUsageRecord(
                    timestamp=ts,
                    tool=TOOL_ID,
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
                        tool=TOOL_ID,
                        session_id=sid,
                        model="claude-sonnet",
                        input_tokens=0,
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
        models_used=["claude-sonnet"] if total_assistant_turns else [],
        total_assistant_turns=total_assistant_turns,
        has_planning_signal=has_planning,
        year=year,
    )
