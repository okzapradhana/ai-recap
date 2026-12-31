"""Registry of local AI coding tool log parsers."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from ..models import ToolScanResult
from .antigravity import parse_antigravity
from .claude import parse_claude_code
from .codex import parse_codex
from .cursor import parse_cursor
from .gemini_cli import parse_gemini_cli
from .kimi import parse_kimi
from .opencode import parse_opencode
from .others import parse_aider, parse_cline, parse_deepseek_cli, parse_roo, parse_windsurf
from .qwen import parse_qwen

ALL_PARSERS: tuple[Callable[[Path, int], ToolScanResult], ...] = (
    parse_claude_code,
    parse_codex,
    parse_opencode,
    parse_antigravity,
    parse_gemini_cli,
    parse_cursor,
    parse_kimi,
    parse_qwen,
    parse_windsurf,
    parse_cline,
    parse_roo,
    parse_aider,
    parse_deepseek_cli,
)


def scan_all_tools(home_dir: Path, year: int = 2026) -> list[ToolScanResult]:
    results: list[ToolScanResult] = []
    for parser in ALL_PARSERS:
        results.append(parser(home_dir, year))
    return results
