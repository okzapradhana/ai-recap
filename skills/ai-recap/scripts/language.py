"""Offline English and Indonesian prompt classifier and term frequency analyzer."""

from __future__ import annotations

import re
from collections import Counter

_FENCED_CODE_RE = re.compile(r"```[\s\S]*?```", re.MULTILINE)
_INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
_ATTACH_RE = re.compile(r"\[(?:Image|File|Pasted text)[^\]]*\]", re.IGNORECASE)
_SKILL_LINK_RE = re.compile(r"\[\$[\w-]+\]\([^)]+\)")
_MINIFIED_SIG_RE = re.compile(
    r"(!function\(|function\s*\([^)]*\)\s*\{|Object\.assign\(|createElement\(|__esModule|module\.exports\s*=|webpackJsonp)"
)
_CODE_SYMBOLS = frozenset("{}[]();=<>|\\\"'`:")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_XML_TAG_BLOCK_RE = re.compile(r"<([a-zA-Z][\w:-]*)[^>]*>[\s\S]*?</\1>")
_XML_TAG_RE = re.compile(r"</?[a-zA-Z][\w:-]*(?:\s+[^>]*)?>")
_UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.IGNORECASE)
_HEX_RE = re.compile(r"\b0x[0-9a-f]+\b|\b[0-9a-f]{16,}\b", re.IGNORECASE)
_PATH_RE = re.compile(r"(?:~|\.{1,2})?/(?:[\w.\-]+/)+[\w.\-]*")
_FLAG_RE = re.compile(r"(?:^|\s)--?[a-zA-Z][\w\-]*")
_ALPHA_WORD_RE = re.compile(r"[a-zA-Z]+(?:'[a-zA-Z]+)?")

_ID_LEXICON = frozenset({
    "yang", "dan", "di", "ke", "dari", "ini", "itu", "aku", "saya", "kamu", "kita",
    "bisa", "tidak", "gak", "ga", "nggak", "enggak", "aja", "saja", "udah", "sudah",
    "belum", "lagi", "buat", "untuk", "dengan", "sama", "kalo", "kalau", "jadi",
    "mau", "tolong", "coba", "lanjut", "lanjutin", "benerin", "ubah", "tambah",
    "hapus", "cek", "lihat", "kenapa", "kok", "malah", "banget", "dong", "sih",
    "deh", "nih", "yah", "lah", "masih", "tetap", "jangan", "harus", "pakai",
    "pake", "kayak", "kaya", "gimana", "bagaimana", "sekarang", "dulu", "nanti",
    "terus", "ulang", "awal", "terserah", "gas", "gaskeun", "anjir", "anjing",
    "bangsat", "goblok", "goblog", "tolol", "errornya", "filenya", "kodenya",
    "jalan", "kemarin", "bukan", "salah", "rusak", "ngaco", "apaan", "cuma",
    "pas", "karena", "biar", "supaya", "kalopun", "tapi", "tetapi", "juga", "atau",
    "kalimat", "simpan", "tombol", "halaman", "tampilan", "bagian", "lebih",
    "kurang", "semua", "sebagian", "sedikit", "banyak", "cepat", "cepet", "cepetan",
    "buruan", "langsung", "iya", "yah", "oke", "siap", "udah", "belom", "emangnya",
    "memang", "kayaknya", "mungkin", "pasti", "bisa", "harus", "perlu", "butuh",
})

_ID_STRONG_LEXICON = frozenset({
    "yang", "dan", "tidak", "gak", "nggak", "enggak", "aja", "saja", "udah", "sudah",
    "belum", "untuk", "dengan", "kalo", "kalau", "tolong", "lanjut", "lanjutin",
    "benerin", "ubah", "tambah", "hapus", "kenapa", "kok", "malah", "banget",
    "dong", "sih", "deh", "nih", "masih", "jangan", "harus", "pakai", "pake",
    "gimana", "bagaimana", "sekarang", "nanti", "ulang", "terserah", "anjir",
    "anjing", "bangsat", "goblok", "errornya", "filenya", "kodenya", "karena",
    "bukan", "salah", "kemarin", "jalan", "semua", "tapi", "biar", "supaya",
    "tombol", "simpan", "halaman", "tampilan", "lebih", "cepat", "cepet",
})

