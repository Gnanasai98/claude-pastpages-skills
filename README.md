# Past Pages 3D Shorts

Turns a title into a realistic 3D YouTube Short: researched script, free local voice, real physics, an editable
page, and a finished 1080x1920 MP4. Runs from Claude Code and stops for your approval at every stage.

The included example is a complete film, "Why Is a Cricket Ball Stitched? How Swing Really Works" (56 s, 26 shots).
Every new video starts as a copy of it.

## What you get for each video

- **An editable page.** Play the film, then change scenes, physics, camera, timing, captions and look, by prompt or with
  sliders. It can save an MP4 by itself.
- **A final MP4** with film-quality motion blur and focus, mixed to YouTube loudness.
- **A checked script** with sources, and a contact sheet of every shot before anything slow is rendered.

## The flow

```
/report or /ideas → /pick → /script → approve → /audio → /storyboard → approve
                                                              ↓
          you upload, or /publish (private) ← approve ← /video ← approve ← /video preview
```

| Stop | You get | You reply |
|---|---|---|
| 1 | Title ideas | `/pick 3` or `/pick My Own Title` |
| 2 | Length menu (45, 55 or 60 s) | a choice, or "defaults" |
| 3 | Script with sources | `/approve` or `/revise <notes>` |
| 4 | Contact sheet of every shot | `/approve` or notes |
| 5 | The film as an editable page | `/approve`, or your edits |
| 6 | Final MP4 and quality check | `/approve`, then upload |

## Setup

Needs Python 3.11+, Node 18+, ffmpeg and Chrome.

```bash
pip install -r requirements.txt
cp .env.example .env               # only what you use; never commit .env
python pp.py setup                 # film engine packages and libraries
```

See the example straight away:

```bash
python pp.py pick "Why Is a Cricket Ball Stitched?"
cp src/video/engine/site/script.md workspace/scripts/why-is-a-cricket-ball-stitched/
python pp.py audio
python pp.py film why-is-a-cricket-ball-stitched preview    # opens the editor on this computer
```

Rendering uses the CPU: about an hour for 56 seconds on 4 cores. It resumes if stopped.

## Commands

| Command | What it does |
|---|---|
| `/report` | Daily channel and competitor report with title ideas |
| `/ideas [theme]`, `/ideate [topic]` | Title ideas, quick or demand-scored |
| `/pick <n or title>` | Lock a title and length |
| `/hook` | Five first lines to choose from |
| `/script`, `/revise <notes>` | Research, write and review the script |
| `/audio` | Voice, word times, music and effects |
| `/storyboard` | Build the shots, contact sheet |
| `/video preview` | The editable page |
| `/video` | Final render and quality check |
| `/publish` | Metadata and cover brief, then a **private** upload after you confirm |
| `/approve`, `/status` | Move on; see what is waiting |

Channel advice, which never changes a video's stage: `/audit` `/strategy` `/calendar` `/monetize` `/analyze`
`/competitor` `/reverse` `/compare-video` `/compare-channel` `/compare-channel-strats` `/seo` `/metadata` `/thumbnail` `/shorts`
`/repurpose` `/youtube`.

The code behind them: `python pp.py --help`.

## Folders

```
pp.py              single entry point for all code
.claude/commands/  slash commands
docs/              architecture, rules, checklists (CLAUDE.md is the index)
src/
  core/            router, gates, episode state, paths, script format
  channels/        channel profiles; past-pages/ is ours
  research/ ideas/ script/     from daily data to an approved script
  audio/           voice, word times, music, effects
  video/           the 3D film: engine/ (example film, editor page, renderer), film steps
  publish/         metadata, cover, private upload
  reverse/         takes any finished video apart: script, voice, sound, shots
  growth/ compare/ shorts/     channel advice
```

Files for each video go to `PP_WORKSPACE` (default `./workspace/`, git-ignored).

## Limits

- Vertical Shorts only. Long videos would take many hours to render this way.
- The people, stadium and moves in the example are for cricket. A new topic needs new scenes and props, which Claude
  writes during `/storyboard` ([how](src/video/references/new-film.md)).
- The prompt box works when the page is published as a Claude Artifact. Opened locally, the sliders still work.

## Credits

MIT, see [LICENSE](LICENSE). Forked from [AgriciDaniel/claude-youtube](https://github.com/AgriciDaniel/claude-youtube);
[UPSTREAM.md](UPSTREAM.md) maps what came from there. Licences of the 3D assets and libraries:
[new-film.md](src/video/references/new-film.md#licences).
