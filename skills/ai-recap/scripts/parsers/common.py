"""Shared utilities for read-only local coding tool log parsers."""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

from ..models import PromptRecord, SessionRecord, TokenUsageRecord

_WRAPPER_PREFIXES = (
    "<environment_context>",
    "<instructions>",
    "<agents.md>",
    "<system-reminder>",
    "<command-message>",
    "<additional_metadata>",
    "<user_settings_change>",
    "<wonder-turn-context>",
    "<shared-agent-memory",
    "<turn_aborted>",
    "<subagent_context>",
    "<codex_delegation>",
    "<app-context>",
    "<multi_agent_role>",
    "<talker_agent_context>",
    "<skill>",
    "# agents.md instructions",
    "delegated task node:",
    "[t3 code: the agent in",
    "a previous agent produced the plan below",
    "[assistant rules",
    "[request interrupted by user]",
    "the following is the codex agent history added since your last approval assessment",
)

_PLANNING_RE = re.compile(
    r"(?:^|[\s/`\"'])(/plan|plan\.md|spec\.md|context\.md|implementation_plan|design\.md|rfc[-_\s.]|brainstorm)\b",
    re.IGNORECASE,
)

_NOISE_PATH_SEGMENTS = {
    "tmp", "temp", "scratch", "var", "folders", "library", "application support",
    "applications", "prebundled", "chats", "sessions", "projects", "brain", "logs",
    "system_generated", "users", "home", "vibed", "explorations", "work", "code",
    "dev", "repos", "workspace", "workspaces", "worktrees", ".worktrees", "desktop",
    "downloads", "documents", "playground",
}

_PROBE_PATH_MARKERS = (
    "/codexbar/claudeprobe",
)

_IGNORED_NON_REPO_MARKERS = (
    "/var/folders/",
    "/applications/",
    "/library/application support/",
    "/sidealong/scratch",
    "/sidealong/practice",
    "/.gemini/antigravity/playground/",
    "/.claude/projects/",
    "/onlook studio/",
    "/open design/",
    "temp-",
    "-temp-",
)

_UUID_DIR_RE = re.compile(r"^[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}$", re.IGNORECASE)
_ENCODED_DIR_RE = re.compile(r"^-(?:users|home)-", re.IGNORECASE)
_GIT_WORKTREE_RE = re.compile(r"^(.*?)/\.git/worktrees/", re.IGNORECASE)
_GIT_URL_REPO_RE = re.compile(r"[:/]([^/:]+?)(?:\.git)?/?$")


def is_probe_or_ignored_cwd(cwd: str | None) -> bool:
    if not cwd or not isinstance(cwd, str):
        return False
    low = cwd.replace("\\", "/").lower()
    return any(marker in low for marker in _PROBE_PATH_MARKERS)


def _repo_name_from_git_url(url: str | None) -> str | None:
    if not url or not isinstance(url, str):
        return None
    s = url.strip().rstrip("/")
    if not s:
        return None
    m = _GIT_URL_REPO_RE.search(s)
    if not m:
        return None
    repo = m.group(1).strip()
    if not repo or repo.lower() in _NOISE_PATH_SEGMENTS:
        return None
    return repo


def _clean_repo_candidate(name: str | None, home_name: str = "") -> str | None:
    if not name:
        return None
    s = name.strip()
    if not s or s.startswith("."):
        return None
    low = s.lower()
    if low in _NOISE_PATH_SEGMENTS:
        return None
    if home_name and low == home_name:
        return None
    if _UUID_DIR_RE.match(s) or _ENCODED_DIR_RE.match(s):
        return None
    return s


def _resolve_worktree_from_git_file(git_file: Path, home_name: str = "") -> str | None:
    try:
        first_line = git_file.read_text(encoding="utf-8", errors="ignore").splitlines()[0].strip()
    except (OSError, IndexError):
        return None
    if not first_line.lower().startswith("gitdir:"):
        return None
    raw_target = first_line.split(":", 1)[1].strip()
    if not raw_target:
        return None
    target_path = Path(raw_target)
    if not target_path.is_absolute():
        target_path = (git_file.parent / target_path).resolve()
    posix_target = target_path.as_posix()
    m = _GIT_WORKTREE_RE.match(posix_target)
    if m:
        repo_dir = Path(m.group(1))
        return _clean_repo_candidate(repo_dir.name, home_name)
    return None


