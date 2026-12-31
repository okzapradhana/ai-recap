"""2026 per-million-token USD rates and model tier/thinking classifiers."""

from __future__ import annotations

import re

# Verified 2026 short-context public API rate cards (USD per million tokens).
# Sources: OpenAI, Anthropic, Google Gemini 4, Alibaba Qwen, Moonshot Kimi,
# DeepSeek, MiniMax, and Z.ai GLM. API-rate comparison only, not actual billing.
OFFICIAL_2026_RATES: dict[str, dict[str, float]] = {
    # OpenAI (short-context <=272K)
    "gpt-6.3-astra": {"input": 8.0, "output": 40.0, "cache_write": 10.0, "cache_read": 0.40},
    "gpt-6.2-astra": {"input": 8.0, "output": 40.0, "cache_write": 10.0, "cache_read": 0.40},
    "gpt-6-astra": {"input": 10.0, "output": 50.0, "cache_write": 12.5, "cache_read": 1.00},
    "gpt-6.2-sol": {"input": 2.0, "output": 10.0, "cache_write": 2.5, "cache_read": 0.10},
    "gpt-6.1-sol": {"input": 2.0, "output": 10.0, "cache_write": 2.5, "cache_read": 0.10},
    "gpt-6-sol": {"input": 2.0, "output": 10.0, "cache_write": 2.5, "cache_read": 0.20},
    "gpt-6.1-terra": {"input": 1.0, "output": 5.0, "cache_write": 1.25, "cache_read": 0.05},
    "gpt-6-luna": {"input": 0.10, "output": 0.50, "cache_write": 0.125, "cache_read": 0.01},
    "gpt-5.6-sol": {"input": 5.0, "output": 30.0, "cache_write": 6.25, "cache_read": 0.50},
    "gpt-5.6": {"input": 5.0, "output": 30.0, "cache_write": 6.25, "cache_read": 0.50},
    "gpt-5.6-terra": {"input": 2.0, "output": 12.0, "cache_write": 2.5, "cache_read": 0.20},
    "gpt-5.6-luna": {"input": 0.20, "output": 1.20, "cache_write": 0.25, "cache_read": 0.02},
    "gpt-5.5": {"input": 5.0, "output": 30.0, "cache_write": 6.25, "cache_read": 0.50},
    "gpt-5.4": {"input": 2.5, "output": 15.0, "cache_write": 3.125, "cache_read": 0.25},
    "gpt-5.4-mini": {"input": 0.75, "output": 4.50, "cache_write": 0.9375, "cache_read": 0.075},
    # Anthropic
    "claude-opus-5-5": {"input": 4.0, "output": 20.0, "cache_write": 5.0, "cache_read": 0.20},
    "claude-opus-5": {"input": 5.0, "output": 25.0, "cache_write": 6.25, "cache_read": 0.50},
    "claude-opus-4-8": {"input": 5.0, "output": 25.0, "cache_write": 6.25, "cache_read": 0.50},
    "claude-opus-4-7": {"input": 5.0, "output": 25.0, "cache_write": 6.25, "cache_read": 0.50},
    "claude-opus-4-6": {"input": 5.0, "output": 25.0, "cache_write": 6.25, "cache_read": 0.50},
    "claude-opus-4-5": {"input": 5.0, "output": 25.0, "cache_write": 6.25, "cache_read": 0.50},
    "claude-sonnet-4-5": {"input": 3.0, "output": 15.0, "cache_write": 3.75, "cache_read": 0.30},
    "claude-haiku-4-5": {"input": 0.80, "output": 4.0, "cache_write": 1.0, "cache_read": 0.08},
    # Google Gemini 4 (95% implicit cache read discount)
    "gemini-4-carbon": {"input": 4.0, "output": 20.0, "cache_write": 0.0, "cache_read": 0.20},
    "gemini-4-neon": {"input": 3.0, "output": 15.0, "cache_write": 0.0, "cache_read": 0.15},
    "gemini-4-hydrogen": {"input": 1.50, "output": 15.0, "cache_write": 0.0, "cache_read": 0.075},
    "gemini-helium": {"input": 1.50, "output": 7.50, "cache_write": 0.0, "cache_read": 0.075},
    # Alibaba Qwen / Moonshot Kimi / DeepSeek / MiniMax / Z.ai GLM
    "qwen3.5-plus": {"input": 0.40, "output": 1.60, "cache_write": 0.0, "cache_read": 0.04},
    "kimi-k2.5": {"input": 0.50, "output": 2.50, "cache_write": 0.0, "cache_read": 0.10},
    "deepseek-v4.1-flash": {"input": 0.30, "output": 1.20, "cache_write": 0.0, "cache_read": 0.006},
    "deepseek-v4-flash": {"input": 0.30, "output": 1.20, "cache_write": 0.0, "cache_read": 0.006},
    "deepseek-v4-pro": {"input": 1.32, "output": 3.96, "cache_write": 0.0, "cache_read": 0.044},
    "minimax-m2.5": {"input": 0.30, "output": 1.20, "cache_write": 0.375, "cache_read": 0.06},
    "minimax-m2.1": {"input": 0.30, "output": 1.20, "cache_write": 0.375, "cache_read": 0.06},
    "glm-5.2": {"input": 1.40, "output": 4.40, "cache_write": 0.0, "cache_read": 0.26},
}

