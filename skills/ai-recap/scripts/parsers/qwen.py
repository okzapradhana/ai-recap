"""Qwen local log parser (~/.qwen/projects/*/chats/*.jsonl)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from ..models import PromptRecord, SessionRecord, TokenUsageRecord, ToolScanResult
from ..pricing import is_high_thinking_model
from .common import (
    detect_planning_text,
    finalize_session,
    is_system_wrapper_prompt,
    iter_jsonl,
    parse_timestamp,
)

TOOL_ID = "qwen"
DISPLAY_NAME = "Qwen"


def _extract_qwen_parts_text(msg: dict) -> str:
    parts = msg.get("parts")
    if isinstance(parts, list):
        texts = [
            str(p.get("text")).strip()
            for p in parts
            if isinstance(p, dict) and isinstance(p.get("text"), str) and p.get("text").strip()
        ]
        return "\n".join(texts).strip()
    if isinstance(msg.get("content"), str):
        return msg["content"].strip()
    return ""


def parse_qwen(home_dir: Path, year: int = 2026) -> ToolScanResult:
    qwen_dir = home_dir / ".qwen"
    installed = qwen_dir.exists()
    if not installed:
        return ToolScanResult(TOOL_ID, DISPLAY_NAME, False, [])

    sessions: list[SessionRecord] = []
    projects_dir = qwen_dir / "projects"
    if projects_dir.is_dir():
        for jsonl_path in sorted(projects_dir.glob("*/chats/*.jsonl")):
            sess = _parse_chat_jsonl(jsonl_path, year)
            if sess is not None:
                sessions.append(sess)

    return ToolScanResult(TOOL_ID, DISPLAY_NAME, True, sessions)


def _parse_chat_jsonl(path: Path, year: int) -> SessionRecord | None:
    session_id = path.stem
    cwd: str | None = None
    timestamps: list[datetime] = []
    prompts: list[PromptRecord] = []
    token_records: list[TokenUsageRecord] = []
    models_used: list[str] = []
    high_thinking_turns = 0
    total_assistant_turns = 0
    has_planning = False

    for obj in iter_jsonl(path):
        sid = obj.get("sessionId")
        if isinstance(sid, str) and sid.strip():
            session_id = sid.strip()
        if not cwd and isinstance(obj.get("cwd"), str) and obj["cwd"].strip():
            cwd = obj["cwd"].strip()

        ts = parse_timestamp(obj.get("timestamp"))
        if ts is not None:
            timestamps.append(ts)

        row_type = obj.get("type")
        msg = obj.get("message") if isinstance(obj.get("message"), dict) else {}

        if row_type == "user" and ts is not None:
            text = _extract_qwen_parts_text(msg)
            if text and not is_system_wrapper_prompt(text):
                if detect_planning_text(text):
                    has_planning = True
                prompts.append(PromptRecord(ts, text, TOOL_ID, session_id))

        elif row_type == "assistant" and ts is not None:
            model = str(obj.get("model") or "qwen3.5-plus").strip()
            total_assistant_turns += 1
            models_used.append(model)

            um = obj.get("usageMetadata") or obj.get("usage")
            if isinstance(um, dict):
                prompt_tok = int(um.get("promptTokenCount") or um.get("input_tokens") or 0)
                cached_tok = int(um.get("cachedContentTokenCount") or um.get("cache_read_tokens") or 0)
                cand_tok = int(um.get("candidatesTokenCount") or um.get("output_tokens") or 0)
                thought_tok = int(um.get("thoughtsTokenCount") or um.get("reasoning_tokens") or 0)
                # Qwen promptTokenCount includes cachedContentTokenCount
                uncached_in = max(0, prompt_tok - cached_tok)
                if is_high_thinking_model(model, reasoning_tokens=thought_tok):
                    high_thinking_turns += 1
                token_records.append(
                    TokenUsageRecord(
                        timestamp=ts,
                        tool=TOOL_ID,
                        session_id=session_id,
                        model=model,
                        input_tokens=uncached_in,
                        output_tokens=cand_tok + thought_tok,
                        cache_write_tokens=0,
                        cache_read_tokens=cached_tok,
                        estimated=False,
                        reasoning_tokens=thought_tok,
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
        high_thinking_turns=high_thinking_turns,
        total_assistant_turns=total_assistant_turns,
        has_planning_signal=has_planning,
        year=year,
    )
