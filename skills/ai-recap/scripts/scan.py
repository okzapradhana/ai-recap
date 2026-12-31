#!/usr/bin/env python3
"""CLI entrypoint for scanning local AI coding tool logs and computing Recap JSON metrics."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Support running both as `python3 scripts/scan.py` and `python3 -m scripts.scan`
if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from scripts.analytics import build_recap_metrics
    from scripts.report_data import report_data
    from scripts.git_prs import collect_prs_and_mrs
    from scripts.parsers import scan_all_tools
else:
    from .analytics import build_recap_metrics
    from .report_data import report_data
    from .git_prs import collect_prs_and_mrs
    from .parsers import scan_all_tools


def _print_summary(data: dict) -> None:
    meta = data["meta"]
    b1 = data["beat_01"]
    b2 = data["beat_02"]
    b3 = data["beat_03"]
    b4 = data["beat_04"]
    b5 = data["beat_05"]
    b6 = data["beat_06"]
    b8 = data["beat_08"]
    b9 = data["beat_09"]
    b10 = data["beat_10"]
    b11 = data["beat_11"]

    print(f"Recap {meta['year']} scan complete (lang={meta['lang_resolved']}, clean={meta['clean_mode']})", file=sys.stderr)
    print(f"  Installed tools: {b1['installed_tools_count']}", file=sys.stderr)
    print(f"  Sessions: {b2['total_sessions']} | Hours: {b2['total_active_hours']} | Prompts: {b2['total_prompts']} | Longest: {b2['longest_session_label']}", file=sys.stderr)
    print(f"  Streak: {b3['longest_streak_days']} days | Active days: {b3['active_days']} | Peak hour: {b3['peak_hour_label']}", file=sys.stderr)
    print(f"  Peak day: {b4['date']} ({b4['active_hours']}h, {b4['sessions']} sessions)", file=sys.stderr)
    print(f"  Top tools: {', '.join(f'{t['display_name']} ({t['share_pct']}%)' for t in b5['tools'][:4])}", file=sys.stderr)
    if b5.get("model_families"):
        print(f"  Top models: {', '.join(f'{m['family']} ({m['share_pct']}%, USD {m['usd']:,.2f})' for m in b5['model_families'][:4])}", file=sys.stderr)
    print(f"  PRs/MRs: {b6['total_prs_mrs']} (source={meta['prs_source']})", file=sys.stderr)
    print(f"  Language split: EN {b8['en_share_pct']}% / ID {b8['id_share_pct']}% (rage ID {b8['rage_id_pct']}%)", file=sys.stderr)
    print(f"  xQc mode: {b9['rage_prompt_count']} rage prompts ({b9['rage_share_pct']}%), longest streak {b9['longest_rage_streak']}", file=sys.stderr)
    print(f"  Estimated API spend: USD {b10['total_usd']:,.2f}", file=sys.stderr)
    print(f"  AI animal: {b11['name_en']} ({b11['title_en']}) axes={b11['axes']}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Scan local AI coding tool logs for Recap 2026 metrics.")
    parser.add_argument("--year", type=int, default=2026, help="Calendar year to analyze (default: 2026).")
    parser.add_argument("--lang", choices=("auto", "en", "id"), default="auto", help="Language mode (default: auto).")
    parser.add_argument("--clean", action="store_true", help="Mask profanity in Beat 09 rage trigger quotes.")
    parser.add_argument("--home", type=Path, default=Path.home(), help="Home directory to scan (default: ~).")
    parser.add_argument("--out", type=Path, default=None, help="Output JSON path (prints to stdout if omitted).")
    parser.add_argument("--offline", action="store_true", help="Skip gh and glab CLI calls and use local git merges only.")
    parser.add_argument("--skip-prs", action="store_true", help="Skip PR/MR counting completely.")
    parser.add_argument("--summary", action="store_true", help="Print a concise summary to stderr.")
    parser.add_argument("--report-data", action="store_true", help="Emit the 13-beat Blood report data.")
    args = parser.parse_args(argv)

    tool_results = scan_all_tools(args.home.expanduser(), year=args.year)

    repo_paths: list[Path] = []
    seen_cwds: set[str] = set()
    for result in tool_results:
        for sess in result.sessions:
            if sess.cwd and sess.cwd not in seen_cwds:
                seen_cwds.add(sess.cwd)
                repo_paths.append(Path(sess.cwd))

    if args.skip_prs:
        prs_data = {"total": 0, "github_prs": 0, "gitlab_mrs": 0, "git_merge_fallback": 0, "source": "skipped"}
    else:
        prs_data = collect_prs_and_mrs(year=args.year, repo_paths=repo_paths, offline=args.offline)

    metrics = build_recap_metrics(
        tool_results=tool_results,
        prs_data=prs_data,
        year=args.year,
        lang=args.lang,
        clean=args.clean,
    )

    data = report_data(metrics, tool_results) if args.report_data else metrics
    payload = json.dumps(data, indent=2, ensure_ascii=False)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")
    else:
        print(payload)

    if args.summary:
        _print_summary(metrics)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
