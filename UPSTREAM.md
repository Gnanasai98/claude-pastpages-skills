# Upstream: AgriciDaniel/claude-youtube

This repo is a restructured fork of [AgriciDaniel/claude-youtube](https://github.com/AgriciDaniel/claude-youtube)
(MIT, Copyright (c) 2025 Daniel Agrici; see [LICENSE](LICENSE)). Checked against upstream commit
`84c3fa6` on 2 Dec 2026: every file under `skills/claude-youtube/` is present here. Markdown files are
byte-for-byte copies; the Python scripts only have their import paths and usage lines changed.
`src/core/references/upstream-map.md` resolves upstream paths inside those files.

## Sub-skills (14) -> commands
| Upstream | File here | Command | How |
|---|---|---|---|
| audit | `src/growth/references/audit.md` | `/audit` | added |
| strategy | `src/growth/references/strategy.md` | `/strategy` | added |
| calendar | `src/growth/references/calendar.md` | `/calendar` | added; slots still go through `/pick` |
| monetize | `src/growth/references/monetize.md` | `/monetize` | added |
| analyze | `src/research/references/analyze.md` | `/analyze` | command added |
| competitor | `src/research/references/competitor.md` | `/competitor` | command added; peers from `channel.toml` |
| ideate | `src/ideas/references/ideate.md` | `/ideate` | command added; ends at the `/pick` gate |
| script | `src/script/references/script.md` | `/script` | our own 3D Short roles replace it; still used for one-off scripts |
| hook | `src/script/references/hook.md` | `/hook` | command added; the picked line feeds the writer |
| seo | `src/publish/references/seo.md` | `/seo` | standalone command added (was only inside `/publish`) |
| metadata | `src/publish/references/metadata.md` | `/metadata` | standalone command added |
| thumbnail | `src/publish/references/thumbnail.md` | `/thumbnail` | standalone command added, in the channel art style |
| shorts | `src/shorts/references/shorts.md` | `/shorts` | command added |
| repurpose | `src/shorts/references/repurpose.md` | `/repurpose` | added |

Upstream's `/youtube <sub-skill>` form works too (`.claude/commands/youtube.md`).

## References (9), templates (9), scripts (6)
- `algorithm-guide`, `analytics-guide`, `dataforseo-integration` -> `src/research/references/`
- `seo-playbook`, `thumbnail-ctr-guide` -> `src/publish/references/`
- `retention-scripting-guide` -> `src/script/references/`
- `shorts-playbook`, `repurposing-guide` -> `src/shorts/references/`
- `monetization-guide` -> `src/growth/references/`
- 9 channel-type templates -> `src/channels/_templates/` (Past Pages uses `education`, set in `channel.toml [growth]`)
- `execution/*.py` -> `src/research/youtube_data/`, `execution/utils/*.py` -> `src/core/youtube/`; all run via `python pp.py yt ...`
- Router `SKILL.md` -> `src/core/references/upstream-router.md` (reference only; `src/core/SKILL.md` routes)

## Changed on purpose
- **Context questions** (niche, size tier, goal, channel type) are read from `channel.toml` instead of asked.
- **Cheap mode:** the 4-agent parallel runs in audit and competitor are inline by default; "full" turns them on.
- **Script:** `/script` writes a 45 to 60 second 3D Short in our own format (`src/script/SKILL.md`). The channel style guide
  wins over upstream's script template.
- **Shorts:** `/shorts` and `/repurpose` plan clips from long videos made elsewhere; they do not feed the 3D pipeline.
- **Gates:** advisory commands never change a video's stage or upload; `/ideate` and `/calendar` ideas still go through `/pick`.

## Skipped
- `install.sh`, `install.ps1`, `uninstall.*`: we run as a repo with `.claude/commands/`, not as a skill copied into
  `~/.claude/skills/`.
- Repo meta (`.github/`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`) was adopted and then rewritten for this repo.
