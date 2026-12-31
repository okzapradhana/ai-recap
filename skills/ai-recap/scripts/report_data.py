"""Map scan output to the 13-beat Blood report."""
from collections import defaultdict

from .pricing import get_official_model_rates, normalize_model_family

TOKEN_FIELDS = {
    "input": "input_tokens", "output": "output_tokens",
    "cache_write": "cache_write_tokens", "cache_read": "cache_read_tokens",
}


def api_estimate(results):
    totals = dict.fromkeys(TOKEN_FIELDS, 0)
    by_model = defaultdict(lambda: {"amount": 0.0, "tokens": 0, "priced": 0})
    by_tool = defaultdict(lambda: {"amount": 0.0, "tokens": 0, "priced": 0})
    for tool in results:
        for session in tool.sessions:
            for record in session.token_records:
                if record.estimated:
                    continue
                buckets = {key: max(0, getattr(record, field)) for key, field in TOKEN_FIELDS.items()}
                count = sum(buckets.values())
                if not count:
                    continue
                rates = get_official_model_rates(record.model)
                amount = sum(buckets[k] * rates[k] for k in buckets) / 1_000_000 if rates else 0.0
                for key, value in buckets.items():
                    totals[key] += value
                for row in (by_model[normalize_model_family(record.model)], by_tool[tool.display_name]):
                    row["tokens"] += count
                    if rates is not None:
                        row["amount"] += amount
                        row["priced"] += count

    def breakdown(group):
        return [
            {"name": name, "usd": round(row["amount"], 4) if row["priced"] else None,
             "tokens": row["tokens"], "priced_tokens": row["priced"]}
            for name, row in sorted(group.items(), key=lambda item: (-item[1]["amount"], item[0]))
        ]

    priced_tokens = sum(row["priced"] for row in by_model.values())
    return {
        **totals,
        "usd": round(sum(row["amount"] for row in by_model.values()), 2) if priced_tokens else None,
        "recorded": sum(totals.values()),
        "priced": priced_tokens,
        "by_model": breakdown(by_model),
        "by_tool": breakdown(by_tool),
    }


def report_data(metrics, results):
    source = metrics["meta"]["prs_source"].split("+")
    pr = metrics["beat_06"]
    verified = {}
    if "gh" in source:
        verified["github_prs"] = pr["github_prs"]
    if "glab" in source:
        verified["gitlab_mrs"] = pr["gitlab_mrs"]
    rage = dict(metrics["beat_09"])
    rage.pop("sample_receipts", None)
    # Only use fixed phrases identified by the classifier in actual prompts.
    wording = rage.get("wording_triggers", [])
    rage["example_quote"] = wording[0]["wording"] if wording else None
    return {
        "year": metrics["meta"]["year"],
        "volume": metrics["beat_02"],
        "calendar": metrics["beat_03"],
        "peak": metrics["beat_04"],
        "tools": metrics["beat_05"]["tools"],
        "models": metrics["beat_05"]["models_by_hours"],
        "repos": pr["top_repos"],
        "prs_mrs": {
            **verified,
            "total": sum(verified.values()) if verified else None,
            "local_merges": pr["git_merge_fallback"],
        },
        "words": metrics["beat_07"],
        "language": metrics["beat_08"],
        "frustration": rage,
        "cost": api_estimate(results),
        "profile": metrics["beat_11"],
    }
