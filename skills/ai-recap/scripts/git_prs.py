"""Collect 2026 PR and MR totals via paginated gh GraphQL, glab, and local git merge fallback."""

from __future__ import annotations

from collections import Counter
import json
import shutil
import subprocess
from pathlib import Path

_GH_PR_GRAPHQL = """
query($q: String!, $cursor: String) {
  search(query: $q, type: ISSUE, first: 100, after: $cursor) {
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest { url state } }
  }
}
"""


def _find_git_root(path: Path) -> Path | None:
    try:
        if not path.exists():
            return None
        cur = path if path.is_dir() else path.parent
        for candidate in [cur, *cur.parents]:
            if (candidate / ".git").exists():
                return candidate
            if candidate == candidate.parent:
                break
    except OSError:
        return None
    return None


def _count_github_prs_graphql(year: int, runner) -> tuple[int, dict[str, int]] | None:
    """Paginated quarterly read-only gh GraphQL search deduplicated by PR URL."""
    spans = (
        f"{year}-01-01..{year}-03-31",
        f"{year}-04-01..{year}-06-30",
        f"{year}-07-01..{year}-09-30",
        f"{year}-10-01..{year}-12-31",
    )
    seen: dict[str, str] = {}
    for span in spans:
        cursor: str | None = None
        while True:
            cmd = [
                "gh",
                "api",
                "graphql",
                "-f",
                f"query={_GH_PR_GRAPHQL}",
                "-f",
                f"q=is:pr author:@me created:{span}",
            ]
            if cursor:
                cmd += ["-f", f"cursor={cursor}"]
            try:
                proc = runner(cmd, capture_output=True, text=True, timeout=20)
            except (OSError, subprocess.SubprocessError):
                return None
            if proc.returncode != 0:
                return None
            try:
                payload = json.loads(proc.stdout or "{}")
            except json.JSONDecodeError:
                return None
            if not isinstance(payload, dict) or "data" not in payload or not isinstance(payload["data"], dict):
                return None
            search = payload["data"].get("search")
            if not isinstance(search, dict):
                return None
            for node in search.get("nodes") or []:
                if isinstance(node, dict) and node.get("url"):
                    seen[str(node["url"])] = str(node.get("state") or "UNKNOWN")
            page_info = search.get("pageInfo") or {}
            if not page_info.get("hasNextPage"):
                break
            cursor = page_info.get("endCursor")
            if not cursor:
                break

    by_state = Counter(seen.values())
    return len(seen), {
        "merged": by_state.get("MERGED", 0),
        "open": by_state.get("OPEN", 0),
        "closed": by_state.get("CLOSED", 0),
    }


def _count_github_prs_search(year: int, runner) -> int | None:
    cmd = [
        "gh",
        "search",
        "prs",
        "--author=@me",
        f"--created={year}-01-01..{year}-12-31",
        "--limit=500",
        "--json",
        "number,repository,url",
    ]
    try:
        proc = runner(cmd, capture_output=True, text=True, timeout=15)
        if proc.returncode != 0:
            return None
        data = json.loads(proc.stdout or "[]")
        if not isinstance(data, list):
            return None
        urls = {
            str(item.get("url") or f"{item.get('repository')}:{item.get('number')}")
            for item in data
            if isinstance(item, dict)
        }
        return len(urls)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return None


def _count_github_prs(year: int, runner) -> tuple[int | None, dict[str, int] | None]:
    gql = _count_github_prs_graphql(year, runner)
    if gql is not None:
        return gql
    fallback = _count_github_prs_search(year, runner)
    return fallback, None


def _count_gitlab_mrs(year: int, runner) -> int | None:
    cmd = [
        "glab",
        "mr",
        "list",
        "--author=@me",
        "--all",
        "--per-page=100",
        "--output=json",
    ]
    try:
        proc = runner(cmd, capture_output=True, text=True, timeout=15)
        if proc.returncode != 0:
            return None
        data = json.loads(proc.stdout or "[]")
        if not isinstance(data, list):
            return None
        year_prefix = f"{year}-"
        return sum(
            1
            for item in data
            if isinstance(item, dict) and str(item.get("created_at") or "").startswith(year_prefix)
        )
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
        return None


def _count_git_merges(year: int, repo_paths: list[Path], runner) -> int:
    seen_roots: set[Path] = set()
    for p in repo_paths:
        root = _find_git_root(p)
        if root is not None:
            seen_roots.add(root)

    seen_hashes: set[str] = set()
    for root in sorted(seen_roots):
        author_email = ""
        try:
            email_proc = runner(
                ["git", "config", "user.email"],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=5,
            )
            if email_proc.returncode == 0:
                author_email = (email_proc.stdout or "").strip()
        except (OSError, subprocess.SubprocessError):
            author_email = ""

        cmd = [
            "git",
            "log",
            "--merges",
            f"--after={year - 1}-12-31T23:59:59Z",
            f"--before={year + 1}-01-01T00:00:00Z",
            "--format=%H",
        ]
        if author_email:
            cmd.append(f"--author={author_email}")

        try:
            proc = runner(cmd, cwd=root, capture_output=True, text=True, timeout=10)
            if proc.returncode == 0:
                for line in (proc.stdout or "").splitlines():
                    h = line.strip()
                    if h:
                        seen_hashes.add(h)
        except (OSError, subprocess.SubprocessError):
            continue

    return len(seen_hashes)


def collect_prs_and_mrs(
    year: int = 2026,
    repo_paths: list[Path] | None = None,
    offline: bool = False,
    runner=subprocess.run,
    which_fn=shutil.which,
) -> dict:
    github_prs = 0
    github_states: dict[str, int] | None = None
    gitlab_mrs = 0
    git_merges = 0
    sources: list[str] = []

    if not offline:
        if which_fn("gh"):
            gh_count, states = _count_github_prs(year, runner)
            if gh_count is not None:
                github_prs = gh_count
                github_states = states
                sources.append("gh")
        if which_fn("glab"):
            gl_count = _count_gitlab_mrs(year, runner)
            if gl_count is not None:
                gitlab_mrs = gl_count
                sources.append("glab")

    total = github_prs + gitlab_mrs
    if total == 0 and repo_paths:
        git_merges = _count_git_merges(year, repo_paths, runner)
        if git_merges > 0 or not sources:
            sources.append("git_merge_fallback")
        total = git_merges if (github_prs + gitlab_mrs == 0) else total

    result = {
        "total": total,
        "github_prs": github_prs,
        "gitlab_mrs": gitlab_mrs,
        "git_merge_fallback": git_merges,
        "source": "+".join(sources) if sources else "none",
    }
    if github_states is not None:
        result["github_states"] = github_states
    return result
