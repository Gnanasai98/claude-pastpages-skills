# Channel growth: /audit /strategy /calendar /monetize

Upstream's channel-level advisory skills. None of them touch a video's pipeline stage or gates.
First read `src/core/references/upstream-map.md` (paths, context fields, house rules), then only the one
reference the command names.

| Command | Follow | Writes |
|---|---|---|
| `/audit [focus]` | `references/audit.md` | `$PP_WORKSPACE/growth/<date>-audit.md` |
| `/strategy [question]` | `references/strategy.md` | `growth/<date>-strategy.md` |
| `/calendar [weeks]` | `references/calendar.md` | `growth/<date>-calendar.md` |
| `/monetize` | `references/monetize.md` (+ `references/monetization-guide.md`) | `growth/<date>-monetize.md` |

## Steps
1. Read the context fields from `channel.toml` (`[channel]`, `[growth]`) and the latest report's
   numbers. Load the channel-type template from `src/channels/_templates/` only if the reference asks.
2. Data, cheapest first: latest `reports/*.md` and snapshot; then `python pp.py yt channel <id>`
   (about 3 quota units) if the reference needs per-video stats; analytics needs OAuth.
3. Run the reference's steps **inline** (one pass). Its parallel-agent plan applies only when the
   owner says "full".
4. Adapt the output to the channel: titles follow `title_patterns.md`, ideas fit `niche` and the
   `formats` in `channel.toml`. `/calendar` slots are title ideas only; each still goes through `/pick`.
5. Write the file, send its path and a 3-to-5-line summary. Stop. No gate is passed.
