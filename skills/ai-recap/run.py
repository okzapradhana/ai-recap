#!/usr/bin/env python3
"""Build the offline AI Recap HTML and MP4 from packaged Blood assets."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "blood_engine/b"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    parser.add_argument("--lang", choices=("en", "id", "both"), default="both")
    parser.add_argument("--home", type=Path, help="Override the directory scanned for coding logs")
    parser.add_argument("--online-prs", action="store_true", help="Allow authenticated gh and glab reads")
    parser.add_argument("--metrics", type=Path, help="Use an existing scan.py --report-data JSON")
    args = parser.parse_args()
    target = args.out.expanduser().resolve()
    if target.exists():
        parser.error(f"Choose a new output directory. Already exists: {target}")
    for command in ("ffmpeg", "ffprobe"):
        if not shutil.which(command):
            parser.error(f"Install {command} and make it available on PATH")

    languages = ("en", "id") if args.lang == "both" else (args.lang,)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".ai-recap-", dir=target.parent) as temp:
        work = Path(temp)
        data_path = work / "recap-data.json"
        env = dict(os.environ, AI_RECAP_DATA=str(data_path), PYTHONDONTWRITEBYTECODE="1")

        def python(script, *values):
            subprocess.run([sys.executable, script, *values], cwd=work, env=env, check=True)

        if args.metrics:
            shutil.copy2(args.metrics.expanduser(), data_path)
        else:
            flags = ["--home", args.home.expanduser().resolve()] if args.home else []
            if not args.online_prs:
                flags.append("--offline")
            python(ROOT / "scripts/scan.py", "--clean", "--report-data", "--out", data_path, *flags)

        data = json.loads(data_path.read_text(encoding="utf-8"))
        if data["year"] != 2026:
            parser.error("The bundled 13-beat story is for 2026.")
        if not data["volume"]["total_sessions"]:
            parser.error("No 2026 main sessions found in the coding logs.")
        animal = data["profile"]["animal"]
        if animal not in {"ant_colony", "capybara", "owl", "beaver", "wolf_pack", "honey_badger"}:
            parser.error(f"Unrecognized AI animal: {animal}")
        assets = ROOT / "assets/blood"
        for clip in (assets / "island.mp4", assets / f"{animal}.mp4"):
            if not clip.is_file():
                parser.error(f"Missing bundled Blood clip: {clip}")

        for name in ("bloom.dat", "lifts.dat", "Geist.ttf", "Geist-Variable.woff2",
                     "field.wav", "forest.wav", "player.html"):
            shutil.copy2(ENGINE / name, work / name)
        shutil.copytree(ENGINE / "icons", work / "icons")
        (work / "audio").mkdir()
        copy_name = f"{animal}.wav"
        shutil.copy2(ROOT / "assets/audio" / copy_name, work / "audio" / copy_name)

        python(ENGINE / "forest.py")
        python(ENGINE / "composite.py", assets, *languages)
        python(ENGINE / "package.py", *languages)
        python(ENGINE / "bundle.py", *languages)

        output = work / "output"
        output.mkdir()
        for language in languages:
            for name in (f"offline-{language}.html", f"recap-{language}.mp4"):
                (work / name).rename(output / name)
        output.rename(target)
    print(target)


if __name__ == "__main__":
    main()
