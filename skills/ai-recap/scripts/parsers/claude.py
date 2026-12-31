"""Claude Code local log parser (~/.claude/projects and ~/.claude/history.jsonl)."""

from __future__ import annotations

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
    is_probe_or_ignored_cwd,
    is_system_wrapper_prompt,
    iter_jsonl,
    parse_timestamp,
)

TOOL_ID = "claude_code"
DISPLAY_NAME = "Claude Code"

_SUBAGENT_TOOLS = frozenset({"Task", "Agent", "dispatch_agent", "subagent"})
_PLAN_TOOLS = frozenset({"EnterPlanMode", "ExitPlanMode"})


def parse_claude_code(home_dir: Path, year: int = 2026) -> ToolScanResult:
    claude_dir = home_dir / ".claude"
    installed = claude_dir.exists()
    if not installed:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, False, [])

    sessions: list[SessionRecord] = []
    seen_session_ids: set[str] = set()

    projects_dir = claude_dir / "projects"
    if projects_dir.is_dir():
        for jsonl_path in sorted(projects_dir.rglob("*.jsonl")):
            sess = _parse_project_jsonl(jsonl_path, year)
            if sess is not None:
                if sess.session_id in seen_session_ids:
                    # Merge duplicate file occurrences by skipping if identical id already loaded
                    continue
                seen_session_ids.add(sess.session_id)
                sessions.append(sess)

    history_path = claude_dir / "history.jsonl"
    if history_path.is_file():
        grouped: dict[str, list[dict]] = defaultdict(list)
        for obj in iter_jsonl(history_path):
            sid = str(obj.get("sessionId") or obj.get("session_id") or "").strip()
            if not sid or sid in seen_session_ids:
                continue
            grouped[sid].append(obj)

        for sid, entries in grouped.items():
            timestamps: list[datetime] = []
            prompts: list[PromptRecord] = []
            token_records: list[TokenUsageRecord] = []
            cwd: str | None = None
            has_planning = False

            for obj in entries:
                ts = parse_timestamp(obj.get("timestamp"))
                if ts is None:
                    continue
                timestamps.append(ts)
                if not cwd and isinstance(obj.get("project"), str):
                    cwd = obj["project"]
                display = str(obj.get("display") or "").strip()
                if display and not is_system_wrapper_prompt(display):
                    if detect_planning_text(display):
                        has_planning = True
                    prompts.append(PromptRecord(ts, display, TOOL_ID, sid))
                    est_in = estimate_tokens_from_text(display)
                    token_records.append(
                        TokenUsageRecord(
                            timestamp=ts,
                            tool=TOOL_ID,
                            session_id=sid,
                            model="claude-sonnet",
                            input_tokens=est_in,
                            output_tokens=est_in * 3,
                            estimated=True,
                        )
                    )

            if is_probe_or_ignored_cwd(cwd):
                continue

            sess = finalize_session(
                session_id=sid,
                tool_id=TOOL_ID,
                timestamps=timestamps,
                prompts=prompts,
                token_records=token_records,
                models_used=["claude-sonnet"] if prompts else [],
                cwd=cwd,
                total_assistant_turns=len(prompts),
                has_planning_signal=has_planning,
                year=year,
            )
            if sess is not None:
                seen_session_ids.add(sid)
                sessions.append(sess)

    return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, sessions)


def _parse_project_jsonl(path: Path, year: int) -> SessionRecord | None:
    session_id = path.stem
    timestamps: list[datetime] = []
    prompts: list[PromptRecord] = []
    token_records: list[TokenUsageRecord] = []
    models_used: list[str] = []
    cwd: str | None = None
    high_thinking_turns = 0
    total_assistant_turns = 0
    has_planning = False
    subagent_spawns = 0
    is_subagent = "subagents" in path.parts

    for obj in iter_jsonl(path):
        sid = obj.get("sessionId") or obj.get("session_id")
        if isinstance(sid, str) and sid.strip():
            session_id = sid.strip()

        if obj.get("isSidechain") is True:
            is_subagent = True

        if not cwd and isinstance(obj.get("cwd"), str) and obj["cwd"].strip():
            cwd = obj["cwd"].strip()

        if obj.get("permissionMode") == "plan":
            has_planning = True

        ts = parse_timestamp(obj.get("timestamp"))
        if ts is not None:
            timestamps.append(ts)

        row_type = obj.get("type")
        msg = obj.get("message") if isinstance(obj.get("message"), dict) else {}

        if row_type == "user" and ts is not None:
            text = extract_text_from_content(msg.get("content"))
            if text and not is_system_wrapper_prompt(text):
                if detect_planning_text(text):
                    has_planning = True
                prompts.append(PromptRecord(ts, text, TOOL_ID, session_id))

        elif row_type == "assistant" and ts is not None:
            model = str(msg.get("model") or "").strip()
            if not model or model == "<synthetic>":
                continue

            total_assistant_turns += 1
            models_used.append(model)

            content = msg.get("content")
            has_thinking_block = False
            if isinstance(content, list):
                for block in content:
                    if not isinstance(block, dict):
                        continue
                    btype = block.get("type")
                    if btype == "thinking":
                        has_thinking_block = True
                    elif btype == "tool_use":
                        tname = str(block.get("name") or "")
                        if tname in _SUBAGENT_TOOLS:
                            subagent_spawns += 1
                        if tname in _PLAN_TOOLS:
                            has_planning = True
                        inp = block.get("input")
                        if isinstance(inp, dict):
                            for val in inp.values():
                                if isinstance(val, str) and detect_planning_text(val):
                                    has_planning = True
                                    break

            if is_high_thinking_model(model, has_thinking_block=has_thinking_block):
                high_thinking_turns += 1

            usage = msg.get("usage")
            if isinstance(usage, dict):
                inp_tok = int(usage.get("input_tokens") or 0)
                out_tok = int(usage.get("output_tokens") or 0)
                cw_tok = int(usage.get("cache_creation_input_tokens") or 0)
                cr_tok = int(usage.get("cache_read_input_tokens") or 0)
                if inp_tok or out_tok or cw_tok or cr_tok:
                    token_records.append(
                        TokenUsageRecord(
                            timestamp=ts,
                            tool=TOOL_ID,
                            session_id=session_id,
                            model=model,
                            input_tokens=inp_tok,
                            output_tokens=out_tok,
                            cache_write_tokens=cw_tok,
                            cache_read_tokens=cr_tok,
                            estimated=False,
                        )
                    )

    if is_probe_or_ignored_cwd(cwd):
        return None

    return finalize_session(
        session_id=session_id,
        tool_id=TOOL_ID,
        timestamps=timestamps,
        prompts=prompts,
        token_records=token_records,
        models_used=models_used,
        cwd=cwd,
        high_thinking_turns=high_thinking_turns,
        total_assistant_turns=total_assistant_turns,
        has_planning_signal=has_planning,
        subagent_spawns=subagent_spawns,
        is_subagent_session=is_subagent,
        year=year,
    )
