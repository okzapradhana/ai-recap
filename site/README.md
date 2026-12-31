# AI Recap 2026 Promotional Site

Static promotional website for `ai-recap`, configured for Cloudflare Workers Static Assets under `recap.okzapradhana.com`.

## Contents

- `public/index.html`, `public/styles.css`, `public/app.js`: Canopy twilight and day living-sky layout, clickable perched low-poly animals, universal copy-paste install prompt for `github.com/okzapradhana/ai-recap`, and interactive 9:16 Wolf Pack preview flanked by physical keyboard keycaps (`←`, `→`, `Space`, `M`, `W`, `T`).
- `public/assets/`: Lean web-ready assets rendered locally with Python and Blood (zero Blender) on 100% fictional sample data, plus Geist and Geist Mono (OFL) and official LobeHub harness SVG icons (MIT).
- `wrangler.jsonc`: Cloudflare Workers Static Assets config targeting `recap.okzapradhana.com`.

## Local preview

Use the Range-capable local server (supports `Accept-Ranges: bytes` and `206 Partial Content` for instant video beat seeking) or Wrangler:

```sh
python3 dev-server.py
```

Or via Cloudflare Wrangler:

```sh
npx wrangler dev
```

## Deploy to Cloudflare

```sh
npx wrangler deploy
```
