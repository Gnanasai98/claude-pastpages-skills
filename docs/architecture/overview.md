# Architecture overview

**Summary:** a gated pipeline that turns a picked title into a realistic 3D Short. One slash
command = one stage = one short session ([COST-01]). Code does the mechanical work through `pp.py`
([COST-02]); Claude does judgment only ([COST-03]); the owner approves at every gate ([GATE-00]).

**Run it (from the repo root):**

```bash
cp .env.example .env            # fill only the keys you use
pip install -r requirements.txt
python pp.py setup              # once per machine: film engine packages and libraries
python pp.py status             # where every episode is and what is waiting
python pp.py --help             # every subcommand
```

**Read these first, in order (and nothing else until the task needs it):**

1. `CLAUDE.md`: the index, safety rules and the doc edit protocol.
2. `src/core/SKILL.md`: the router, gates and cost rules.
3. `src/<feature>/SKILL.md`: only the feature your command names.
4. `src/core/config.py` for paths, `src/core/episode.py` for stages.
5. `pp.py`: the subcommand that runs the code for that feature.

More: [paths.md](paths.md) (root vs src), [flow.md](flow.md) (how a command runs, stages, data flow),
[components.md](components.md) (channel profile, film engine, external services).

## Repository layout

Configs live at the root. Every feature lives in its own folder under `src/` ("screaming
architecture": the folder names say what the system does, not which framework it uses).

```
.claude/commands/   slash commands. Thin: each one says "read src/core/SKILL.md, then src/<feature>/SKILL.md"
.claude-plugin/     plugin manifest (points at .claude/commands)
.github/            docs check, issue and PR templates
pp.py               the single entry point for all code; puts src/ on the import path
.env.example        every env var the code reads (copy to .env, never commit .env)
requirements.txt    Python deps; Node deps live in src/video/engine/package.json
workspace/          runtime data, git-ignored (or wherever PP_WORKSPACE points)
src/
  core/        router SKILL.md, config, episode state + gates, script format, the film folder, YouTube auth + quota
  channels/    swappable channel profiles (past-pages/ is ours) + upstream channel templates
  research/    daily snapshot, YouTube Data API scripts, analytics references
  ideas/       title ideas, /pick, length menu
  script/      researcher / writer / reviewer roles, script_stats.py
  audio/       local voice or the owner's recording, word times, music and effects
  video/       the 3D film: engine/ (example film, editor page, renderer), film.py, checklist
  publish/     metadata, cover brief, PRIVATE uploader, OAuth helper
  compare/     /compare-video, /compare-channel, /compare-channel-strats
  reverse/     /reverse: measures a finished video (words, voice, music, effects, cuts, camera) and builds the breakdown page
  growth/      advisory commands: /audit /strategy /calendar /monetize
  shorts/      /shorts, /repurpose (plans clips from long videos)
```

Each feature folder has the same shape:

```
src/<feature>/
  SKILL.md       what Claude does for this command: steps, inputs, outputs, the gate. Short.
  *.py           the mechanical code, called through pp.py
  references/    long knowledge Claude reads only when SKILL.md points to it
```
