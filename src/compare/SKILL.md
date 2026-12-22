---
name: compare
description: /compare-video, /compare-channel, /compare-channel-strats. Pull facts with code, judge them once, write one report.
---

# Compare (video, channel, whole strategy)

Code gathers; Claude reads `summary.json` (small) and at most one image per video or channel, then writes
the report. No subagents. Output: `$PP_WORKSPACE/compare/<name>/report.md` (copy it to the project files).

## Commands
| Command | Run first |
|---|---|
| `/compare-video <url> [<url> ...]` | `python pp.py compare video <urls> [--video] [--file <id>=<path>]` |
| `/compare-channel <@handle or url> [vs <other>]` | `python pp.py compare channel <target> --vs ours` |
| `/compare-channel-strats <@a> [<@b> ...]` | `python pp.py compare strats <targets>` (adds our channel) |

One URL in `/compare-video` = compare it against our latest video (find it in the channel summary or
pass both). `vs` defaults to our channel.

## What works where (read `missing` before you judge)
- Stats, titles, durations, upload rhythm, thumbnails: always (YouTube Data API).
- Captions and storyboard frames (yt-dlp): usually work in the cloud, but YouTube sometimes answers
  "confirm you're not a bot". Then `script.captions` is false and `visual.frames` is 0.
  - Captions fallback: `vidiq_video_transcript` (5 credits each, at most 2 per run). Save it as
    `<dir>/<id>/transcript.txt` with one `[m:ss] text` line per segment and rerun the same command; it
    reuses the file.
  - Visual fallback: `vidiq_video_watch` (25 credits) only if the owner says "deep". Prompt it for: shot
    length, how often the picture changes in the first 60 s, on-screen text, recurring visual devices.
- Exact cut counts need the video file. The cloud can't reach googlevideo.com. Either the owner runs the
  command on their PC with `--video` (set `YTDLP_COOKIES_FROM_BROWSER=chrome` if YouTube asks to sign in),
  or downloads the video themselves (any downloader) and you pass `--file <id>=<path>`.
Say in the report which of these were missing. Never guess a number that was not measured.

## Judge (what to look at)
- **compare-video:** title + thumbnail promise; hook (`hook_30s`): how fast the promise lands, open loops;
  pacing (`wpm`, sentence length, `visual_changes_per_min`, first 60 s); structure from the transcript
  (chapters, list vs narrative, where the twists sit); ending (`last_20s`); views/day vs that channel's median.
  View each `sheet.jpg` once.
- **compare-channel:** long and Shorts separately: median views/day, upload gap, length, title formulas
  (`titles` %), outliers vs flops (what the outliers share), engagement rates. View each `thumbs-*.jpg` once.
- **compare-channel-strats:** everything in compare-channel for every channel, plus `top_hooks`. Find the
  pattern per channel (topics, format, length, cadence, packaging), then where we differ.

## Report (`report.md`, under ~600 words)
1. Verdict in 2 lines.
2. Side-by-side table of the measured numbers.
3. What they do that we don't (3-5 bullets, each tied to a number or a quote).
4. What to steal for the next video: 3 concrete changes, each naming the pipeline step it changes
   (title, script hook, pacing in `video_rules.md`, thumbnail).
5. Missing data and how to get it.

Deliver the report path and a 3-line summary. Stop. If the owner says "apply", turn point 4 into edits of
`src/channels/past-pages/*.md` as a separate step.
