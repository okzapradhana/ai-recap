"""Beat 09 xQc mode rage detector and --clean profanity masking."""

from __future__ import annotations

import re
from collections import Counter

from .models import SessionRecord

_PROFANITY_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bfuck[a-z]*\b", re.IGNORECASE),
    re.compile(r"\bshit[a-z]*\b", re.IGNORECASE),
    re.compile(r"\bbullshit\b", re.IGNORECASE),
    re.compile(r"\bwtf\b", re.IGNORECASE),
    re.compile(r"\bdamn[a-z]*\b", re.IGNORECASE),
    re.compile(r"\bbitch[a-z]*\b", re.IGNORECASE),
    re.compile(r"\basshole[a-z]*\b", re.IGNORECASE),
    re.compile(r"\banjing\b", re.IGNORECASE),
    re.compile(r"\banjir\b", re.IGNORECASE),
    re.compile(r"\banjay\b", re.IGNORECASE),
    re.compile(r"\bbangsat\b", re.IGNORECASE),
    re.compile(r"\bkontol\b", re.IGNORECASE),
    re.compile(r"\bmemek\b", re.IGNORECASE),
    re.compile(r"\bngentot\b", re.IGNORECASE),
    re.compile(r"\bgoblok\b", re.IGNORECASE),
    re.compile(r"\bgoblog\b", re.IGNORECASE),
    re.compile(r"\btolol\b", re.IGNORECASE),
    re.compile(r"\bbego\b", re.IGNORECASE),
    re.compile(r"\btai\b", re.IGNORECASE),
    re.compile(r"\bbajingan\b", re.IGNORECASE),
    re.compile(r"\basu\b", re.IGNORECASE),
    re.compile(r"\bkampret\b", re.IGNORECASE),
    re.compile(r"\bbrengsek\b", re.IGNORECASE),
    re.compile(r"\bjancok\b", re.IGNORECASE),
)

_IMPATIENT_RES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("just continue", re.compile(r"\bjust\s+continue\b", re.IGNORECASE)),
    ("just do it", re.compile(r"\bjust\s+do\s+it\b", re.IGNORECASE)),
    ("continue", re.compile(r"\bcontinue\b", re.IGNORECASE)),
    ("proceed", re.compile(r"\bproceed\b", re.IGNORECASE)),
    ("do it", re.compile(r"\bdo\s+it\b", re.IGNORECASE)),
    ("go ahead", re.compile(r"\bgo\s+ahead\b", re.IGNORECASE)),
    ("hurry", re.compile(r"\bhurry\b", re.IGNORECASE)),
    ("faster", re.compile(r"\bfaster\b", re.IGNORECASE)),
    ("lanjutin", re.compile(r"\blanjutin\b", re.IGNORECASE)),
    ("lanjut", re.compile(r"\blanjut\b", re.IGNORECASE)),
    ("gaskeun", re.compile(r"\bgaskeun\b", re.IGNORECASE)),
    ("gas", re.compile(r"\bgas\b", re.IGNORECASE)),
    ("terserah", re.compile(r"\bterserah\b", re.IGNORECASE)),
    ("cepetan", re.compile(r"\bcepetan\b", re.IGNORECASE)),
    ("cepet", re.compile(r"\bcepet\b", re.IGNORECASE)),
    ("langsung aja", re.compile(r"\blangsung\s+aja\b", re.IGNORECASE)),
    ("buruan", re.compile(r"\bburuan\b", re.IGNORECASE)),
)

