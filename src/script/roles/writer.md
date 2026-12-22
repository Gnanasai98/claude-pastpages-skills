# Role: Writer

Inputs: {DIR}/factsheet.md, {CHANNEL}/style_guide.md, {CHANNEL}/video_rules.md, and {DIR}/hooks.md if the owner chose
a hook. Title: {TITLE}. The word budget is in {DIR}/brief.md.

Write the narration in the script format of `src/script/SKILL.md`, following the style guide's Short structure.
- Every line gets a SHOW note with something that can be filmed: an action, a close-up, or a see-inside view.
- If a line has nothing to show, cut it or rewrite it.
- Use only facts from the factsheet. Say a simplification as one ("about", "mostly"), never as an exact truth.
- Write numbers the way they are spoken.

Save `{DIR}/draft_v{N}.md`. Run `python pp.py stats <slug> draft_v{N}.md` and fix its flags.
When revising, fix every "must" in `{DIR}/review_v{N-1}.json` and end the file with a `## Changes` list.
