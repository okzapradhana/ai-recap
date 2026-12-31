"""Normalize scanned coding tool sessions into the 12-beat Recap JSON schema."""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

from .animal import compute_dna_axes, match_animal
from .language import (
    classify_language,
    extract_top_words_and_phrases,
    extract_top_words_by_language,
)
from .models import SessionRecord, ToolScanResult
from .pricing import calculate_cost_usd, classify_model_tier, normalize_model_family
from .rage import analyze_rage

_MAX_ACTIVE_GAP_SECONDS = 1800.0
_MIN_SESSION_SECONDS = 120.0


def _compute_session_active_seconds(session: SessionRecord) -> float:
    ts_list = sorted(session.event_timestamps)
    if not ts_list:
        if session.prompts or session.token_records or session.total_assistant_turns:
            return _MIN_SESSION_SECONDS
        return 0.0
    total = 0.0
    for i in range(1, len(ts_list)):
        delta = (ts_list[i] - ts_list[i - 1]).total_seconds()
        if 0 < delta <= _MAX_ACTIVE_GAP_SECONDS:
            total += delta
    if total < _MIN_SESSION_SECONDS and (session.prompts or session.token_records or session.total_assistant_turns):
        return _MIN_SESSION_SECONDS
    return total


def _format_duration_hm(minutes: int) -> str:
    h, m = divmod(max(0, minutes), 60)
    if h > 0:
        return f"{h}h {m:02d}m"
    return f"{m}m"


def _compute_heatmap(
    year: int,
    daily_sessions: dict[str, int],
    daily_seconds: dict[str, float],
) -> tuple[list[dict], int, set[str], int]:
    start = date(year, 1, 1)
    end = date(year, 12, 31)
    total_days = (end - start).days + 1
    jan1_sun_offset = (start.weekday() + 1) % 7  # 0=Sun..6=Sat

    max_count = max(daily_sessions.values(), default=0)

    # Longest consecutive active-day streak
    active_dates = sorted(
        date.fromisoformat(d) for d, c in daily_sessions.items() if c > 0
    )
    longest_streak: list[date] = []
    current_streak: list[date] = []
    for d in active_dates:
        if current_streak and (d - current_streak[-1]).days == 1:
            current_streak.append(d)
        else:
            current_streak = [d]
        if len(current_streak) > len(longest_streak):
            longest_streak = list(current_streak)

    streak_set = {d.isoformat() for d in longest_streak}
    cells: list[dict] = []

    for offset in range(total_days):
        cur = start + timedelta(days=offset)
        iso = cur.isoformat()
        count = daily_sessions.get(iso, 0)
        hours = round(daily_seconds.get(iso, 0.0) / 3600.0, 2)
        if count <= 0 or max_count <= 0:
            level = 0
        else:
            ratio = count / max_count
            if ratio <= 0.25:
                level = 1
            elif ratio <= 0.50:
                level = 2
            elif ratio <= 0.75:
                level = 3
            else:
                level = 4

        week_index = (offset + jan1_sun_offset) // 7
        weekday = (cur.weekday() + 1) % 7  # 0=Sun..6=Sat
        cells.append(
            {
                "date": iso,
                "week_index": week_index,
                "weekday": weekday,
                "sessions": count,
                "hours": hours,
                "level": level,
                "in_longest_streak": iso in streak_set,
            }
        )

    return cells, len(longest_streak), streak_set, len(active_dates)


def _pct(part: int, total: int) -> float:
    return round((part / total) * 100.0, 1) if total > 0 else 0.0