_FRUSTRATION_RES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("don't fucking care", re.compile(r"\bdon'?t\s+fucking\s+care\b", re.IGNORECASE)),
    ("why the fuck", re.compile(r"\bwhy\s+the\s+fuck\b", re.IGNORECASE)),
    ("what the hell", re.compile(r"\bwhat\s+the\s+hell\b", re.IGNORECASE)),
    ("wtf", re.compile(r"\bwtf\b", re.IGNORECASE)),
    ("wth", re.compile(r"\bwth\b", re.IGNORECASE)),
    ("why did you", re.compile(r"\bwhy\s+did\s+you\b", re.IGNORECASE)),
    ("still broken", re.compile(r"\bstill\s+broken\b", re.IGNORECASE)),
    ("still failing", re.compile(r"\bstill\s+failing\b", re.IGNORECASE)),
    ("still not working", re.compile(r"\bstill\s+not\s+working\b", re.IGNORECASE)),
    ("doesn't work", re.compile(r"\bdoesn'?t\s+work\b", re.IGNORECASE)),
    ("fix it", re.compile(r"\bfix\s+it\b", re.IGNORECASE)),
    ("you broke", re.compile(r"\byou\s+broke\b", re.IGNORECASE)),
    ("stop doing", re.compile(r"\bstop\s+doing\b", re.IGNORECASE)),
    ("wrong again", re.compile(r"\bwrong\s+again\b", re.IGNORECASE)),
    ("no!", re.compile(r"\bno!", re.IGNORECASE)),
    ("anjir", re.compile(r"\banjir\b", re.IGNORECASE)),
    ("anjing", re.compile(r"\banjing\b", re.IGNORECASE)),
    ("bangsat", re.compile(r"\bbangsat\b", re.IGNORECASE)),
    ("goblok", re.compile(r"\bgoblok\b", re.IGNORECASE)),
    ("goblog", re.compile(r"\bgoblog\b", re.IGNORECASE)),
    ("tolol", re.compile(r"\btolol\b", re.IGNORECASE)),
    ("kok malah", re.compile(r"\bkok\s+malah\b", re.IGNORECASE)),
    ("kenapa sih", re.compile(r"\bkenapa\s+sih\b", re.IGNORECASE)),
    ("masih error", re.compile(r"\bmasih\s+error\b", re.IGNORECASE)),
    ("masih rusak", re.compile(r"\bmasih\s+rusak\b", re.IGNORECASE)),
    ("gak jalan", re.compile(r"\bgak?\s+jalan\b", re.IGNORECASE)),
    ("ngaco", re.compile(r"\bngaco\b", re.IGNORECASE)),
    ("apaan sih", re.compile(r"\bapaan\s+sih\b", re.IGNORECASE)),
    ("bukan gitu", re.compile(r"\bbukan\s+gitu\b", re.IGNORECASE)),
    ("salah lagi", re.compile(r"\bsalah\s+lagi\b", re.IGNORECASE)),
)

_FULL_RESET_RES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("start over", re.compile(r"\bstart\s+over\b", re.IGNORECASE)),
    ("revert everything", re.compile(r"\brevert\s+everything\b", re.IGNORECASE)),
    ("revert all", re.compile(r"\brevert\s+all\b", re.IGNORECASE)),
    ("delete everything", re.compile(r"\bdelete\s+everything\b", re.IGNORECASE)),
    ("delete it", re.compile(r"\bdelete\s+it\b", re.IGNORECASE)),
    ("scrap it", re.compile(r"\bscrap\s+it\b", re.IGNORECASE)),
    ("throw it away", re.compile(r"\bthrow\s+it\s+away\b", re.IGNORECASE)),
    ("from scratch", re.compile(r"\bfrom\s+scratch\b", re.IGNORECASE)),
    ("reset everything", re.compile(r"\breset\s+everything\b", re.IGNORECASE)),
    ("ulang dari awal", re.compile(r"\bulang\s+dari\s+awal\b", re.IGNORECASE)),
    ("hapus semua", re.compile(r"\bhapus\s+semua\b", re.IGNORECASE)),
    ("revert semua", re.compile(r"\brevert\s+semua\b", re.IGNORECASE)),
    ("batalin semua", re.compile(r"\bbatalin\s+semua\b", re.IGNORECASE)),
)