_EN_LEXICON = frozenset({
    "the", "and", "for", "with", "this", "that", "from", "have", "should", "would",
    "could", "please", "make", "fix", "add", "update", "remove", "check", "why",
    "how", "what", "where", "when", "still", "broken", "continue", "just", "proceed",
    "revert", "start", "over", "don't", "doesn't", "can't", "won't", "let's",
    "into", "about", "after", "before", "without", "between", "file", "files",
    "test", "tests", "build", "run", "code", "error", "function", "refactor",
    "implement", "create", "change", "verify", "all", "are", "was", "were", "been",
    "will", "can", "not", "but", "you", "your", "our", "their", "them", "these",
    "those", "then", "also", "only", "need", "want", "like", "more", "some",
    "any", "each", "every", "same", "next", "last", "work", "working", "unit",
    "module", "authentication", "branch", "commit", "merge", "delete", "clean",
    "write", "read", "show", "find", "search", "move", "rename", "debug", "failing",
    "sure", "go", "ahead", "lgtm", "looks", "good", "great", "nice", "cool",
    "thanks", "thank", "done", "ready", "let", "see", "try", "use", "using",
    "page", "screen", "button", "card", "design", "layout", "style", "color",
    "text", "font", "image", "video", "audio", "sound", "share", "chart",
    "model", "tool", "prompt", "session",
})

_EN_STRONG_LEXICON = frozenset({
    "the", "with", "this", "that", "from", "have", "should", "would", "could",
    "please", "make", "why", "how", "what", "where", "when", "still", "broken",
    "continue", "just", "proceed", "revert", "don't", "doesn't", "can't", "won't",
    "let's", "into", "about", "after", "before", "without", "between", "refactor",
    "implement", "verify", "are", "was", "were", "been", "will", "not", "your",
    "our", "their", "these", "those", "need", "want", "work", "working", "failing",
    "authentication", "module", "unit", "tests",
})

_EN_NYA_EXCLUSIONS = frozenset({"canyon", "kenya", "anya", "sonya", "tanya"})
_ID_DI_EXCLUDED_PREFIXES = ("diff", "dir", "disp", "dist", "div", "diag", "dict", "dig", "dim", "dis", "direct", "dialog")

_STOP_WORDS = frozenset({
    # English stop words
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when", "where",
    "while", "for", "with", "without", "into", "onto", "from", "to", "of", "in",
    "on", "at", "by", "as", "is", "am", "are", "was", "were", "be", "been", "being",
    "do", "does", "did", "have", "has", "had", "will", "would", "shall", "should",
    "can", "could", "may", "might", "must", "this", "that", "these", "those",
    "it", "its", "i", "me", "my", "we", "our", "you", "your", "he", "she", "they",
    "them", "their", "what", "which", "who", "whom", "how", "why", "not", "no",
    "yes", "so", "too", "very", "just", "also", "only", "more", "some", "any",
    "all", "each", "every", "both", "about", "after", "before", "between", "over",
    "under", "up", "down", "out", "off", "here", "there", "now", "please", "let's",
    "don't", "doesn't", "can't", "won't", "didn't", "isn't", "aren't", "right",
    # Indonesian stop words
    "yang", "dan", "di", "ke", "dari", "ini", "itu", "aku", "saya", "kamu", "kita",
    "kami", "mereka", "bisa", "tidak", "gak", "ga", "nggak", "enggak", "aja", "saja",
    "udah", "sudah", "belum", "belom", "lagi", "buat", "untuk", "dengan", "sama",
    "kalo", "kalau", "jadi", "mau", "tolong", "coba", "dong", "sih", "deh", "nih",
    "yah", "lah", "ya", "tapi", "tetapi", "juga", "atau", "karena", "biar", "supaya",
    "apa", "ada", "akan", "pada", "dalam", "seperti", "sebagai", "oleh", "ini",
    "itu", "nya", "kok", "pun", "kan", "ke", "di", "yg", "dg", "utk", "dgn", "gw",
    "gue", "lu", "lo", "mas", "bro", "kak", "ok", "oke", "siap",
    # Code and technical noise tokens
    "const", "let", "var", "return", "import", "export", "from", "def", "class",
    "function", "true", "false", "null", "none", "undefined", "http", "https",
    "json", "yaml", "toml", "xml", "html", "css", "file", "files", "path", "dir",
    "stdout", "stderr", "argv", "args", "dict", "list", "self", "this", "async",
    "await", "try", "catch", "except", "print", "console", "log",
    "object", "void", "concat", "length", "typeof", "createelement", "assign",
    "prototype", "window", "document", "string", "number", "boolean", "array",
    "promise", "module", "require", "index", "value", "props", "state", "style",
    "width", "height", "arguments", "symbol", "classname", "div", "span",
    "md", "ts", "tsx", "js", "jsx", "py", "sh", "png", "jpg", "svg", "mp4", "wav",
})


