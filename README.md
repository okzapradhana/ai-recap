# AI Recap 2026

Turn a year of local AI coding activity into a 53-second story. The skill produces offline English and Indonesian HTML reports and matching vertical MP4s, with the same 13 beats, Blood scenery, podiums and animal animation in each format.

## Install and run

Once this repository is public, install the skill with the Skills CLI.

```sh
npx skills add okzapradhana/ai-recap
```

Then paste this into your local coding agent.

> Use the ai-recap skill to generate my 2026 recap from my local AI coding logs and Git history. Follow the installed SKILL.md, reuse the bundled Blood assets, and export the personalized HTML report and matching MP4. Tell me where the files are saved.

The agent needs terminal access and permission to read your local coding logs. A cloud chat with GitHub browsing can read the public [skill instructions](skills/ai-recap/SKILL.md). Generating your recap requires access to your local files and runtime.

### Run from a checkout

Install Python 3.12 or newer and FFmpeg with `ffprobe` and the `libx264` encoder available on your path. From the repository root, set up a Python environment and run the skill.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r skills/ai-recap/requirements.txt
.venv/bin/python skills/ai-recap/run.py --out ./my-recap
```

On Windows, use `.venv\Scripts\python.exe` in place of `.venv/bin/python`.

Choose a new output directory. Use `--lang en` or `--lang id` for one language. `--home` points the scanner at another home directory. `--online-prs` allows read-only lookups through an authenticated `gh` or `glab`. The default scan stays local.

Open `offline-en.html` or `offline-id.html` in a modern browser. Use Space to pause, arrow keys to change beats, and the interactive calendar, cost comparison or animal replay to explore the report. Share offers a PNG and short clip for each beat plus the full movie. The accompanying `recap-en.mp4` and `recap-id.mp4` are 1080 × 1920 at 30 fps.

## How it works

1. The scanner reads supported local logs and Git history and projects the results into the report's 13 beats.
2. The exporter selects one of six bundled Blood animal clips and adds the user's text, charts, rankings and audio cue over the existing footage. The scenery, podium animation and animal choreography are rendered once for the package.
3. FFmpeg encodes the personalized movie. The HTML player embeds that movie, interactive data and share exports. Both outputs use the same report data and work offline.

To reuse a scan, export the report JSON to a local path and pass it to `run.py --metrics`.

```sh
.venv/bin/python skills/ai-recap/scripts/scan.py --offline --clean --report-data --out ./metrics.json
.venv/bin/python skills/ai-recap/run.py --metrics ./metrics.json --lang en --out ./my-recap-en
```

## What the skill reads

The scanner includes parsers for Claude Code, Codex, OpenCode, Antigravity, Gemini CLI, Cursor, Kimi, Qwen, Windsurf, Cline, Roo Code, Aider and DeepSeek CLI. Each parser's coverage depends on what the installed tool records locally.

| Beat | Metrics |
| --- | --- |
| 1. The seed | Coding harnesses with observed main sessions and session counts |
| 2. Dating AI | Longest session, total main sessions, active hours and human prompts |
| 3. Deep roots | Daily sessions, activity hours and prompts, longest streak, active days and peak prompt hour |
| 4. Growth rings | Busiest day, activity hours, sessions and prompts |
| 5. Top models | Models ranked by observed active hours |
| 6. Top harnesses | Harnesses ranked by observed active hours |
| 7. Fruit harvest | Busiest repositories and verified PR/MR count when available |
| 8. Words on repeat | Recurring words and phrases from human prompts |
| 9. Prompt languages | English and Indonesian shares and breakdown by model |
| 10. Rage prompts | Heuristic flagged count, percentage, longest streak and matched wording |
| 11. API estimate | Model and harness cost breakdowns, input/output/cache tokens and pricing coverage |
| 12. AI animal | Four profile dimensions based on model tier, thinking effort, planning and subagent use |
| 13. Summary | Top tool, model, verified PRs/MRs when available, streak, language split, flagged prompt share and animal |

Active time comes from nearby events in the logs, with gaps above 30 minutes excluded. PR/MR coverage depends on which CLI lookups succeed. The cost chart compares logged usage with available public short-context API rates. It excludes character-based token estimates and shows pricing coverage. Language, flagged prompts and animal profiles are heuristic.

Reports can contain repository names, usage figures and recurring prompt wording. Review exports and captions before sharing. Keep any standalone metrics JSON private.