def parse_timestamp(value) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        try:
            num = float(value)
            if num <= 0:
                return None
            if num >= 1e11:
                num /= 1000.0
            return datetime.fromtimestamp(num, tz=timezone.utc)
        except (ValueError, OverflowError, OSError):
            return None
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        if s.isdigit():
            return parse_timestamp(int(s))
        try:
            num = float(s)
            if num > 1e8:
                return parse_timestamp(num)
        except ValueError:
            pass
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        try:
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        except ValueError:
            # Handle common space-separated format "YYYY-MM-DD HH:MM:SS"
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
                try:
                    return datetime.strptime(s[:19], fmt).replace(tzinfo=timezone.utc)
                except ValueError:
                    continue
    return None


def get_local_tz():
    return datetime.now().astimezone().tzinfo or timezone.utc


def in_year_local(dt: datetime, year: int, local_tz=None) -> bool:
    tz = local_tz or get_local_tz()
    return dt.astimezone(tz).year == year


def open_sqlite_readonly(path: Path) -> sqlite3.Connection | None:
    if not path.is_file():
        return None
    try:
        con = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)
        # Pin a consistent snapshot across all queries, including committed WAL.
        con.execute("BEGIN")
        con.execute("SELECT count(*) FROM sqlite_schema").fetchone()
        return con
    except sqlite3.Error:
        return None


def uri_to_path_str(uri: str | None) -> str | None:
    if not uri or not isinstance(uri, str):
        return None
    s = uri.strip()
    if s.startswith("file://"):
        parsed = urlparse(s)
        return unquote(parsed.path)
    return s


def normalize_repo_name(cwd_or_path: str | None, git_origin_url: str | None = None) -> str | None:
    home = Path.home()
    home_name = home.name.lower()
    home_posix = home.as_posix().rstrip("/").lower()

    if not cwd_or_path or not isinstance(cwd_or_path, str):
        return _repo_name_from_git_url(git_origin_url)
    raw = uri_to_path_str(cwd_or_path)
    if not raw:
        return _repo_name_from_git_url(git_origin_url)
    raw_norm = raw.replace("\\", "/").rstrip("/")
    if not raw_norm:
        return _repo_name_from_git_url(git_origin_url)

    low = raw_norm.lower()
    if is_probe_or_ignored_cwd(raw_norm):
        return None

    # Exact home directory or root is never a repo
    if low == "/" or low == home_posix:
        return _repo_name_from_git_url(git_origin_url)

    parts = [p for p in raw_norm.split("/") if p]

    # Rule A: Path-based worktree/workspace resolution (works even when deleted!)
    for i, part in enumerate(parts):
        pl = part.lower()
        if pl == ".worktrees" and i >= 1:
            cand = _clean_repo_candidate(parts[i - 1], home_name)
            if cand:
                return cand
        elif pl == "worktrees":
            if i >= 2 and parts[i - 1].lower() == ".git":
                cand = _clean_repo_candidate(parts[i - 2], home_name)
                if cand:
                    return cand
            if i + 2 < len(parts):
                cand = _clean_repo_candidate(parts[i + 1], home_name)
                if cand:
                    return cand
            if i + 1 < len(parts) and parts[i + 1].lower().endswith("-worktrees"):
                cand = _clean_repo_candidate(parts[i + 1][:-10], home_name)
                if cand:
                    return cand
        elif pl == "workspaces" and i + 2 < len(parts):
            cand = _clean_repo_candidate(parts[i + 1], home_name)
            if cand:
                return cand
        elif pl.endswith("-worktrees") and len(part) > 10:
            cand = _clean_repo_candidate(part[:-10], home_name)
            if cand:
                return cand

    # Rule B: Live .git file (worktree pointer) or directory walk (stop BEFORE home)
    try:
        candidate = Path(raw_norm)
        if candidate.exists():
            check = candidate if candidate.is_dir() else candidate.parent
            for parent in [check, *check.parents]:
                if parent == home or parent == parent.parent:
                    break
                dot_git = parent / ".git"
                if dot_git.is_file():
                    wt_repo = _resolve_worktree_from_git_file(dot_git, home_name)
                    if wt_repo:
                        return wt_repo
                elif dot_git.is_dir():
                    cand = _clean_repo_candidate(parent.name, home_name)
                    if cand:
                        return cand
    except OSError:
        pass

    # Rule C: git_origin_url fallback
    url_repo = _repo_name_from_git_url(git_origin_url)
    if url_repo:
        return url_repo

    # Reject non-repo system/app/playground paths without a git remote
    if any(marker in low for marker in _IGNORED_NON_REPO_MARKERS):
        return None

    # Rule D: Clean leaf fallback rejecting home/umbrella/UUID/encoded names
    for part in reversed(parts):
        cand = _clean_repo_candidate(part, home_name)
        if cand:
            return cand
    return None


