# /ideas and /pick: title ideas and locking a title

## /ideas [theme]
Use the latest `reports/*.md` and snapshot for context (do not re-run the crawl). Produce:
- **A. Timely (exactly 5):** each rides an anniversary in the next 2-3 weeks, a history news story
  (dig, wreck, museum find), or a competitor outlier. One line under each names the hook:
  "anniversary: 15 Nov 1325", "news: ..., date + link", or "outlier: channel, Nx usual".
- **B. Evergreen (5 or more):** in the channel's niche (see `channel.toml`).
- Every title in A and B is built on a story pattern from the channel's `title_patterns.md`, with the pattern named beside it.
- Your pick, and ask for `/pick <number>` or their own title.
Every idea must be showable in 3D in under a minute: something that moves, opens, breaks or is built.
Keep titles honest: nothing the script cannot pay off. Upstream's `references/ideate.md` has extra
keyword-scoring methods if a deeper pass is asked for.

## /ideate [topic]
Upstream's data-driven idea generator: a deeper pass than `/ideas`, with keyword and demand scoring.
Read `src/core/references/upstream-map.md`, then follow `references/ideate.md`. Titles follow the channel's
`title_patterns.md`; drop any idea outside `niche`. Write `$PP_WORKSPACE/growth/<date>-ideate.md` and end
with "reply `/pick <number>`". Stop (gate 1).

## /pick <number or title>
1. Resolve the number against the latest report or ideas list; otherwise use the given title.
2. Show the **length menu** (gate 2): 45 s (about 130 words) · **55 s (160, default)** · 60 s (175).
3. When the owner answers (or says "defaults"), run `python pp.py pick "<title>" --sec <45|55|60>`.
4. Reply with the slug and "next: /script". Stop.
