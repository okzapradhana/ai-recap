"""OpenCode local log parser (~/.local/share/opencode/opencode.db read-only)."""

from __future__ import annotations

import json
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from ..models import PromptRecord, SessionRecord, TokenUsageRecord, ToolScanResult
from ..pricing import is_high_thinking_model
from .common import (
    detect_planning_text,
    finalize_session,
    is_system_wrapper_prompt,
    open_sqlite_readonly,
    parse_timestamp,
)

TOOL_ID = "opencode"
DISPLAY_NAME = "OpenCode"

_SUBAGENT_TOOL_NAMES = frozenset({"task", "subagent", "agent"})


def _extract_model_name(raw) -> str:
    if isinstance(raw, str):
        s = raw.strip()
        if s.startswith("{"):
            try:
                obj = json.loads(s)
                if isinstance(obj, dict):
                    return str(obj.get("id") or obj.get("modelID") or obj.get("model") or "").strip()
            except json.JSONDecodeError:
                pass
        return s
    if isinstance(raw, dict):
        return str(raw.get("id") or raw.get("modelID") or raw.get("model") or "").strip()
    return ""


def parse_opencode(home_dir: Path, year: int = 2026) -> ToolScanResult:
    share_dir = home_dir / ".local" / "share" / "opencode"
    cfg_dir = home_dir / ".config" / "opencode"
    installed = share_dir.exists() or cfg_dir.exists()
    if not installed:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, False, [])

    db_path = share_dir / "opencode.db"
    con = open_sqlite_readonly(db_path)
    if con is None:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, [])

    try:
        tables = {
            r[0]
            for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        session_meta: dict[str, dict] = {}

        if "session" in tables:
            for row in con.execute(
                "SELECT id, parent_id, directory, time_created, time_updated, agent, model, "
                "tokens_input, tokens_output, tokens_reasoning, tokens_cache_read, tokens_cache_write "
                "FROM session"
            ).fetchall():
                sid = str(row[0])
                session_meta[sid] = {
                    "parent_id": row[1],
                    "directory": row[2],
                    "time_created": row[3],
                    "time_updated": row[4],
                    "agent": row[5],
                    "model": row[6],
                    "tokens_input": int(row[7] or 0),
                    "tokens_output": int(row[8] or 0),
                    "tokens_reasoning": int(row[9] or 0),
                    "tokens_cache_read": int(row[10] or 0),
                    "tokens_cache_write": int(row[11] or 0),
                    "source": "v1",
                }

        if "session_v2" in tables:
            for row in con.execute(
                "SELECT id, parent_id, directory, time_created, time_updated, agent, model, "
                "tokens_input, tokens_output, tokens_reasoning, tokens_cache_read, tokens_cache_write "
                "FROM session_v2"
            ).fetchall():
                sid = str(row[0])
                if sid not in session_meta:
                    session_meta[sid] = {
                        "parent_id": row[1],
                        "directory": row[2],
                        "time_created": row[3],
                        "time_updated": row[4],
                        "agent": row[5],
                        "model": row[6],
                        "tokens_input": int(row[7] or 0),
                        "tokens_output": int(row[8] or 0),
                        "tokens_reasoning": int(row[9] or 0),
                        "tokens_cache_read": int(row[10] or 0),
                        "tokens_cache_write": int(row[11] or 0),
                        "source": "v2",
                    }

        # Group part text and tool names by message_id (never read part step-finish tokens!)
        part_texts_by_msg: dict[str, list[str]] = defaultdict(list)
        subagent_spawns_by_sess: dict[str, int] = defaultdict(int)
        if "part" in tables:
            for msg_id, sid, pdata in con.execute("SELECT message_id, session_id, data FROM part").fetchall():
                if not pdata:
                    continue
                try:
                    po = json.loads(pdata)
                except json.JSONDecodeError:
                    continue
                if not isinstance(po, dict):
                    continue
                ptype = po.get("type")
                if ptype == "text" and isinstance(po.get("text"), str):
                    part_texts_by_msg[str(msg_id)].append(po["text"])
                elif ptype == "tool" and str(po.get("tool") or "").lower() in _SUBAGENT_TOOL_NAMES:
                    subagent_spawns_by_sess[str(sid)] += 1

        messages_by_sess: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
        if "message" in tables:
            for mid, sid, tc, mdata in con.execute(
                "SELECT id, session_id, time_created, data FROM message ORDER BY time_created ASC"
            ).fetchall():
                messages_by_sess[str(sid)].append((str(mid), tc, mdata))

        v2_messages_by_sess: dict[str, list[tuple[str, int, str]]] = defaultdict(list)
        if "session_message" in tables:
            for mtype, sid, tc, mdata in con.execute(
                "SELECT type, session_id, time_created, data FROM session_message ORDER BY time_created ASC"
            ).fetchall():
                v2_messages_by_sess[str(sid)].append((str(mtype), tc, mdata))

        sessions: list[SessionRecord] = []
        for sid, meta in session_meta.items():
            timestamps: list[datetime] = []
            prompts: list[PromptRecord] = []
            token_records: list[TokenUsageRecord] = []
            models_used: list[str] = []
            high_thinking_turns = 0
            total_assistant_turns = 0
            has_planning = str(meta.get("agent") or "").lower() == "plan"
            subagent_spawns = subagent_spawns_by_sess.get(sid, 0)
            is_subagent = bool(meta.get("parent_id"))

            t_start = parse_timestamp(meta.get("time_created"))
            t_end = parse_timestamp(meta.get("time_updated"))
            if t_start:
                timestamps.append(t_start)
            if t_end:
                timestamps.append(t_end)

            if sid in messages_by_sess:
                for mid, tc, mdata in messages_by_sess[sid]:
                    ts = parse_timestamp(tc) or t_start
                    if ts:
                        timestamps.append(ts)
                    try:
                        mo = json.loads(mdata) if mdata else {}
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(mo, dict):
                        continue
                    role = mo.get("role")
                    agent = str(mo.get("agent") or "").lower()
                    if agent == "plan":
                        has_planning = True

                    if role == "user" and ts:
                        text = "\n".join(part_texts_by_msg.get(mid, [])).strip()
                        if text and not is_system_wrapper_prompt(text):
                            if detect_planning_text(text):
                                has_planning = True
                            prompts.append(PromptRecord(ts, text, TOOL_ID, sid))
                    elif role == "assistant" and ts:
                        model = _extract_model_name(mo.get("modelID") or mo.get("model")) or "deepseek-v4.1-flash-free"
                        variant = str(mo.get("variant") or "").strip()
                        tokens = mo.get("tokens") if isinstance(mo.get("tokens"), dict) else {}
                        cache = tokens.get("cache") if isinstance(tokens.get("cache"), dict) else {}
                        inp = int(tokens.get("input") or 0)
                        out = int(tokens.get("output") or 0)
                        reasoning = int(tokens.get("reasoning") or 0)
                        c_read = int(cache.get("read") or 0)
                        c_write = int(cache.get("write") or 0)

                        total_assistant_turns += 1
                        models_used.append(model)
                        if is_high_thinking_model(model, effort=variant, reasoning_tokens=reasoning):
                            high_thinking_turns += 1

                        if inp or out or c_read or c_write or reasoning:
                            token_records.append(
                                TokenUsageRecord(
                                    timestamp=ts,
                                    tool=TOOL_ID,
                                    session_id=sid,
                                    model=model,
                                    input_tokens=inp,
                                    output_tokens=out + reasoning,
                                    cache_write_tokens=c_write,
                                    cache_read_tokens=c_read,
                                    estimated=False,
                                    reasoning_tokens=reasoning,
                                    effort=variant or None,
                                )
                            )
            elif sid in v2_messages_by_sess:
                for mtype, tc, mdata in v2_messages_by_sess[sid]:
                    ts = parse_timestamp(tc) or t_start
                    if ts:
                        timestamps.append(ts)
                    try:
                        mo = json.loads(mdata) if mdata else {}
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(mo, dict):
                        continue
                    if str(mo.get("agent") or "").lower() == "plan":
                        has_planning = True
                    if mtype == "user" and ts:
                        text = str(mo.get("text") or "").strip()
                        if text and not is_system_wrapper_prompt(text):
                            if detect_planning_text(text):
                                has_planning = True
                            prompts.append(PromptRecord(ts, text, TOOL_ID, sid))
                    elif mtype == "assistant" and ts:
                        model_obj = mo.get("model") if isinstance(mo.get("model"), dict) else {}
                        model = _extract_model_name(model_obj or meta.get("model")) or "deepseek-v4.1-flash-free"
                        variant = str(model_obj.get("variant") or "").strip()
                        total_assistant_turns += 1
                        models_used.append(model)
                        if is_high_thinking_model(model, effort=variant):
                            high_thinking_turns += 1

                # Attach session_v2 aggregated tokens once (no per-message tokens in session_message)
                inp = meta["tokens_input"]
                out = meta["tokens_output"]
                reasoning = meta["tokens_reasoning"]
                c_read = meta["tokens_cache_read"]
                c_write = meta["tokens_cache_write"]
                if (inp or out or c_read or c_write or reasoning) and t_start:
                    fallback_model = (models_used[0] if models_used else _extract_model_name(meta.get("model"))) or "deepseek-v4.1-flash-free"
                    token_records.append(
                        TokenUsageRecord(
                            timestamp=t_start,
                            tool=TOOL_ID,
                            session_id=sid,
                            model=fallback_model,
                            input_tokens=inp,
                            output_tokens=out + reasoning,
                            cache_write_tokens=c_write,
                            cache_read_tokens=c_read,
                            estimated=False,
                            reasoning_tokens=reasoning,
                        )
                    )

            sess = finalize_session(
                session_id=sid,
                tool_id=TOOL_ID,
                timestamps=timestamps,
                prompts=prompts,
                token_records=token_records,
                models_used=models_used,
                cwd=meta.get("directory"),
                high_thinking_turns=high_thinking_turns,
                total_assistant_turns=total_assistant_turns,
                has_planning_signal=has_planning,
                subagent_spawns=subagent_spawns,
                is_subagent_session=is_subagent,
                year=year,
            )
            if sess is not None:
                sessions.append(sess)

        return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, sessions)
    except sqlite3.Error:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, [])
    finally:
        con.close()
