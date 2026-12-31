#!/usr/bin/env python3
"""Static site lint and integrity checks for site/public."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
REQUIRED_FILES = [
    ROOT / "wrangler.jsonc",
    PUBLIC / "index.html",
    PUBLIC / "styles.css",
    PUBLIC / "app.js",
    PUBLIC / "_headers",
]


def strip_jsonc_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    text = re.sub(r"(?m)^\s*//.*$", "", text)
    return text


def check_required_files() -> list[str]:
    errors = []
    for path in REQUIRED_FILES:
        if not path.is_file():
            errors.append(f"Missing required file: {path.relative_to(ROOT)}")
    return errors


def check_wrangler_config() -> list[str]:
    errors = []
    cfg_path = ROOT / "wrangler.jsonc"
    try:
        data = json.loads(strip_jsonc_comments(cfg_path.read_text(encoding="utf-8")))
    except json.JSONDecodeError as exc:
        return [f"Invalid wrangler.jsonc JSON: {exc}"]

    for key in ("name", "compatibility_date", "assets"):
        if key not in data:
            errors.append(f"wrangler.jsonc missing required key: {key}")

    assets_dir = (data.get("assets") or {}).get("directory")
    if assets_dir:
        resolved = (ROOT / assets_dir).resolve()
        if not resolved.is_dir():
            errors.append(f"wrangler.jsonc assets.directory does not exist: {assets_dir}")
    return errors


def check_html_hygiene() -> list[str]:
    errors = []
    html = (PUBLIC / "index.html").read_text(encoding="utf-8")

    if "<title>" not in html:
        errors.append("index.html missing <title>")
    if 'name="viewport"' not in html:
        errors.append("index.html missing viewport meta tag")

    prompt_match = re.search(r'id="prompt-text"[^>]*>(.*?)</p>', html, flags=re.DOTALL)
    if not prompt_match:
        errors.append("index.html missing #prompt-text element")
    elif "https://github.com/okzapradhana/ai-recap" not in prompt_match.group(1):
        errors.append("#prompt-text must include full URL https://github.com/okzapradhana/ai-recap")

    ids = re.findall(r'\bid="([^"]+)"', html)
    seen: set[str] = set()
    for element_id in ids:
        if element_id in seen:
            errors.append(f"Duplicate id in index.html: {element_id}")
        seen.add(element_id)

    return errors


def check_asset_references() -> list[str]:
    errors = []
    pattern = re.compile(r"\./assets/[A-Za-z0-9_./-]+")
    checked: set[str] = set()

    for rel_name in ("index.html", "styles.css", "app.js"):
        source = (PUBLIC / rel_name).read_text(encoding="utf-8")
        for match in pattern.findall(source):
            if match.endswith("/"):
                continue
            target = (PUBLIC / match.removeprefix("./")).resolve()
            if match in checked:
                continue
            checked.add(match)
            if not target.is_file():
                errors.append(f"Broken asset reference in {rel_name}: {match}")

    return errors


def main() -> int:
    errors: list[str] = []
    errors.extend(check_required_files())
    if not errors:
        errors.extend(check_wrangler_config())
        errors.extend(check_html_hygiene())
        errors.extend(check_asset_references())

    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1

    print("Site checks passed: required files, wrangler.jsonc, HTML hygiene, and asset links OK.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