_ALLOWED_ACRONYMS = frozenset({
    "API", "SQL", "HTML", "CSS", "JSON", "HTTP", "HTTPS", "URL", "URI", "CLI",
    "PR", "MR", "USD", "WIB", "UTC", "MCP", "GPU", "MP4", "WAV", "PNG", "SVG",
    "DOM", "TDD", "RFC", "SDK", "IDE", "CPU", "RAM", "PDF", "CSV", "XML", "JWT",
    "SSH", "DNS", "TLS", "SSL", "AWS", "GCP", "IOS", "MAC", "ENV", "EOL", "EOF",
    "UUID", "YAML", "TOML", "CORS", "REST", "GRPC", "CRUD", "AUTH", "OAUTH",
    "LLM", "RAG", "SDK", "NPM", "PNPM", "YARN", "VITE", "NEXT", "DOCS", "README",
})

_UPPER_TOKEN_RE = re.compile(r"\b[A-Z]{3,}\b")
_REPEATED_PUNCT_RE = re.compile(r"\?{2,}|!{2,}|\?!|!\?")
_CORRECTIVE_WORDS = frozenset({
    "no", "wait", "stop", "fix", "still", "wrong", "bukan", "salah", "jangan", "lanjut", "ulang", "revert",
})


def _mask_word(match: re.Match[str]) -> str:
    word = match.group(0)
    if len(word) <= 2:
        return word[0] + "*" * (len(word) - 1)
    if len(word) == 3:
        return word[0] + "**"
    return word[0] + "*" * (len(word) - 2) + word[-1]


def mask_profanity(text: str) -> str:
    if not text:
        return ""
    masked = text
    for pat in _PROFANITY_PATTERNS:
        masked = pat.sub(_mask_word, masked)
    return masked


def _has_all_caps_run(text: str) -> bool:
    tokens = re.findall(r"[A-Za-z]{2,}", text)
    run = 0
    for tok in tokens:
        if len(tok) >= 3 and tok.isupper() and tok not in _ALLOWED_ACRONYMS:
            run += 1
            if run >= 2:
                return True
        else:
            run = 0
    return False


def score_prompt_rage(text: str, seconds_since_prev: float | None = None) -> dict:
    raw = (text or "").strip()
    if not raw:
        return {"is_rage": False, "buckets": [], "triggers": [], "is_rapid_followup": False}

    words = re.findall(r"[A-Za-z0-9']+", raw)
    word_count = len(words)
    lower_words = {w.lower() for w in words}

    buckets: list[str] = []
    triggers: list[tuple[str, str]] = []

    # 1. Impatient commands (require short directive <= 10 words, except explicit multi-word phrases)
    matched_impatient = False
    for label, pat in _IMPATIENT_RES:
        if pat.search(raw):
            is_multi = " " in label
            if is_multi or word_count <= 10:
                # Avoid double-reporting "continue" when "just continue" matched
                if label == "continue" and any(lbl == "just continue" for lbl, _ in triggers):
                    continue
                if label == "do it" and any(lbl == "just do it" for lbl, _ in triggers):
                    continue
                if label == "lanjut" and any(lbl == "lanjutin" for lbl, _ in triggers):
                    continue
                triggers.append(("impatient", label))
                matched_impatient = True
    if matched_impatient:
        buckets.append("impatient")

    # 2. Frustration and profanity
    matched_frustration = False
    for label, pat in _FRUSTRATION_RES:
        if pat.search(raw):
            triggers.append(("frustration", label))
            matched_frustration = True
    if matched_frustration:
        buckets.append("frustration")

    # 4. Full resets
    matched_reset = False
    for label, pat in _FULL_RESET_RES:
        if pat.search(raw):
            triggers.append(("full_reset", label))
            matched_reset = True
    if matched_reset:
        buckets.append("full_reset")

    # 3. Intensity markers (ALL-CAPS run, repeated punctuation, or <=45s rapid corrective follow-up)
    matched_intensity = False
    if _has_all_caps_run(raw):
        triggers.append(("intensity", "all-caps run"))
        matched_intensity = True
    punct_match = _REPEATED_PUNCT_RE.search(raw)
    if punct_match:
        triggers.append(("intensity", punct_match.group(0)))
        matched_intensity = True

    is_rapid_followup = False
    if seconds_since_prev is not None and 0 <= seconds_since_prev <= 45.0:
        has_corrective = bool(lower_words & _CORRECTIVE_WORDS)
        if (word_count <= 12 and has_corrective) or bool(buckets):
            is_rapid_followup = True
            matched_intensity = True
            triggers.append(("intensity", "rapid follow-up"))

    if matched_intensity:
        buckets.append("intensity")

    return {
        "is_rage": bool(buckets),
        "buckets": buckets,
        "triggers": triggers,
        "is_rapid_followup": is_rapid_followup,
    }