# Ordered fallback substring families for legacy or regional model identifiers.
_MODEL_RATE_TABLE: tuple[tuple[tuple[str, ...], dict[str, float]], ...] = (
    # Anthropic
    (("claude-opus", "opus-5", "opus-4", "opus"), {"input": 5.0, "output": 25.0, "cache_write": 6.25, "cache_read": 0.50}),
    (("claude-sonnet", "sonnet"), {"input": 3.0, "output": 15.0, "cache_write": 3.75, "cache_read": 0.30}),
    (("claude-haiku", "haiku"), {"input": 0.80, "output": 4.0, "cache_write": 1.0, "cache_read": 0.08}),
    # OpenAI / Codex
    (("gpt-6", "gpt-5-pro", "o3-pro", "o1-pro"), {"input": 2.0, "output": 10.0, "cache_write": 2.5, "cache_read": 0.10}),
    (("gpt-4o-mini", "gpt-5-mini", "gpt-5-nano", "-mini", "-nano"), {"input": 0.40, "output": 1.60, "cache_write": 0.0, "cache_read": 0.10}),
    (("gpt-5", "gpt-4.1", "codex", "o3", "o4"), {"input": 2.50, "output": 10.0, "cache_write": 0.0, "cache_read": 0.625}),
    # DeepSeek (before generic "flash" so deepseek-*-flash maps to DeepSeek rates)
    (("deepseek-r1", "deepseek-reasoner"), {"input": 0.55, "output": 2.19, "cache_write": 0.0, "cache_read": 0.14}),
    (("deepseek",), {"input": 0.30, "output": 1.20, "cache_write": 0.0, "cache_read": 0.006}),
    # Google / Antigravity / Gemini
    (
        ("gemini-4-neon", "gemini-4-argon", "gemini-4-carbon", "gemini-3.1-pro", "gemini-2.5-pro", "gemini-pro"),
        {"input": 3.00, "output": 15.0, "cache_write": 0.0, "cache_read": 0.15},
    ),
    (
        ("gemini-4-hydrogen", "gemini-helium", "gemini-2.5-flash", "gemini-3", "flash"),
        {"input": 1.50, "output": 7.50, "cache_write": 0.0, "cache_read": 0.075},
    ),
    # Qwen
    (("qwen3.5-plus", "qwen3-coder", "qwen-max", "qwen-plus"), {"input": 0.40, "output": 1.60, "cache_write": 0.0, "cache_read": 0.04}),
    (("qwen",), {"input": 0.30, "output": 0.90, "cache_write": 0.0, "cache_read": 0.075}),
    # Kimi / Moonshot
    (("kimi", "moonshot"), {"input": 0.50, "output": 2.50, "cache_write": 0.0, "cache_read": 0.10}),
    # MiniMax
    (("minimax",), {"input": 0.30, "output": 1.20, "cache_write": 0.375, "cache_read": 0.06}),
    # Z.ai GLM
    (("glm",), {"input": 1.40, "output": 4.40, "cache_write": 0.0, "cache_read": 0.26}),
    # Muse Spark
    (("muse-spark", "muse"), {"input": 0.40, "output": 1.60, "cache_write": 0.0, "cache_read": 0.10}),
)

