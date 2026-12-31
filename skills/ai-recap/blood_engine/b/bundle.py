import shutil, base64, sys
from pathlib import Path

prefix, end = Path("player.html").read_text().split("<!--DATA-->")
font_b64 = "data:font/woff2;base64," + base64.b64encode(Path("Geist-Variable.woff2").read_bytes()).decode()
prefix = prefix.replace("Geist-Variable.woff2", font_b64)

langs = [a for a in sys.argv[1:] if a in ("en", "id")] or ["en", "id"]
for lang in langs:
    assets = Path(f"assets-{lang}.html")
    if not assets.exists():
        continue
    with open(f"offline-{lang}.html", "w") as dst:
        dst.write(prefix)
        with open(assets) as src:
            shutil.copyfileobj(src, dst)
        dst.write(end)
    print(f"bundled offline-{lang}.html ({Path(f'offline-{lang}.html').stat().st_size / (1024*1024):.1f} MB)", flush=True)
