# /report: daily channel + competitor report

**Goal:** a short morning report with 10 title ideas, at about 2-4k tokens of Claude work.

1. If `$PP_WORKSPACE/reports/<today>.md` exists, show it and stop.
2. Run `python pp.py report`. It crawls public RSS/pages (no API key, no quota) for the channel and the
   competitors in `channel.toml`, saves a snapshot, and prints a compact JSON summary with deltas and
   competitor outliers. Read only that JSON.
3. If `run_vidiq_today` is true and vidIQ tools are available, run one outlier scan (credits are limited).
4. Write `reports/<today>.md` with:
   - **Your channel:** subscribers and change; table of recent videos (views, gained); 2-3 bullets on what it says.
   - **Competitors:** peers (what breaks out, formats repeating) and leaders, 2-4 bullets each.
   - **Title ideas:** follow `src/ideas/SKILL.md` (A. 5 timely, B. 5+ evergreen, each with its story pattern).
     Timely ideas need a web check of the anniversary or news date, with the link.
   - Your pick, and "reply `/pick <number>` or your own title".
5. Deliver the report path and the 10 titles with their patterns. Stop (gate 1).

Scheduling: run it daily at 9 AM in `channel.audience_timezone` as a fresh session with just "/report".

## /analyze [video or period] and /competitor [channel]
Upstream's analytics and competitor skills. Read `src/core/references/upstream-map.md` first, then only
`references/analyze.md` or `references/competitor.md`.
1. Context comes from `channel.toml`; subscriber and view numbers from the latest report and snapshot.
2. Data, cheapest first: the snapshot, `python pp.py yt channel <id or @handle>` (about 3 units),
   `python pp.py yt transcript <video>` (no quota), `python pp.py yt analytics <ids>` (OAuth, our own
   channel only). `pp.py yt search` (100 units) and DataForSEO only when the owner asks.
3. `/competitor` runs inline as one pass; its 4 parallel agents only on "full". With no channel given,
   use the peers in `channel.toml`.
4. Write `$PP_WORKSPACE/growth/<date>-analyze.md` or `<date>-competitor-<name>.md`. Send the path and a
   3-to-5-line summary. Title ideas it produces go to the owner as suggestions; they still go through
   `/pick`. Stop.

## Other tools here
- `src/research/youtube_data/` (upstream, needs `YOUTUBE_API_KEY`), run through `python pp.py yt ...`:
  `fetch_channel_data.py` (`yt channel`), `fetch_video_analytics.py` (`yt analytics`, OAuth),
  `search_competitor_videos.py` (`yt search`, 100 units/search, avoid), `fetch_transcript.py`
  (`yt transcript`). All track quota via `src/core/youtube/quota_tracker.py`.
- `references/`: algorithm, analytics, competitor and analyze guides from upstream, for deeper
  one-off analysis only. Not needed for the daily report.
