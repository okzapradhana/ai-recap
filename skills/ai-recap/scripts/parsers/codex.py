"""Codex local log parser (~/.codex/sessions, archived_sessions, SQLite, and history.jsonl)."""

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
    estimate_tokens_from_text,
    extract_text_from_content,
    finalize_session,
    is_system_wrapper_prompt,
    iter_jsonl,
    in_year_local,
    open_sqlite_readonly,
    parse_timestamp,
)

TOOL_ID = "codex"
DISPLAY_NAME = "Codex"


def _iter_rollout_files(codex_dir: Path) -> list[Path]:
    files: list[Path] = []
    for sub in ("sessions", "archived_sessions"):
        sub_dir = codex_dir / sub
        if not sub_dir.is_dir():
            continue
        for pat in ("*.jsonl", "*.jsonl.zst"):
            files.extend(sub_dir.rglob(pat))
    # Sort plain .jsonl before .jsonl.zst so uncompressed wins if both somehow exist
    return sorted(set(files), key=lambda p: (p.name.endswith(".zst"), p.as_posix()))


def _load_sqlite_threads_meta(codex_dir: Path) -> dict[str, dict]:
    state_db = codex_dir / "state_5.sqlite"
    meta: dict[str, dict] = {}
    con = open_sqlite_readonly(state_db)
    if con is None:
        return meta
    try:
        cols = {
            r[1] for r in con.execute("PRAGMA table_info(threads)").fetchall()
        }
        want = [
            c
            for c in (
                "id",
                "created_at",
                "updated_at",
                "source",
                "cwd",
                "git_origin_url",
                "tokens_used",
                "model",
                "reasoning_effort",
                "first_user_message",
            )
            if c in cols
        ]
        if "id" not in want:
            return meta
        sql = f"SELECT {', '.join(want)} FROM threads"
        for row in con.execute(sql).fetchall():
            rec = dict(zip(want, row))
            sid = str(rec.get("id") or "").strip()
            if sid:
                meta[sid] = rec
    except sqlite3.Error:
        pass
    finally:
        con.close()
    return meta