def estimate_tokens_from_text(text: str) -> int:
    return max(1, len(text or "") // 4)


def detect_planning_text(text: str) -> bool:
    if not text:
        return False
    return bool(_PLANNING_RE.search(text))


def is_system_wrapper_prompt(text: str) -> bool:
    stripped = (text or "").strip()
    if not stripped:
        return True
    low = stripped.lower()
    if low.startswith(_WRAPPER_PREFIXES):
        return True
    # Pure XML envelope like <system>...</system> or injected context blocks
    if stripped.startswith("<"):
        if any(tag in low for tag in ("environment_context", "system-reminder", "command-", "instructions", "wonder-turn-context", "shared-agent-memory", "talker_agent_context", "in-app-browser-context")):
            return True
    return False


def _iter_jsonl_lines(path: Path):
    if path.name.endswith(".zst"):
        # Python 3.14+ stdlib compression.zstd
        try:
            from compression import zstd as _stdlib_zstd  # type: ignore

            with _stdlib_zstd.open(path, "rt", encoding="utf-8", errors="replace") as fh:
                yield from fh
            return
        except (ImportError, OSError):
            pass

        # Optional zstandard package
        try:
            import zstandard  # type: ignore
            import io

            with open(path, "rb") as raw_fh:
                dctx = zstandard.ZstdDecompressor()
                with dctx.stream_reader(raw_fh) as reader:
                    with io.TextIOWrapper(reader, encoding="utf-8", errors="replace") as fh:
                        yield from fh
            return
        except (ImportError, OSError):
            pass

        # Local zstd CLI fallback
        zstd_bin = shutil.which("zstd")
        if not zstd_bin:
            return
        proc = None
        try:
            proc = subprocess.Popen(
                [zstd_bin, "-dc", str(path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
                errors="replace",
            )
            if proc.stdout is not None:
                for line in proc.stdout:
                    yield line
        except OSError:
            return
        finally:
            if proc is not None:
                try:
                    if proc.stdout is not None:
                        proc.stdout.close()
                except OSError:
                    pass
                try:
                    proc.wait(timeout=5)
                except (subprocess.TimeoutExpired, OSError):
                    proc.kill()
        return

    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        yield from fh


def iter_jsonl(path: Path):
    try:
        if not path.is_file() or path.stat().st_size == 0:
            return
        for line in _iter_jsonl_lines(path):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                yield obj
    except OSError:
        return


def extract_text_from_content(content) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                itype = item.get("type")
                if itype in ("text", "input_text", "output_text") and isinstance(item.get("text"), str):
                    parts.append(item["text"])
        return "\n".join(p.strip() for p in parts if p.strip()).strip()
    return ""


def finalize_session(
    session_id: str,
    tool_id: str,
    timestamps: list[datetime],
    prompts: list[PromptRecord],
    token_records: list[TokenUsageRecord],
    models_used: list[str],
    cwd: str | None = None,
    repo: str | None = None,
    git_origin_url: str | None = None,
    high_thinking_turns: int = 0,
    total_assistant_turns: int = 0,
    has_planning_signal: bool = False,
    subagent_spawns: int = 0,
    is_subagent_session: bool = False,
    year: int = 2026,
    local_tz=None,
) -> SessionRecord | None:
    tz = local_tz or get_local_tz()
    year_ts = sorted(ts for ts in timestamps if in_year_local(ts, year, tz))
    year_prompts = [p for p in prompts if in_year_local(p.timestamp, year, tz)]
    year_tokens = [t for t in token_records if in_year_local(t.timestamp, year, tz)]

    all_ts = sorted(
        year_ts + [p.timestamp for p in year_prompts] + [t.timestamp for t in year_tokens]
    )
    if not all_ts:
        return None
    if not year_prompts and not year_tokens and total_assistant_turns == 0:
        return None

    resolved_repo = repo or normalize_repo_name(cwd, git_origin_url=git_origin_url)
    for p in year_prompts:
        if p.repo is None:
            p.repo = resolved_repo

    return SessionRecord(
        session_id=session_id,
        tool=tool_id,
        start_time=all_ts[0],
        end_time=all_ts[-1],
        event_timestamps=all_ts,
        repo=resolved_repo,
        cwd=cwd,
        prompts=year_prompts,
        token_records=year_tokens,
        models_used=models_used,
        high_thinking_turns=high_thinking_turns,
        total_assistant_turns=total_assistant_turns,
        has_planning_signal=has_planning_signal,
        subagent_spawns=subagent_spawns,
        is_subagent_session=is_subagent_session,
    )
