# claude-pastpages-skills

A gated pipeline that turns a title into a finished, realistic 3D YouTube Short with an editable page,
built to be cheap in Claude credits. Start with `src/core/SKILL.md` (the router), then read only the feature folder the
current command needs. This file is an index: each rule has one home, listed below.

## Where things are

| You need | Read |
|---|---|
| Router, gates [GATE-xx], cost rules [COST-xx] | `src/core/SKILL.md` |
| One feature's steps | `src/<feature>/SKILL.md` |
| What the system is, run commands, folder map | [docs/architecture/overview.md](docs/architecture/overview.md) |
| Root vs src paths | [docs/architecture/paths.md](docs/architecture/paths.md) |
| How a command runs, stages, data flow | [docs/architecture/flow.md](docs/architecture/flow.md) |
| Channel profile, engine, external services | [docs/architecture/components.md](docs/architecture/components.md) |
| Where files go [STRUCT-xx] | [docs/rules/structure.md](docs/rules/structure.md) |
| Code rules [CODE-xx] | [docs/rules/code.md](docs/rules/code.md) |
| Doc and skill rules [DOCS-07+] | [docs/rules/docs.md](docs/rules/docs.md) |
| Before you say "done" | [docs/checklists/done.md](docs/checklists/done.md) |
| Building a new film from the example | [src/video/references/new-film.md](src/video/references/new-film.md) |
| The channel's voice, art, titles, film rules | `src/channels/past-pages/` |
| Upstream file map | [UPSTREAM.md](UPSTREAM.md) |
| What changed and when | [CHANGELOG.md](CHANGELOG.md) |

`pp.py` is the single entry point for all code. `.claude/commands/` holds the slash commands.

## "What skills do we have?" (home of SKILL)

- **[SKILL-01]** This repo's slash commands are skills we have. Before you list our skills, or say we do or
  don't have one, check all three places: the command tables in `src/core/SKILL.md` (files in
  `.claude/commands/`), the skills saved in the owner's Claude account, and the project files folder
  `/mnt/project-files/skills/`. Never answer "no" from one place alone; if you couldn't check one, say so.

## Safety rules (home of SAFE)

- **[SAFE-01]** Uploads are private only. Never publish publicly; the owner makes a video public.
- **[SAFE-02]** No secrets in the repo or in output. Keys come from env vars (`.env`, see `.env.example`);
  add each new one to `.env.example` with an empty value. Never print a key, even partly.
- **[SAFE-03]** Paid or quota-limited calls (YouTube API, vidIQ) go through the quota tracker or run on
  demand only.

Gates are [GATE-00] to [GATE-07] in `src/core/SKILL.md`: never skip one unless the owner says so.

## Edit protocol for instructions, skills and docs (home of DOCS-01..06)

- **[DOCS-01]** Search before you write: `git grep -n "<key words>"` and `git grep -n "\[AREA-"` to
  find the rule's home. Edit it there.
- **[DOCS-02]** Replace, don't append. Change the existing rule in place; never add a second version
  next to it or in another file.
- **[DOCS-03]** Delete the old text in the same edit. A changed rule leaves no older wording anywhere.
- **[DOCS-04]** Link, never copy. Elsewhere, mention the rule as `[AREA-NN]` or link the file.
- **[DOCS-05]** Run `python pp.py docs` after every doc edit; it fails on duplicate IDs, copied lines,
  broken links or paths, and oversized files.
- **[DOCS-06]** Add one dated line to `CHANGELOG.md` per change: what changed and which rule IDs.
