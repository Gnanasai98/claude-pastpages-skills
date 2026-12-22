# Flow

## How a command runs

```
/script  (.claude/commands/script.md)
   │  read src/core/SKILL.md          router: cost rules, gates, which feature to read
   │  read src/script/SKILL.md        only this feature
   ▼
python pp.py status                   code: where is the episode, what is next
   ▼
Claude writes / reviews               judgment, output goes to files in the episode folder
   ▼
python pp.py stats                    code: word budget and script checks
   ▼
python pp.py stage <slug> script_review   + HANDOFF.md written
   ▼
STOP at the gate                      owner replies /approve or /revise <notes>
```

## Episode stages

`src/core/episode.py` keeps `workspace/scripts/<slug>/state.json` and writes `HANDOFF.md`. Every
`*_review` stage is an approval gate; the gates and what the owner answers are defined once, in
`src/core/SKILL.md` ([GATE-00] to [GATE-07]).

```
picked → script_review → script_approved → audio_done
       → storyboard_review → storyboard_approved → preview_review → preview_approved
       → video_review → video_approved → published (private only)
```

## Data flow through the features

```
research ── report + ideas ──► ideas ── title, length ──► script
script ── script.md (numbered lines + SHOW notes) ──► audio ── site/lines.json, site/assets/*.mp3 ──► video
video ── storyboard.jpg, editable page, <slug>-upload.mp4 + QA ──► publish (private)
```

Everything an episode produces lands in its own `workspace/scripts/<slug>/` folder, and final renders
in `workspace/videos/<slug>/`. Nothing generated is committed.
