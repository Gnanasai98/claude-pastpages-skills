# Paths: root vs src

`src/core/config.py` owns every path. Nothing else should guess where things live.

| Name | Points at | Used for |
|---|---|---|
| `ROOT` | repo root | `.env`, default `workspace/` |
| `SRC` | `src/` | `channels/`, `video/engine/`, templates |
| `workspace()` | `$PP_WORKSPACE` or `ROOT/workspace` | reports, episodes, state, renders |
| `episode_dir(slug)` | `workspace()/scripts/<slug>/` | one folder per video |
| `channel()` | `SRC/channels/$PP_CHANNEL/` | the active channel profile |
| `engine_dir()` | `SRC/video/engine/` | the example film, its page and the renderer |
| `site_dir(slug)` in `src/core/site.py` | `episode_dir(slug)/site/` | this episode's own film |