def strip_code_from_prompt(text: str) -> str:
    if not text:
        return ""
    cleaned = _FENCED_CODE_RE.sub(" ", text)
    cleaned = _ATTACH_RE.sub(" ", cleaned)
    cleaned = _SKILL_LINK_RE.sub(" ", cleaned)

    kept_lines: list[str] = []
    for raw_line in cleaned.splitlines():
        s = raw_line.strip()
        if not s:
            continue
        if len(s) > 200:
            m_min = _MINIFIED_SIG_RE.search(s)
            if m_min:
                s = s[: m_min.start()].strip()
                if not s:
                    continue
        if len(s) > 240:
            sample = s[:1000]
            sym_count = sum(1 for ch in sample if ch in _CODE_SYMBOLS)
            if sym_count / len(sample) > 0.07:
                continue
        kept_lines.append(s)

    cleaned = "\n".join(kept_lines)
    cleaned = _INLINE_CODE_RE.sub(" ", cleaned)
    cleaned = _XML_TAG_BLOCK_RE.sub(" ", cleaned)
    cleaned = _XML_TAG_RE.sub(" ", cleaned)
    cleaned = _URL_RE.sub(" ", cleaned)
    cleaned = _UUID_RE.sub(" ", cleaned)
    cleaned = _HEX_RE.sub(" ", cleaned)
    cleaned = _PATH_RE.sub(" ", cleaned)
    cleaned = _FLAG_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def _tokenize_alpha(text: str) -> list[str]:
    return [tok.lower() for tok in _ALPHA_WORD_RE.findall(text)]


def _is_id_morph_hint(word: str) -> bool:
    if len(word) < 5:
        return False
    if word.endswith("nya") and word not in _EN_NYA_EXCLUSIONS and not word.endswith(("anya", "onya")):
        return True
    if word.startswith("meng") or word.startswith("meny"):
        return True
    if word.startswith("di") and len(word) >= 6 and not word.startswith(_ID_DI_EXCLUDED_PREFIXES):
        if word.endswith(("kan", "in")):
            return True
    return False


def classify_language(text: str) -> str:
    cleaned = strip_code_from_prompt(text)
    tokens = _tokenize_alpha(cleaned)
    if len(tokens) < 2:
        return "other"

    en_score = 0
    id_score = 0
    en_strong = 0
    id_strong = 0

    for tok in tokens:
        in_en = tok in _EN_LEXICON
        in_id = tok in _ID_LEXICON
        if in_en and not in_id:
            en_score += 1
            if tok in _EN_STRONG_LEXICON:
                en_strong += 1
        elif in_id and not in_en:
            id_score += 1
            if tok in _ID_STRONG_LEXICON:
                id_strong += 1
        elif _is_id_morph_hint(tok):
            id_score += 1
            id_strong += 1

    total = en_score + id_score
    if total == 0:
        return "other"

    if en_strong >= 2 and id_strong >= 2:
        return "mixed"
    if en_score >= 1 and id_score >= 1 and len(tokens) <= 14:
        hi = max(en_score, id_score)
        if hi / total <= 0.75:
            return "mixed"
    if en_score > id_score:
        return "en"
    if id_score > en_score:
        return "id"
    return "mixed"


def _content_tokens(text: str) -> list[str]:
    cleaned = strip_code_from_prompt(text)[:1500]
    return [
        tok
        for tok in _tokenize_alpha(cleaned)
        if len(tok) >= 2 and tok not in _STOP_WORDS
    ]


def extract_top_words_and_phrases(
    prompts: list[str],
    top_words_n: int = 12,
    top_phrases_n: int = 8,
) -> dict[str, list[dict]]:
    word_counts: Counter[str] = Counter()
    phrase_counts: Counter[str] = Counter()

    for prompt in prompts:
        tokens = _content_tokens(prompt)
        word_counts.update(dict.fromkeys(tokens, 1))
        seen_phrases: dict[str, int] = {}
        if len(tokens) >= 2:
            for i in range(len(tokens) - 1):
                if tokens[i] != tokens[i + 1]:
                    seen_phrases[f"{tokens[i]} {tokens[i + 1]}"] = 1
        if len(tokens) >= 3:
            for i in range(len(tokens) - 2):
                if len({tokens[i], tokens[i + 1], tokens[i + 2]}) >= 2:
                    seen_phrases[f"{tokens[i]} {tokens[i + 1]} {tokens[i + 2]}"] = 1
        phrase_counts.update(seen_phrases)

    top_words = [
        {"word": word, "count": count}
        for word, count in word_counts.most_common(top_words_n)
    ]
    top_phrases = [
        {"phrase": phrase, "count": count}
        for phrase, count in phrase_counts.most_common(top_phrases_n)
        if count >= 2
    ]
    if not top_phrases:
        top_phrases = [
            {"phrase": phrase, "count": count}
            for phrase, count in phrase_counts.most_common(top_phrases_n)
        ]

    return {"top_words": top_words, "top_phrases": top_phrases}


def extract_top_words_by_language(
    classified_prompts: list[tuple[str, str]],
    top_n: int = 8,
) -> dict[str, list[dict]]:
    buckets: dict[str, Counter[str]] = {"en": Counter(), "id": Counter()}
    for lang, text in classified_prompts:
        if lang not in buckets:
            continue
        buckets[lang].update(dict.fromkeys(_content_tokens(text), 1))

    return {
        "en": [{"word": w, "count": c} for w, c in buckets["en"].most_common(top_n)],
        "id": [{"word": w, "count": c} for w, c in buckets["id"].most_common(top_n)],
    }
