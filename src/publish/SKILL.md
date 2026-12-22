# /publish: metadata, cover brief, private upload

Only after the owner approved the final video (`stage == video_approved`, [GATE-07]). Private only: [SAFE-01].

1. **Metadata** (skip if `/metadata` already wrote it): follow `references/metadata.md` and `references/seo.md` (upstream), but titles follow the
   channel's `title_patterns.md`. Write `scripts/<slug>/metadata.json`:
   `{"title", "description" (with a Sources line), "tags": [...], "hashtags": [...]}`.
2. **Cover:** `references/thumbnail.md` + `thumbnail-ctr-guide.md`, following `art/ART_STYLE.md` §6.
   Add `"thumbnail": "<path>"` to metadata.json if the owner supplies an image.
3. `python pp.py publish <slug>` prints the request body (dry run). Show it to the owner.
4. Only when the owner says upload: `python pp.py publish <slug> --confirm`. It uploads **private**,
   records the Studio link, and sets stage `published`. The owner makes it public in YouTube Studio.

## Standalone: /seo, /metadata, /thumbnail [slug or title]
Upstream's packaging skills, usable at any stage (no upload, no stage change). Read
`src/core/references/upstream-map.md`, then only the named reference.
- `/seo`: `references/seo.md` + `seo-playbook.md` -> `scripts/<slug>/seo.md` (keywords, title options
  with the story pattern named, from the channel's `title_patterns.md`).
- `/metadata`: step 1 above -> `scripts/<slug>/metadata.json` plus the pre-publish checklist from
  `references/metadata.md` in `scripts/<slug>/metadata_checklist.md`.
- `/thumbnail`: step 2 above -> `scripts/<slug>/thumbnail_brief.md`, following
  `art/ART_STYLE.md` §6. 2-3 concepts, one recommended.
For a title that is not an episode yet, write to `$PP_WORKSPACE/growth/<date>-<command>.md`.
Send the path and a 3-line summary. Stop. `/publish` reuses these files if they exist.

Credentials: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` from `src/publish/get_token.py`, in `.env`.
Upload costs ~1,600 quota units of the 10,000/day (`python pp.py quota`).
