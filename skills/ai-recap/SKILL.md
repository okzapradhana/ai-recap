---
name: ai-recap
description: Create a private 2026 recap from local AI coding tool logs, with the 13-beat Blood story as standalone English and Indonesian HTML and vertical MP4.
---

# AI Recap 2026

Use this skill when the user requests their 2026 AI coding recap. Run the bundled pipeline with Python 3.12+, FFmpeg and the dependencies in `requirements.txt`.

```sh
python /path/to/ai-recap/run.py --out /path/to/new-recap-directory
```

Use `--lang en` or `--lang id` for one language. Use `--online-prs` only when the user wants authenticated GitHub or GitLab counts. The default reads local logs and Git history. Use `--home` to select a specific log directory and `--metrics` to reuse a local scanner export created with `scripts/scan.py --report-data --clean`.

## What to collect

1. Active coding harnesses and main session counts.
2. Longest main session, active hours and human prompts.
3. Daily sessions, hours and prompts, longest streak, active days and peak prompt hour.
4. Busiest day by observed activity.
5. Model rankings by active hours.
6. Harness rankings by active hours.
7. Busiest repositories and verified PR/MR totals when available.
8. Repeated words and phrases in human prompts.
9. English and Indonesian shares among classified human prompts and breakdown by model.
10. Flagged prompt count, share, longest streak, matched wording and a short matched excerpt when present.
11. Estimated cost at public API rates by model and harness, token categories and pricing coverage.
12. AI animal selected from model tier, thinking effort, planning and subagent signals.
13. Summary of the measured results.

## Deliver the report

Use the scanner's figures and leave unavailable data labeled as such. The renderer reuses the packaged Blood scenery, podium, weather and six animal clips. Python composites the user's graphics and FFmpeg encodes the final 53-second movie. The existing offline player embeds that same video with the interactive calendar, cost comparison, animal replay and share exports.

Return links to the generated HTML and MP4 for each requested language. Keep source logs and intermediate data local. Ask the user to review repository names, recurring prompt wording and captions before sharing.
