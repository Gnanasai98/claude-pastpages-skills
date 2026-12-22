# /script and /revise: researched, reviewed Short script

Folder: `DIR = $PP_WORKSPACE/scripts/<slug>/` (from `python pp.py status`). Placeholders in
`roles/*.md`: `{DIR}`, `{TITLE}`, `{N}`, `{CHANNEL}` = `src/channels/<ch>/`, `{CHANNEL_NAME}`.

## /script
1. `python pp.py status` must say `picked`. Read `brief.md` for the title, length and word budget, and
   `hooks.md` if the owner picked a hook with `/hook`.
2. **Research:** `roles/researcher.md` -> `factsheet.md`.
3. **Write:** `roles/writer.md` -> `draft_v1.md`. Run `python pp.py stats` and fix every flag it prints.
4. **Review:** `roles/reviewer.md`, in a fresh context when one is available -> `review_v1.json`.
5. **Revise once** if the verdict is "revise": `draft_v2.md`, `stats`, review again. Then stop revising.
6. **Deliver:** copy the last draft to `script.md`, with the sources under a `## Sources` heading. Run
   `python pp.py stage <slug> script_review`. Send the path, the stats line and open issues. Stop (gate 3).

## /revise <notes>
Writer pass on `script.md` with the owner's notes -> the next `draft_vN.md`, `stats`, review, then deliver as in step 6.
After `/audio` has run, a changed script needs `/audio` again.

## /hook [title]
Read `references/hook.md` and the hook rules in the channel's `style_guide.md`. Write 5 first lines to `{DIR}/hooks.md`,
each with the opening picture, a drop-off risk and your pick. No stage change. The next writer pass uses the owner's choice.

## One-off script (no episode)
For another channel, a long video or a test, follow `references/script.md` with
`references/retention-scripting-guide.md`. Write `$PP_WORKSPACE/growth/<date>-script-<topic>.md`.

## Script format (home of the format; read by `src/core/markup.py`)
```
1. This ball just bent in mid-air. And the secret is this line of stitches.
   > SHOW: the ball swings past the batter and hits the stumps
```
Numbered lines are spoken. A SHOW note says what the viewer sees and is never spoken. Shots are tied to line numbers.

The style guide wins over every upstream reference here. A finished example: `src/video/engine/site/script.md`.