def _parse_sqlite_fallback_sessions(
    codex_dir: Path,
    threads_meta: dict[str, dict],
    seen_session_ids: set[str],
    year: int,
) -> list[SessionRecord]:
    missing = {sid: rec for sid, rec in threads_meta.items() if sid not in seen_session_ids}
    if not missing:
        return []

    hist_con = open_sqlite_readonly(codex_dir / "thread_history_1.sqlite")
    turns_by_thread: dict[str, list[tuple]] = defaultdict(list)
    items_by_thread: dict[str, list[tuple]] = defaultdict(list)
    if hist_con is not None:
        try:
            tables = {
                r[0]
                for r in hist_con.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if "thread_turns" in tables:
                for tid, started_at, completed_at in hist_con.execute(
                    "SELECT thread_id, started_at, completed_at FROM thread_turns"
                ).fetchall():
                    if tid in missing:
                        turns_by_thread[tid].append((started_at, completed_at))
            if "thread_items" in tables:
                for tid, created_at_ms, item_type, item_json in hist_con.execute(
                    "SELECT thread_id, created_at_ms, item_type, item_json FROM thread_items "
                    "WHERE item_type IN ('userMessage', 'plan', 'collabAgentToolCall', 'subAgentActivity')"
                ).fetchall():
                    if tid in missing:
                        items_by_thread[tid].append((created_at_ms, item_type, item_json))
        except sqlite3.Error:
            pass
        finally:
            hist_con.close()

    fallback_sessions: list[SessionRecord] = []
    for sid, rec in missing.items():
        created_ts = parse_timestamp(rec.get("created_at"))
        updated_ts = parse_timestamp(rec.get("updated_at"))
        timestamps: list[datetime] = []
        if created_ts is not None:
            timestamps.append(created_ts)
        if updated_ts is not None:
            timestamps.append(updated_ts)
        for st_v, cp_v in turns_by_thread.get(sid, ()):
            st_ts = parse_timestamp(st_v)
            cp_ts = parse_timestamp(cp_v)
            if st_ts is not None:
                timestamps.append(st_ts)
            if cp_ts is not None:
                timestamps.append(cp_ts)

        prompts: list[PromptRecord] = []
        has_planning = False
        subagent_spawns = 0
        for c_ms, item_type, item_json in items_by_thread.get(sid, ()):
            ts = parse_timestamp(c_ms) or created_ts or updated_ts
            if ts is not None:
                timestamps.append(ts)
            if item_type == "plan":
                has_planning = True
            elif item_type in ("collabAgentToolCall", "subAgentActivity"):
                subagent_spawns += 1
            elif item_type == "userMessage" and ts is not None and item_json:
                try:
                    obj = json.loads(item_json)
                except (json.JSONDecodeError, TypeError):
                    continue
                text = extract_text_from_content(obj.get("content"))
                if text and not is_system_wrapper_prompt(text):
                    if detect_planning_text(text):
                        has_planning = True
                    prompts.append(PromptRecord(ts, text, TOOL_ID, sid))

        if not prompts:
            first_msg = str(rec.get("first_user_message") or "").strip()
            ts0 = created_ts or updated_ts
            if first_msg and ts0 is not None and not is_system_wrapper_prompt(first_msg):
                if detect_planning_text(first_msg):
                    has_planning = True
                prompts.append(PromptRecord(ts0, first_msg, TOOL_ID, sid))

        model = str(rec.get("model") or "gpt-5-codex").strip() or "gpt-5-codex"
        effort = str(rec.get("reasoning_effort") or "").strip() or None
        source = str(rec.get("source") or "")
        is_subagent = "subagent" in source.lower()
        tokens_used = max(0, int(rec.get("tokens_used") or 0))
        turn_count = max(len(turns_by_thread.get(sid, ())), 1 if tokens_used > 0 else 0)
        token_records: list[TokenUsageRecord] = []
        models_used: list[str] = []
        high_thinking_turns = 0

        if tokens_used > 0:
            ts_tok = updated_ts or created_ts
            if ts_tok is not None:
                # Conservative split when only aggregate tokens_used survives without rollout file
                est_cached = int(tokens_used * 0.72)
                est_out = int(tokens_used * 0.06)
                est_in = max(0, tokens_used - est_cached - est_out)
                token_records.append(
                    TokenUsageRecord(
                        timestamp=ts_tok,
                        tool=TOOL_ID,
                        session_id=sid,
                        model=model,
                        input_tokens=est_in,
                        output_tokens=est_out,
                        cache_write_tokens=0,
                        cache_read_tokens=est_cached,
                        estimated=True,
                        effort=effort,
                    )
                )
                models_used.extend([model] * max(1, turn_count))
                if is_high_thinking_model(model, effort=effort):
                    high_thinking_turns = max(1, turn_count)

        sess = finalize_session(
            session_id=sid,
            tool_id=TOOL_ID,
            timestamps=timestamps,
            prompts=prompts,
            token_records=token_records,
            models_used=models_used,
            cwd=str(rec.get("cwd") or "").strip() or None,
            git_origin_url=str(rec.get("git_origin_url") or "").strip() or None,
            high_thinking_turns=high_thinking_turns,
            total_assistant_turns=turn_count,
            has_planning_signal=has_planning,
            subagent_spawns=subagent_spawns,
            is_subagent_session=is_subagent,
            year=year,
        )
        if sess is not None:
            seen_session_ids.add(sid)
            fallback_sessions.append(sess)

    return fallback_sessions


def parse_codex(home_dir: Path, year: int = 2026) -> ToolScanResult:
    codex_dir = home_dir / ".codex"
    installed = codex_dir.exists()
    if not installed:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, False, [])

    sessions: list[SessionRecord] = []
    seen_session_ids: set[str] = set()
    threads_meta = _load_sqlite_threads_meta(codex_dir)

    for rollout_path in _iter_rollout_files(codex_dir):
        sess = _parse_session_jsonl(rollout_path, year)
        if sess is not None and sess.session_id not in seen_session_ids:
            seen_session_ids.add(sess.session_id)
            sessions.append(sess)

    # SQLite fallback for threads whose rollout file was pruned or zstd is unavailable
    if threads_meta:
        sessions.extend(
            _parse_sqlite_fallback_sessions(codex_dir, threads_meta, seen_session_ids, year)
        )

    history_path = codex_dir / "history.jsonl"
    if history_path.is_file():
        grouped: dict[str, list[dict]] = defaultdict(list)
        for obj in iter_jsonl(history_path):
            sid = str(obj.get("session_id") or obj.get("sessionId") or "").strip()
            if not sid or sid in seen_session_ids:
                continue
            grouped[sid].append(obj)

        for sid, entries in grouped.items():
            timestamps: list[datetime] = []
            prompts: list[PromptRecord] = []
            token_records: list[TokenUsageRecord] = []
            has_planning = False
            meta_row = threads_meta.get(sid) or {}

            for obj in entries:
                ts = parse_timestamp(obj.get("ts") or obj.get("timestamp"))
                if ts is None:
                    continue
                timestamps.append(ts)
                text = str(obj.get("text") or "").strip()
                if text and not is_system_wrapper_prompt(text):
                    if detect_planning_text(text):
                        has_planning = True
                    prompts.append(PromptRecord(ts, text, TOOL_ID, sid))
                    est_in = estimate_tokens_from_text(text)
                    token_records.append(
                        TokenUsageRecord(
                            timestamp=ts,
                            tool=TOOL_ID,
                            session_id=sid,
                            model=str(meta_row.get("model") or "gpt-5-codex"),
                            input_tokens=est_in,
                            output_tokens=est_in * 3,
                            estimated=True,
                        )
                    )

            model_fb = str(meta_row.get("model") or "gpt-5-codex")
            sess = finalize_session(
                session_id=sid,
                tool_id=TOOL_ID,
                timestamps=timestamps,
                prompts=prompts,
                token_records=[],
                models_used=[],
                cwd=str(meta_row.get("cwd") or "").strip() or None,
                git_origin_url=str(meta_row.get("git_origin_url") or "").strip() or None,
                total_assistant_turns=0,
                has_planning_signal=has_planning,
                year=year,
            )
            if sess is not None:
                seen_session_ids.add(sid)
                sessions.append(sess)

    return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, sessions)


