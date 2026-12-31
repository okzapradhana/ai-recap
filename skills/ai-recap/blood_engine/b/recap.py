"""Render-facing aggregates and captions for the bilingual 2026 story."""
import json
import os
from datetime import date
from pathlib import Path

data = json.loads(Path(os.environ.get("AI_RECAP_DATA", Path(__file__).with_name("recap-data.json"))).read_text(encoding="utf-8"))
volume = data["volume"]
calendar = data["calendar"]
peak = data["peak"]
tools = data["tools"]
models = data["models"]
repos = data["repos"]
prs_mrs = data.get("prs_mrs")
words = data["words"]
language = data["language"]
frustration = data["frustration"]
cost = data["cost"]
profile = data["profile"]
animal = profile["name_en"]
days = [cell["sessions"] for cell in calendar["heatmap"]]
palette = ["#ffd477", "#82e7cf", "#ff9aa6", "#beafff", "#ff9960", "#a1caff", "#bce48a", "#f0bddb"]
months_id = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()


def local_number(value, lang):
    txt = f"{value:,}"
    return txt if lang == "en" else txt.translate(str.maketrans(",.", ".,"))


def cost_label(lang):
    return ("$" if lang == "en" else "US$") + local_number(round(cost["usd"]), lang) if cost["usd"] is not None else "—"


def cost_rows(rows, n=4):
    """Keep major priced entries and fold the remainder into a final slice."""
    paid = [row for row in rows if row["usd"] is not None]
    if len(paid) <= n:
        return paid
    tail = paid[n-1:]
    return paid[:n-1] + [{
        "name": "", "usd": sum(row["usd"] for row in tail),
        "tokens": sum(row["tokens"] for row in tail),
    }]


def short_tokens(value, lang):
    if value >= 1e9:
        return local_number(round(value / 1e9, 2), lang) + ("B" if lang == "en" else " M")
    if value >= 1e6:
        return local_number(round(value / 1e6, 1), lang) + ("M" if lang == "en" else " jt")
    return local_number(value, lang)


def date_label(lang):
    if not peak["date"]:
        return "Unavailable" if lang == "en" else "Tidak tersedia"
    day = date.fromisoformat(peak["date"])
    return day.strftime("%b %d").replace(" 0", " ") if lang == "en" else f"{day.day} {months_id[day.month-1]}"


def captions(lang):
    en = lang == "en"
    def n(x): return local_number(x, lang)
    w = words["top_words"][0] if words["top_words"] else None
    usd = cost_label(lang)
    streak = calendar["longest_streak_days"]
    pr_total = prs_mrs["total"] if isinstance(prs_mrs, dict) and prs_mrs.get("total") is not None else None
    top_repo = repos[0]["repo"] if repos else None
    top_model = models[0] if models else {"model": "Unavailable" if en else "Tidak tersedia", "hours": 0}
    tool = tools[0] if tools else {"display_name": "Unavailable" if en else "Tidak tersedia", "hours": 0}
    if en:
        pr_cap = f"{n(pr_total)} verified PRs/MRs opened in 2026." if pr_total is not None else "PR and MR totals are unverified."
        repo_cap = f"{top_repo} led my 2026 repos. {pr_cap}" if top_repo else f"The most active repositories. {pr_cap}"
        return [
            f'{len(tools)} tools and {n(volume["total_sessions"])} main sessions in local logs.',
            f'{n(volume["total_active_hours"])} active hours across {n(volume["total_sessions"])} sessions.',
            f'{streak} days in a row, with {calendar["active_days"]} active days overall.',
            f'{date_label(lang)} was busiest, at {n(peak["active_hours"])} active hours.',
            f'{top_model["model"]} led my AI models at {n(top_model["hours"])} hours.',
            f'{tool["display_name"]} led my AI harnesses at {n(tool["hours"])} hours.',
            repo_cap,
            f'“{w["word"]}” appeared in {w["count"]} prompts.' if w else 'Recurring words in my prompts.',
            f'{n(language["human_shares"]["en_pct"])}% English and {n(language["human_shares"]["id_pct"])}% Indonesian across human-language prompts.',
            f'{n(frustration["rage_prompt_count"])} rage prompts ({n(frustration["rage_share_pct"])}% of all prompts).',
            f'{usd} estimated API equivalent across logged usage.',
            f'My AI animal profile is {animal}.',
            f'My 2026 AI Recap. {tool["display_name"]}, {top_model["model"]}, {n(pr_total)} verified PRs/MRs, and a {streak}-day streak.' if pr_total is not None else f'My 2026 AI Recap. {tool["display_name"]}, {top_model["model"]}, and a {streak}-day streak.',
        ]
    pr_cap_id = f"{n(pr_total)} PR/MR terverifikasi dibuka sepanjang 2026." if pr_total is not None else "Total PR dan MR belum terverifikasi."
    repo_cap_id = f"{top_repo} jadi repo teratas 2026. {pr_cap_id}" if top_repo else f"Repo yang paling aktif. {pr_cap_id}"
    return [
        f'{len(tools)} tool dan {n(volume["total_sessions"])} sesi utama di log lokal.',
        f'{n(volume["total_active_hours"])} jam aktif dari {n(volume["total_sessions"])} sesi.',
        f'{streak} hari beruntun dari {calendar["active_days"]} hari aktif.',
        f'{date_label(lang)} paling sibuk, dengan {n(peak["active_hours"])} jam aktif.',
        f'{top_model["model"]} memimpin model AI dengan {n(top_model["hours"])} jam.',
        f'{tool["display_name"]} memimpin harness AI dengan {n(tool["hours"])} jam.',
        repo_cap_id,
        f'“{w["word"]}” muncul di {w["count"]} prompt.' if w else 'Kata yang sering muncul di prompt-ku.',
        f'{n(language["human_shares"]["en_pct"])}% Inggris dan {n(language["human_shares"]["id_pct"])}% Indonesia di seluruh prompt bahasa manusia.',
        f'{n(frustration["rage_prompt_count"])} rage prompt ({n(frustration["rage_share_pct"])}% dari semua prompt).',
        f'{usd} estimasi setara API untuk pemakaian tercatat.',
        f'Profil hewan AI-ku adalah {animal}.',
        f'Recap AI 2026-ku. {tool["display_name"]}, {top_model["model"]}, {n(pr_total)} PR/MR terverifikasi, dan {streak} hari beruntun.' if pr_total is not None else f'Recap AI 2026-ku. {tool["display_name"]}, {top_model["model"]}, dan {streak} hari beruntun.',
    ]