def build_recap_metrics(
    tool_results: list[ToolScanResult],
    prs_data: dict,
    year: int = 2026,
    lang: str = "auto",
    clean: bool = False,
    local_tz=None,
) -> dict:
    tz = local_tz or datetime.now().astimezone().tzinfo or timezone.utc

    installed_tools = [r for r in tool_results if r.installed]
    all_sessions: list[SessionRecord] = []
    tool_names: dict[str, str] = {}
    for r in tool_results:
        tool_names[r.tool_id] = r.display_name
        all_sessions.extend(r.sessions)

    # Session durations, daily rollups, hourly rollups, repo counts
    daily_sessions: dict[str, int] = defaultdict(int)
    daily_seconds: dict[str, float] = defaultdict(float)
    daily_prompts: dict[str, int] = defaultdict(int)
    hour_counts: Counter[int] = Counter()
    repo_sessions: Counter[str] = Counter()
    repo_seconds: defaultdict[str, float] = defaultdict(float)

    tool_sessions: Counter[str] = Counter()
    tool_seconds: defaultdict[str, float] = defaultdict(float)
    tool_prompts: Counter[str] = Counter()

    total_seconds = 0.0
    total_prompts = 0
    longest_session_seconds = 0.0
    longest_session_tool = ""

    all_prompt_texts: list[str] = []
    human_sessions = [s for s in all_sessions if not s.is_subagent_session]

    intervals = []
    for sess in human_sessions:
        events = sorted(set(sess.event_timestamps))
        observed = [
            (start, end) for start, end in zip(events, events[1:])
            if 0 < (end - start).total_seconds() <= _MAX_ACTIVE_GAP_SECONDS
        ]
        active_sec = sum((b - a).total_seconds() for a, b in observed)
        intervals.extend(observed)
        if active_sec > longest_session_seconds:
            longest_session_seconds = active_sec
            longest_session_tool = tool_names.get(sess.tool, sess.tool)

        active_dates = {ts.astimezone(tz).date().isoformat() for ts in events}
        for start, end in observed:
            active_dates.add(start.astimezone(tz).date().isoformat())
            active_dates.add(end.astimezone(tz).date().isoformat())
        for day in active_dates:
            daily_sessions[day] += 1
        tool_sessions[sess.tool] += 1
        tool_seconds[sess.tool] += active_sec
        if sess.repo:
            repo_sessions[sess.repo] += 1
            repo_seconds[sess.repo] += active_sec

        tool_prompts[sess.tool] += len(sess.prompts)
        for p in sess.prompts:
            local = p.timestamp.astimezone(tz)
            daily_prompts[local.date().isoformat()] += 1
            hour_counts[local.hour] += 1
            total_prompts += 1
            all_prompt_texts.append(p.text)

    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(end, merged[-1][1])
        else:
            merged.append([start, end])
    for start, end in merged:
        total_seconds += (end - start).total_seconds()
        local = start.astimezone(tz)
        while local < end:
            next_day = local.date() + timedelta(days=1)
            boundary = datetime.combine(next_day, datetime.min.time(), tz)
            daily_seconds[local.date().isoformat()] += (min(end, boundary) - local).total_seconds()
            local = boundary

    total_active_hours = round(total_seconds / 3600.0, 1)
    longest_session_minutes = round(longest_session_seconds / 60.0) if longest_session_seconds > 0 else 0

    # Beat 03: heatmap, streak, peak hour
    heatmap, longest_streak_days, _, active_days = _compute_heatmap(
        year, daily_sessions, daily_seconds
    )
    for cell in heatmap:
        cell["prompts"] = daily_prompts[cell["date"]]
    peak_hour = hour_counts.most_common(1)[0][0] if hour_counts else 0
    peak_hour_label = f"{peak_hour:02d}:00"

    # Beat 04: most productive day
    peak_day_iso = ""
    peak_day_hours = 0.0
    peak_day_sessions = 0
    peak_day_prompts = 0
    if daily_seconds:
        peak_day_iso = max(
            daily_seconds.keys(),
            key=lambda d: (daily_seconds[d], daily_sessions[d], daily_prompts[d]),
        )
        peak_day_hours = round(daily_seconds[peak_day_iso] / 3600.0, 1)
        peak_day_sessions = daily_sessions[peak_day_iso]
        peak_day_prompts = daily_prompts[peak_day_iso]

    # Beat 05: tool ranking and roles
    ranked_tool_ids = sorted(
        tool_sessions.keys(),
        key=lambda tid: (tool_seconds[tid], tool_sessions[tid], tool_prompts[tid]),
        reverse=True,
    )
    beat_05_tools: list[dict] = []
    for idx, tid in enumerate(ranked_tool_ids):
        hrs = round(tool_seconds[tid] / 3600.0, 1)
        share_pct = round((tool_seconds[tid] / sum(tool_seconds.values())) * 100.0, 1) if sum(tool_seconds.values()) > 0 else 0.0
        sess_cnt = tool_sessions[tid]
        if idx == 0:
            role = "main"
        elif share_pct >= 5.0 or sess_cnt >= 5:
            role = "backup"
        else:
            role = "hype"
        beat_05_tools.append(
            {
                "tool_id": tid,
                "display_name": tool_names.get(tid, tid),
                "role": role,
                "hours": hrs,
                "share_pct": share_pct,
                "sessions": sess_cnt,
                "prompts": tool_prompts[tid],
            }
        )

    # Beat 06: top repos + PRs/MRs
    top_repos = [
        {
            "repo": repo,
            "sessions": cnt,
            "hours": round(repo_seconds[repo] / 3600.0, 1),
        }
        for repo, cnt in repo_sessions.most_common(5)
    ]

    # Beat 07: frequent prompt words & phrases
    word_stats = extract_top_words_and_phrases(all_prompt_texts)

    # Beat 09: rage analysis (also yields rage prompt keys for Beat 08)
    rage_stats, rage_keys = analyze_rage(human_sessions, clean=clean)
    wording_triggers = [
        {
            "wording": str(row.get("trigger") or "").strip(),
            "bucket": str(row.get("bucket") or "other"),
            "count": int(row.get("count", 0)),
        }
        for row in rage_stats.get("top_triggers", [])
        if str(row.get("trigger") or "").strip()
        not in ("", "all-caps run", "repeated punctuation", "rapid follow-up")
    ]
    rage_stats["wording_triggers"] = wording_triggers[:3]

    # Beat 08: language split & normal-vs-rage language shift (human languages only + per-model)
    lang_counts: Counter[str] = Counter()
    normal_counts: Counter[str] = Counter()
    rage_counts: Counter[str] = Counter()
    lang_by_model: dict[str, Counter[str]] = defaultdict(Counter)
    classified_pairs: list[tuple[str, str]] = []

    for sess in human_sessions:
        mc = Counter(normalize_model_family(m) for m in sess.models_used if m)
        primary_model = mc.most_common(1)[0][0] if mc else tool_names.get(sess.tool, sess.tool)
        for idx, prompt in enumerate(sess.prompts):
            lbl = classify_language(prompt.text)
            lang_counts[lbl] += 1
            classified_pairs.append((lbl, prompt.text))
            if lbl in ("en", "id", "mixed"):
                lang_by_model[primary_model][lbl] += 1
            if (sess.session_id, idx) in rage_keys:
                rage_counts[lbl] += 1
            else:
                normal_counts[lbl] += 1

    en_n = lang_counts["en"]
    id_n = lang_counts["id"]
    mix_n = lang_counts["mixed"]
    known_n = en_n + id_n + mix_n
    if known_n > 0:
        id_eff = id_n + 0.5 * mix_n
        en_eff = en_n + 0.5 * mix_n
        en_share_pct = round((en_eff / known_n) * 100.0, 1)
        id_share_pct = round((id_eff / known_n) * 100.0, 1)
    else:
        en_share_pct = 0.0
        id_share_pct = 0.0

    human_lang_by_model = [
        {
            "model": m,
            "total": sum(cnt.values()),
            "en": cnt["en"],
            "id": cnt["id"] + cnt["mixed"],
            "en_pct": round(100.0 * cnt["en"] / max(1, sum(cnt.values())), 1),
            "id_pct": round(100.0 * (cnt["id"] + cnt["mixed"]) / max(1, sum(cnt.values())), 1),
        }
        for m, cnt in sorted(lang_by_model.items(), key=lambda kv: (-sum(kv[1].values()), kv[0]))
        if sum(cnt.values()) > 0
    ]

    # Canonical model ranking by active hours across main sessions (zero-floor <= 30m intervals)
    model_sec: dict[str, float] = defaultdict(float)
    model_hours_turns: Counter[str] = Counter()
    model_hours_sessions: Counter[str] = Counter()
    for sess in human_sessions:
        events = sorted(set(sess.event_timestamps))
        active_sec = sum(
            (b - a).total_seconds()
            for a, b in zip(events, events[1:])
            if 0 < (b - a).total_seconds() <= _MAX_ACTIVE_GAP_SECONDS
        )
        mc = Counter(normalize_model_family(m) for m in sess.models_used if m)
        if not mc:
            continue
        tot_m = sum(mc.values())
        for m_id, cnt in mc.items():
            model_sec[m_id] += active_sec * (cnt / tot_m)
            model_hours_turns[m_id] += cnt
        model_hours_sessions[mc.most_common(1)[0][0]] += 1
    total_model_sec = max(1.0, sum(model_sec.values()))
    beat_05_models_by_hours = [
        {
            "model": m_id,
            "hours": round(sec / 3600.0, 1),
            "sessions": model_hours_sessions[m_id],
            "turns": model_hours_turns[m_id],
            "share_pct": round(100.0 * sec / total_model_sec, 1),
        }
        for m_id, sec in sorted(model_sec.items(), key=lambda kv: (-kv[1], -model_hours_turns[kv[0]], kv[0]))
        if sec > 0 or model_hours_turns[m_id] > 0
    ]

    norm_known = normal_counts["en"] + normal_counts["id"] + normal_counts["mixed"]
    rage_known = rage_counts["en"] + rage_counts["id"] + rage_counts["mixed"]
    normal_en_pct = round(((normal_counts["en"] + 0.5 * normal_counts["mixed"]) / norm_known) * 100.0, 1) if norm_known else 0.0
    normal_id_pct = round(((normal_counts["id"] + 0.5 * normal_counts["mixed"]) / norm_known) * 100.0, 1) if norm_known else 0.0
    rage_en_pct = round(((rage_counts["en"] + 0.5 * rage_counts["mixed"]) / rage_known) * 100.0, 1) if rage_known else 0.0
    rage_id_pct = round(((rage_counts["id"] + 0.5 * rage_counts["mixed"]) / rage_known) * 100.0, 1) if rage_known else 0.0

    top_words_by_lang = extract_top_words_by_language(classified_pairs)

    if lang == "id":
        lang_resolved = "id"
    elif lang == "en":
        lang_resolved = "en"
    else:
        lang_resolved = "id" if id_share_pct >= 15.0 else "en"

    # Beat 10: USD spend & token breakdown across all tools AND models
    spend_by_tool: dict[str, dict] = {}
    model_stats: dict[str, dict] = {}
    family_stats: dict[str, dict] = {}
    total_model_turns = 0
    total_input_tokens = 0
    total_output_tokens = 0
    total_cache_write_tokens = 0
    total_cache_read_tokens = 0
    total_usd = 0.0

    def _get_model_entry(model_name: str) -> dict:
        key = (model_name or "unknown").strip() or "unknown"
        return model_stats.setdefault(
            key,
            {
                "model": key,
                "family": normalize_model_family(key),
                "tier": classify_model_tier(key),
                "is_free_tier": key.lower().endswith("-free"),
                "turns": 0,
                "sessions": set(),
                "tools": set(),
                "usd": 0.0,
                "input_tokens": 0,
                "output_tokens": 0,
                "cache_write_tokens": 0,
                "cache_read_tokens": 0,
                "any_estimated": False,
                "any_exact": False,
            },
        )

    def _get_family_entry(model_name: str) -> dict:
        fam = normalize_model_family(model_name)
        return family_stats.setdefault(
            fam,
            {
                "family": fam,
                "variants": set(),
                "tier": classify_model_tier(fam),
                "is_free_tier": True,
                "turns": 0,
                "sessions": set(),
                "tools": set(),
                "usd": 0.0,
                "input_tokens": 0,
                "output_tokens": 0,
                "cache_write_tokens": 0,
                "cache_read_tokens": 0,
                "any_estimated": False,
                "any_exact": False,
            },
        )

    for sess in all_sessions:
        tool_display = tool_names.get(sess.tool, sess.tool)
        for model_name in sess.models_used:
            total_model_turns += 1
            me = _get_model_entry(model_name)
            me["turns"] += 1
            me["sessions"].add(sess.session_id)
            me["tools"].add(tool_display)

            fe = _get_family_entry(model_name)
            fe["variants"].add(me["model"])
            if not me["is_free_tier"]:
                fe["is_free_tier"] = False
            fe["turns"] += 1
            fe["sessions"].add(sess.session_id)
            fe["tools"].add(tool_display)

        for rec in sess.token_records:
            cost = calculate_cost_usd(
                rec.input_tokens,
                rec.output_tokens,
                rec.cache_write_tokens,
                rec.cache_read_tokens,
                rec.model,
            )
            entry = spend_by_tool.setdefault(
                rec.tool,
                {
                    "tool_id": rec.tool,
                    "display_name": tool_display,
                    "usd": 0.0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cache_write_tokens": 0,
                    "cache_read_tokens": 0,
                    "any_estimated": False,
                    "any_exact": False,
                },
            )
            entry["usd"] += cost
            entry["input_tokens"] += max(0, rec.input_tokens)
            entry["output_tokens"] += max(0, rec.output_tokens)
            entry["cache_write_tokens"] += max(0, rec.cache_write_tokens)
            entry["cache_read_tokens"] += max(0, rec.cache_read_tokens)
            if rec.estimated:
                entry["any_estimated"] = True
            else:
                entry["any_exact"] = True

            # Model & family spend tracking
            rec_tool_display = tool_names.get(rec.tool, rec.tool)
            me = _get_model_entry(rec.model)
            me["sessions"].add(sess.session_id)
            me["tools"].add(rec_tool_display)
            me["usd"] += cost
            me["input_tokens"] += max(0, rec.input_tokens)
            me["output_tokens"] += max(0, rec.output_tokens)
            me["cache_write_tokens"] += max(0, rec.cache_write_tokens)
            me["cache_read_tokens"] += max(0, rec.cache_read_tokens)
            if rec.estimated:
                me["any_estimated"] = True
            else:
                me["any_exact"] = True

            fe = _get_family_entry(rec.model)
            fe["variants"].add(me["model"])
            if not me["is_free_tier"]:
                fe["is_free_tier"] = False
            fe["sessions"].add(sess.session_id)
            fe["tools"].add(rec_tool_display)
            fe["usd"] += cost
            fe["input_tokens"] += max(0, rec.input_tokens)
            fe["output_tokens"] += max(0, rec.output_tokens)
            fe["cache_write_tokens"] += max(0, rec.cache_write_tokens)
            fe["cache_read_tokens"] += max(0, rec.cache_read_tokens)
            if rec.estimated:
                fe["any_estimated"] = True
            else:
                fe["any_exact"] = True

            total_usd += cost
            total_input_tokens += max(0, rec.input_tokens)
            total_output_tokens += max(0, rec.output_tokens)
            total_cache_write_tokens += max(0, rec.cache_write_tokens)
            total_cache_read_tokens += max(0, rec.cache_read_tokens)

    beat_05_models = [
        {
            "model": e["model"],
            "family": e["family"],
            "turns": e["turns"],
            "share_pct": round((e["turns"] / total_model_turns) * 100.0, 1) if total_model_turns > 0 else 0.0,
            "sessions": len(e["sessions"]),
            "usd": round(e["usd"], 2),
            "tier": e["tier"],
            "tools": sorted(e["tools"]),
            "is_free_tier": e["is_free_tier"],
        }
        for e in sorted(model_stats.values(), key=lambda x: (x["turns"], x["usd"]), reverse=True)[:10]
    ]

    beat_05_model_families = [
        {
            "family": e["family"],
            "variants": sorted(e["variants"]),
            "turns": e["turns"],
            "share_pct": round((e["turns"] / total_model_turns) * 100.0, 1) if total_model_turns > 0 else 0.0,
            "sessions": len(e["sessions"]),
            "usd": round(e["usd"], 2),
            "tier": e["tier"],
            "tools": sorted(e["tools"]),
            "is_free_tier": e["is_free_tier"],
        }
        for e in sorted(family_stats.values(), key=lambda x: (x["turns"], x["usd"]), reverse=True)[:8]
    ]

    beat_10_by_tool = []
    for entry in sorted(spend_by_tool.values(), key=lambda x: x["usd"], reverse=True):
        usd_rounded = round(entry["usd"], 2)
        share = round((entry["usd"] / total_usd) * 100.0, 1) if total_usd > 0 else 0.0
        beat_10_by_tool.append(
            {
                "tool_id": entry["tool_id"],
                "display_name": entry["display_name"],
                "usd": usd_rounded,
                "share_pct": share,
                "input_tokens": entry["input_tokens"],
                "output_tokens": entry["output_tokens"],
                "cache_write_tokens": entry["cache_write_tokens"],
                "cache_read_tokens": entry["cache_read_tokens"],
                "estimated": entry["any_estimated"] and not entry["any_exact"],
            }
        )

    beat_10_by_model = [
        {
            "model": e["model"],
            "family": e["family"],
            "usd": round(e["usd"], 2),
            "share_pct": round((e["usd"] / total_usd) * 100.0, 1) if total_usd > 0 else 0.0,
            "input_tokens": e["input_tokens"],
            "output_tokens": e["output_tokens"],
            "cache_write_tokens": e["cache_write_tokens"],
            "cache_read_tokens": e["cache_read_tokens"],
            "estimated": e["any_estimated"] and not e["any_exact"],
            "tier": e["tier"],
            "tools": sorted(e["tools"]),
            "is_free_tier": e["is_free_tier"],
        }
        for e in sorted(model_stats.values(), key=lambda x: x["usd"], reverse=True)[:12]
    ]

    beat_10_by_model_family = [
        {
            "family": e["family"],
            "variants": sorted(e["variants"]),
            "usd": round(e["usd"], 2),
            "share_pct": round((e["usd"] / total_usd) * 100.0, 1) if total_usd > 0 else 0.0,
            "input_tokens": e["input_tokens"],
            "output_tokens": e["output_tokens"],
            "cache_write_tokens": e["cache_write_tokens"],
            "cache_read_tokens": e["cache_read_tokens"],
            "estimated": e["any_estimated"] and not e["any_exact"],
            "tier": e["tier"],
            "tools": sorted(e["tools"]),
            "is_free_tier": e["is_free_tier"],
        }
        for e in sorted(family_stats.values(), key=lambda x: x["usd"], reverse=True)[:10]
    ]

    # Beat 11: four-axis DNA + matched animal
    dna_axes = compute_dna_axes(all_sessions)
    animal_profile = match_animal(dna_axes, rage_share_pct=rage_stats["rage_share_pct"])

    top_tool_name = beat_05_tools[0]["display_name"] if beat_05_tools else "None"
    top_model = beat_05_model_families[0]["family"] if beat_05_model_families else "None"
    top_model_by_hours = beat_05_models_by_hours[0]["model"] if beat_05_models_by_hours else top_model
    top_model_exact = beat_05_models[0]["model"] if beat_05_models else "None"
    top_model_share_pct = beat_05_model_families[0]["share_pct"] if beat_05_model_families else 0.0
    top_spend_model = beat_10_by_model_family[0]["family"] if beat_10_by_model_family else "None"
    top_spend_model_usd = beat_10_by_model_family[0]["usd"] if beat_10_by_model_family else 0.0

    return {
        "meta": {
            "year": year,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "lang_requested": lang,
            "lang_resolved": lang_resolved,
            "clean_mode": clean,
            "prs_source": prs_data.get("source", "none"),
        },
        "beat_01": {
            "installed_tools_count": len(installed_tools),
            "installed_tools": [
                {"tool_id": r.tool_id, "display_name": r.display_name, "active_sessions": tool_sessions[r.tool_id]}
                for r in installed_tools
            ],
        },
        "beat_02": {
            "total_sessions": len(human_sessions),
            "total_active_hours": total_active_hours,
            "total_prompts": total_prompts,
            "longest_session_minutes": longest_session_minutes,
            "longest_session_label": _format_duration_hm(longest_session_minutes),
            "longest_session_tool": longest_session_tool,
        },
        "beat_03": {
            "heatmap": heatmap,
            "longest_streak_days": longest_streak_days,
            "active_days": active_days,
            "peak_hour": peak_hour,
            "peak_hour_label": peak_hour_label,
        },
        "beat_04": {
            "date": peak_day_iso,
            "active_hours": peak_day_hours,
            "sessions": peak_day_sessions,
            "prompts": peak_day_prompts,
        },
        "beat_05": {
            "tools": beat_05_tools,
            "models": beat_05_models,
            "model_families": beat_05_model_families,
            "models_by_hours": beat_05_models_by_hours,
        },
        "beat_06": {
            "top_repos": top_repos,
            "total_prs_mrs": int(prs_data.get("total", 0)),
            "github_prs": int(prs_data.get("github_prs", 0)),
            "gitlab_mrs": int(prs_data.get("gitlab_mrs", 0)),
            "git_merge_fallback": int(prs_data.get("git_merge_fallback", 0)),
        },
        "beat_07": word_stats,
        "beat_08": {
            "counts": {
                "en": en_n,
                "id": id_n,
                "mixed": mix_n,
                "other": lang_counts["other"],
            },
            "human_total": known_n,
            "human_shares": {
                "en_pct": en_share_pct,
                "id_pct": id_share_pct,
                "en_count": en_n,
                "id_count": id_n + mix_n,
            },
            "by_model": human_lang_by_model,
            "en_share_pct": en_share_pct,
            "id_share_pct": id_share_pct,
            "normal_en_pct": normal_en_pct,
            "normal_id_pct": normal_id_pct,
            "rage_en_pct": rage_en_pct,
            "rage_id_pct": rage_id_pct,
            "top_words_by_lang": top_words_by_lang,
        },
        "beat_09": rage_stats,
        "beat_10": {
            "total_usd": round(total_usd, 2),
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "total_cache_write_tokens": total_cache_write_tokens,
            "total_cache_read_tokens": total_cache_read_tokens,
            "total_cached_tokens": total_cache_write_tokens + total_cache_read_tokens,
            "by_tool": beat_10_by_tool,
            "by_model": beat_10_by_model,
            "by_model_family": beat_10_by_model_family,
        },
        "beat_11": animal_profile,
        "beat_12": {
            "year": year,
            "animal": animal_profile["animal"],
            "animal_name_en": animal_profile["name_en"],
            "animal_name_id": animal_profile["name_id"],
            "animal_title_en": animal_profile["title_en"],
            "animal_title_id": animal_profile["title_id"],
            "top_tool": top_tool_name,
            "top_model": top_model,
            "top_model_by_hours": top_model_by_hours,
            "top_model_exact": top_model_exact,
            "top_model_share_pct": top_model_share_pct,
            "top_spend_model": top_spend_model,
            "top_spend_model_usd": top_spend_model_usd,
            "total_prs_mrs": int(prs_data.get("total", 0)),
            "longest_streak_days": longest_streak_days,
            "en_share_pct": en_share_pct,
            "id_share_pct": id_share_pct,
            "total_usd": round(total_usd, 2),
            "rage_share_pct": rage_stats["rage_share_pct"],
            "rage_prompt_count": rage_stats["rage_prompt_count"],
        },
    }