def _parse_session_jsonl(path: Path, year: int) -> SessionRecord | None:
    session_id = path.name.replace(".jsonl.zst", "").replace(".jsonl", "")
    cwd: str | None = None
    git_origin_url: str | None = None
    current_model = "gpt-5-codex"
    current_effort: str | None = None

    timestamps: list[datetime] = []
    prompts: list[PromptRecord] = []
    seen_prompt_keys: list[tuple[datetime, str]] = []
    token_records: list[TokenUsageRecord] = []
    seen_response_ids: set[str] = set()
    tc_records: list[tuple[datetime, str, str | None, dict]] = []
    last_cum_key = (0, 0, 0, 0, 0)
    usage_keys = ("input_tokens", "output_tokens", "cached_input_tokens", "cache_write_input_tokens", "reasoning_output_tokens")
    spawn_calls = set()
    spawn_finishes = set()

    models_used: list[str] = []
    high_thinking_turns = 0
    total_assistant_turns = 0
    has_planning = False
    has_first_edit = False
    is_subagent_session = False

    def _unwrap_codex_prompt(text: str) -> str:
        raw = text.strip()
        marker = "## My request for Codex:"
        idx = raw.find(marker)
        if idx != -1:
            after = raw[idx + len(marker) :].strip()
            return after
        return raw

    def _add_prompt(ts: datetime, text: str) -> None:
        nonlocal has_planning
        if not text:
            return
        unwrapped = _unwrap_codex_prompt(text)
        if not unwrapped or is_system_wrapper_prompt(unwrapped):
            return
        # Deduplicate event_msg user_message vs response_item message within 2 seconds
        for prev_ts, prev_text in seen_prompt_keys[-5:]:
            if prev_text == unwrapped and abs((ts - prev_ts).total_seconds()) <= 2.0:
                return
        seen_prompt_keys.append((ts, unwrapped))
        if not has_first_edit and detect_planning_text(unwrapped):
            has_planning = True
        prompts.append(PromptRecord(ts, unwrapped, TOOL_ID, session_id))

    for obj in iter_jsonl(path):
        ts = parse_timestamp(obj.get("timestamp"))
        if ts is not None:
            timestamps.append(ts)

        row_type = obj.get("type")
        in_year = ts is not None and in_year_local(ts, year)
        payload = obj.get("payload") if isinstance(obj.get("payload"), dict) else {}

        if row_type == "session_meta":
            sid = payload.get("session_id") or payload.get("id")
            if isinstance(sid, str) and sid.strip():
                session_id = sid.strip()
            if isinstance(payload.get("cwd"), str) and payload["cwd"].strip():
                cwd = payload["cwd"].strip()
            git_info = payload.get("git")
            if isinstance(git_info, dict):
                repo_url = git_info.get("repository_url")
                if isinstance(repo_url, str) and repo_url.strip():
                    git_origin_url = repo_url.strip()
            src = payload.get("source")
            if (isinstance(src, dict) and "subagent" in src) or (
                isinstance(src, str) and "subagent" in src.lower()
            ):
                is_subagent_session = True

        elif row_type == "turn_context":
            if isinstance(payload.get("model"), str) and payload["model"].strip():
                current_model = payload["model"].strip()
            if isinstance(payload.get("effort"), str) and payload["effort"].strip():
                current_effort = payload["effort"].strip()
            if isinstance(payload.get("cwd"), str) and payload["cwd"].strip() and not cwd:
                cwd = payload["cwd"].strip()
            collab = payload.get("collaboration_mode") or {}
            mode = collab.get("mode") if isinstance(collab, dict) else collab
            if in_year and not has_first_edit and mode == "plan":
                has_planning = True

        elif row_type == "event_msg" and ts is not None:
            ptype = str(payload.get("type") or "")
            if ptype == "user_message":
                text = str(payload.get("message") or payload.get("text") or "").strip()
                _add_prompt(ts, text)
            elif ptype == "token_count":
                info = payload.get("info")
                if isinstance(info, dict):
                    tot = info.get("total_token_usage")
                    if isinstance(tot, dict):
                        cum_key = tuple(int(tot.get(key) or 0) for key in usage_keys)
                        if cum_key != last_cum_key:
                            delta = info.get("last_token_usage")
                            if not isinstance(delta, dict):
                                delta = dict(zip(usage_keys, (
                                    now - before if now >= before else now
                                    for now, before in zip(cum_key, last_cum_key)
                                )))
                            last_cum_key = cum_key
                            if in_year:
                                tc_records.append((ts, current_model, current_effort, delta))
            elif in_year and ptype in {"collab_agent_spawn_end", "collab_agent_spawn_completed"}:
                key = payload.get("call_id") or payload.get("new_thread_id")
                if key and not payload.get("error"):
                    spawn_finishes.add(str(key))

        elif row_type == "response_item" and ts is not None:
            ptype = str(payload.get("type") or "")
            if ptype == "message" and payload.get("role") == "user":
                text = extract_text_from_content(payload.get("content"))
                _add_prompt(ts, text)
            elif ptype in ("function_call", "custom_tool_call"):
                tname = str(payload.get("name") or "").lower()
                args_text = str(payload.get("arguments") or payload.get("input") or "")
                call = payload.get("call_id")
                if in_year and call and (tname.endswith("spawn_agent") or tname.endswith("spawnagent")):
                    spawn_calls.add(str(call))
                if in_year and not has_first_edit and detect_planning_text(args_text):
                    has_planning = True
                if tname.endswith("apply_patch") or tname.endswith("write_file"):
                    has_first_edit = True

        elif row_type == "token_usage_record" and in_year:
            resp_id = str(payload.get("response_id") or "").strip()
            if resp_id and resp_id in seen_response_ids:
                continue
            if resp_id:
                seen_response_ids.add(resp_id)
            usage = payload.get("usage")
            if isinstance(usage, dict):
                model = str(payload.get("model") or current_model).strip()
                raw_in = int(usage.get("input_tokens") or 0)
                cached = int(usage.get("cached_input_tokens") or 0)
                cache_write = int(usage.get("cache_write_input_tokens") or 0)
                out_tok = int(usage.get("output_tokens") or 0)
                reasoning_tok = int(usage.get("reasoning_output_tokens") or 0)
                # OpenAI/Codex input_tokens includes cached_input_tokens
                uncached_in = max(0, raw_in - cached)

                total_assistant_turns += 1
                models_used.append(model)
                if is_high_thinking_model(model, effort=current_effort, reasoning_tokens=reasoning_tok):
                    high_thinking_turns += 1

                token_records.append(
                    TokenUsageRecord(
                        timestamp=ts,
                        tool=TOOL_ID,
                        session_id=session_id,
                        model=model,
                        input_tokens=uncached_in,
                        output_tokens=out_tok,
                        cache_write_tokens=cache_write,
                        cache_read_tokens=cached,
                        estimated=False,
                        reasoning_tokens=reasoning_tok,
                        effort=current_effort,
                    )
                )

    # May-Nov 2026 Codex rollouts emit event_msg token_count deltas without token_usage_record
    if not token_records and tc_records:
        for ts, model, effort, usage in tc_records:
            raw_in = int(usage.get("input_tokens") or 0)
            cached = int(usage.get("cached_input_tokens") or 0)
            cache_write = int(usage.get("cache_write_input_tokens") or 0)
            out_tok = int(usage.get("output_tokens") or 0)
            reasoning_tok = int(usage.get("reasoning_output_tokens") or 0)
            uncached_in = max(0, raw_in - cached)
            if not (uncached_in or cached or out_tok):
                continue
            total_assistant_turns += 1
            models_used.append(model)
            if is_high_thinking_model(model, effort=effort, reasoning_tokens=reasoning_tok):
                high_thinking_turns += 1
            token_records.append(
                TokenUsageRecord(
                    timestamp=ts,
                    tool=TOOL_ID,
                    session_id=session_id,
                    model=model,
                    input_tokens=uncached_in,
                    output_tokens=out_tok,
                    cache_write_tokens=cache_write,
                    cache_read_tokens=cached,
                    estimated=False,
                    reasoning_tokens=reasoning_tok,
                    effort=effort,
                )
            )

    return finalize_session(
        session_id=session_id,
        tool_id=TOOL_ID,
        timestamps=timestamps,
        prompts=prompts,
        token_records=token_records,
        models_used=models_used,
        cwd=cwd,
        git_origin_url=git_origin_url,
        high_thinking_turns=high_thinking_turns,
        total_assistant_turns=total_assistant_turns,
        has_planning_signal=has_planning,
        subagent_spawns=len(spawn_calls | spawn_finishes),
        is_subagent_session=is_subagent_session,
        year=year,
    )
