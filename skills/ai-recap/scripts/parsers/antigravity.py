"""Antigravity local log parser (~/.gemini/antigravity/brain and conversation_summaries.db)."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from ..models import PromptRecord, SessionRecord, TokenUsageRecord, ToolScanResult
from ..pricing import is_high_thinking_model
from .common import (
    detect_planning_text,
    finalize_session,
    is_system_wrapper_prompt,
    iter_jsonl,
    open_sqlite_readonly,
    parse_timestamp,
    uri_to_path_str,
)

TOOL_ID = "antigravity"
DISPLAY_NAME = "Antigravity"

_USER_REQUEST_RE = re.compile(r"<USER_REQUEST>\s*([\s\S]*?)\s*</USER_REQUEST>", re.IGNORECASE)
_SUBAGENT_TOOLS = frozenset({"invoke_subagent", "swarm", "run_workflow"})


def _load_summary_metadata(db_path: Path) -> dict[str, dict]:
    meta: dict[str, dict] = {}
    con = open_sqlite_readonly(db_path)
    if con is None:
        return meta
    try:
        rows = con.execute(
            "SELECT conversation_id, workspace_uris, parent_conversation_id FROM conversation_summaries"
        ).fetchall()
        for conv_id, ws_uris, parent_id in rows:
            cwd = None
            if isinstance(ws_uris, str) and ws_uris.strip():
                try:
                    parsed = json.loads(ws_uris)
                    if isinstance(parsed, list) and parsed:
                        cwd = uri_to_path_str(str(parsed[0]))
                except json.JSONDecodeError:
                    cwd = uri_to_path_str(ws_uris)
            meta[str(conv_id)] = {
                "cwd": cwd,
                "parent_id": parent_id,
            }
    except sqlite3.Error:
        pass
    finally:
        con.close()
    return meta


def parse_antigravity(home_dir: Path, year: int = 2026) -> ToolScanResult:
    ag_dir = home_dir / ".gemini" / "antigravity"
    installed = ag_dir.exists()
    if not installed:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, False, [])

    summary_meta = _load_summary_metadata(ag_dir / "conversation_summaries.db")
    brain_dir = ag_dir / "brain"
    sessions: list[SessionRecord] = []

    if brain_dir.is_dir():
        for conv_dir in sorted(brain_dir.iterdir()):
            if not conv_dir.is_dir():
                continue
            tx_path = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
            if not tx_path.is_file():
                continue
            conv_id = conv_dir.name
            meta = summary_meta.get(conv_id, {})
            sess = _parse_transcript(tx_path, conv_id, meta, year)
            if sess is not None:
                sessions.append(sess)

    return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, sessions)


def _strip_user_request_tag(text: str) -> str:
    m = _USER_REQUEST_RE.search(text)
    if m:
        return m.group(1).strip()
    return text.strip()


def _parse_transcript(
    path: Path,
    conv_id: str,
    meta: dict,
    year: int,
) -> SessionRecord | None:
    timestamps: list[datetime] = []
    prompts: list[PromptRecord] = []
    token_records: list[TokenUsageRecord] = []
    models_used: list[str] = []
    high_thinking_turns = 0
    total_assistant_turns = 0
    has_planning = False
    subagent_spawns = 0
    is_subagent = bool(meta.get("parent_id"))

    for obj in iter_jsonl(path):
        ts = parse_timestamp(obj.get("created_at") or obj.get("timestamp"))
        if ts is not None:
            timestamps.append(ts)

        row_type = obj.get("type")
        if row_type == "USER_INPUT" and ts is not None:
            raw_content = str(obj.get("content") or "")
            text = _strip_user_request_tag(raw_content)
            if text and not is_system_wrapper_prompt(text):
                if detect_planning_text(text):
                    has_planning = True
                prompts.append(PromptRecord(ts, text, TOOL_ID, conv_id))

        elif row_type == "PLANNER_RESPONSE" and ts is not None:
            model = str(obj.get("model") or "gemini-4-neon-high").strip()
            total_assistant_turns += 1
            models_used.append(model)

            has_thinking = bool(obj.get("thinking"))
            if is_high_thinking_model(model, has_thinking_block=has_thinking):
                high_thinking_turns += 1

            # Verified: Antigravity input_tokens are ALREADY uncached
            inp = int(obj.get("input_tokens") or 0)
            c_read = int(obj.get("cache_read_tokens") or 0)
            out = int(obj.get("output_tokens") or 0)
            if inp or c_read or out:
                token_records.append(
                    TokenUsageRecord(
                        timestamp=ts,
                        tool=TOOL_ID,
                        session_id=conv_id,
                        model=model,
                        input_tokens=inp,
                        output_tokens=out,
                        cache_write_tokens=0,
                        cache_read_tokens=c_read,
                        estimated=False,
                    )
                )

            for tc in obj.get("tool_calls") or []:
                if not isinstance(tc, dict):
                    continue
                tname = str(tc.get("name") or "")
                if tname in _SUBAGENT_TOOLS:
                    subagent_spawns += 1
                if tname == "exit_plan_mode":
                    has_planning = True
                args = tc.get("args") or tc.get("arguments")
                if isinstance(args, dict):
                    for val in args.values():
                        if isinstance(val, str) and detect_planning_text(val):
                            has_planning = True
                            break

    return finalize_session(
        session_id=conv_id,
        tool_id=TOOL_ID,
        timestamps=timestamps,
        prompts=prompts,
        token_records=token_records,
        models_used=models_used,
        cwd=meta.get("cwd"),
        high_thinking_turns=high_thinking_turns,
        total_assistant_turns=total_assistant_turns,
        has_planning_signal=has_planning,
        subagent_spawns=subagent_spawns,
        is_subagent_session=is_subagent,
        year=year,
    )