_DEFAULT_RATES: dict[str, float] = {
    "input": 2.00,
    "output": 8.00,
    "cache_write": 2.50,
    "cache_read": 0.50,
}

_FLAGSHIP_TOKENS = (
    "opus",
    "gpt-6",
    "gpt-5",
    "o1",
    "o3",
    "neon",
    "carbon",
    "argon",
    "deepseek-r1",
    "reasoner",
    "qwen-max",
    "sonnet-4.5",
    "sonnet-4-5",
    "sonnet-5",
)

_FAST_TOKENS = (
    "haiku",
    "flash",
    "hydrogen",
    "helium",
    "deepseek-chat",
    "deepseek-v3",
    "deepseek-v4",
    "qwen-turbo",
    "free",
)

_FAST_WORD_RE = re.compile(r"(?:^|[-_/.])(mini|nano)(?:$|[-_/.])")

_HIGH_EFFORT_VALUES = {"high", "xhigh", "extra", "max", "ultra"}
_HIGH_EFFORT_MODEL_RE = re.compile(r"(?:^|[-_])(xhigh|high|thinking|reasoner|r1|o1|o3|o4)(?:$|[-_])")

_DATE_SUFFIX_RE = re.compile(r"-(?:\d{8}|\d{4}-\d{2}-\d{2})$")
_VARIANT_SUFFIX_RE = re.compile(r"-(?:xhigh|high|medium|low|tiered|free|contributor)$")


def normalize_model_family(model: str) -> str:
    """Collapse effort, tier, date, and free-tier suffixes into a stable model family."""
    name = (model or "").lower().strip()
    if not name:
        return "unknown"
    name = _DATE_SUFFIX_RE.sub("", name)
    while True:
        updated = _VARIANT_SUFFIX_RE.sub("", name)
        if updated == name:
            break
        name = updated
    return name or "unknown"


def get_official_model_rates(model: str) -> dict[str, float] | None:
    """Return official 2026 short-context public API rates, or None if unpriced."""
    canonical = normalize_model_family(model)
    rates = OFFICIAL_2026_RATES.get(canonical)
    return dict(rates) if rates is not None else None


def get_model_rates(model: str) -> dict[str, float]:
    official = get_official_model_rates(model)
    if official is not None:
        return official
    name = (model or "").lower().strip()
    for patterns, rates in _MODEL_RATE_TABLE:
        for pat in patterns:
            if pat in name:
                return dict(rates)
    return dict(_DEFAULT_RATES)


def calculate_cost_usd(
    input_tokens: int,
    output_tokens: int,
    cache_write_tokens: int,
    cache_read_tokens: int,
    model: str,
) -> float:
    rates = get_model_rates(model)
    return (
        max(0, input_tokens) * rates["input"]
        + max(0, output_tokens) * rates["output"]
        + max(0, cache_write_tokens) * rates["cache_write"]
        + max(0, cache_read_tokens) * rates["cache_read"]
    ) / 1_000_000.0


def classify_model_tier(model: str) -> str:
    name = (model or "").lower().strip()
    if not name:
        return "mid"
    # Fast tokens checked after flagship-pro exclusions so e.g. gpt-5-mini is fast.
    if any(tok in name for tok in _FAST_TOKENS) or _FAST_WORD_RE.search(name):
        return "fast"
    if any(tok in name for tok in _FLAGSHIP_TOKENS) or re.search(r"(?:^|[-_])pro(?:$|[-_])", name):
        return "flagship"
    return "mid"


def is_high_thinking_model(
    model: str,
    effort: str | None = None,
    reasoning_tokens: int = 0,
    has_thinking_block: bool = False,
) -> bool:
    if has_thinking_block or reasoning_tokens > 0:
        return True
    eff = (effort or "").lower().strip()
    if eff in _HIGH_EFFORT_VALUES:
        return True
    if eff in {"low", "minimal", "none"}:
        return False
    name = (model or "").lower().strip()
    if not name:
        return False
    if "low" in name and "xhigh" not in name and "high" not in name:
        return False
    return bool(_HIGH_EFFORT_MODEL_RE.search(name))