def _truncate_receipt(text: str, max_len: int = 90) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= max_len:
        return compact
    return compact[: max_len - 3].rstrip() + "..."


def analyze_rage(
    sessions: list[SessionRecord],
    clean: bool = False,
) -> tuple[dict, set[tuple[str, int]]]:
    total_prompts = 0
    rage_prompt_count = 0
    impatient_command_count = 0
    full_reset_count = 0
    rapid_followup_count = 0
    longest_rage_streak = 0
    bucket_counts: Counter[str] = Counter()
    trigger_counts: Counter[tuple[str, str]] = Counter()
    sample_receipts: list[str] = []
    rage_keys: set[tuple[str, int]] = set()

    for session in sessions:
        prev_ts = None
        current_streak = 0
        # Sort prompts chronologically within the session while keeping original index tracking
        indexed_prompts = sorted(
            enumerate(session.prompts),
            key=lambda pair: pair[1].timestamp,
        )
        for orig_idx, prompt in indexed_prompts:
            total_prompts += 1
            delta = (prompt.timestamp - prev_ts).total_seconds() if prev_ts is not None else None
            prev_ts = prompt.timestamp

            result = score_prompt_rage(prompt.text, seconds_since_prev=delta)
            if result["is_rage"]:
                rage_prompt_count += 1
                rage_keys.add((session.session_id, orig_idx))
                current_streak += 1
                if current_streak > longest_rage_streak:
                    longest_rage_streak = current_streak

                for b in result["buckets"]:
                    bucket_counts[b] += 1
                if "impatient" in result["buckets"]:
                    impatient_command_count += 1
                if "full_reset" in result["buckets"]:
                    full_reset_count += 1
                if result["is_rapid_followup"]:
                    rapid_followup_count += 1

                for bucket, trig in result["triggers"]:
                    trigger_counts[(bucket, trig)] += 1

                if len(sample_receipts) < 3 and len(prompt.text.strip()) >= 4:
                    receipt = _truncate_receipt(prompt.text)
                    sample_receipts.append(mask_profanity(receipt) if clean else receipt)
            else:
                current_streak = 0

    rage_share_pct = round((rage_prompt_count / total_prompts) * 100.0, 1) if total_prompts > 0 else 0.0

    top_triggers = []
    for (bucket, trig), count in trigger_counts.most_common(5):
        label = mask_profanity(trig) if clean else trig
        top_triggers.append({"trigger": label, "bucket": bucket, "count": count})

    return (
        {
            "total_prompts": total_prompts,
            "rage_prompt_count": rage_prompt_count,
            "rage_share_pct": rage_share_pct,
            "impatient_command_count": impatient_command_count,
            "full_reset_count": full_reset_count,
            "rapid_followup_count": rapid_followup_count,
            "longest_rage_streak": longest_rage_streak,
            "bucket_counts": {
                "impatient": bucket_counts.get("impatient", 0),
                "frustration": bucket_counts.get("frustration", 0),
                "intensity": bucket_counts.get("intensity", 0),
                "full_reset": bucket_counts.get("full_reset", 0),
            },
            "top_triggers": top_triggers,
            "sample_receipts": sample_receipts,
            "clean_mode": clean,
        },
        rage_keys,
    )
