# Rules: docs, skills and references (DOCS)

Home of the DOCS rules except the edit protocol, which lives in `CLAUDE.md` ([DOCS-01] to [DOCS-06])
because every session reads it.

- **[DOCS-07]** A `SKILL.md` holds steps, inputs, outputs and its gate. Long knowledge goes in
  `references/`. *Why:* SKILL.md is read every run; references only when a step needs them.
- **[DOCS-08]** Instruction files (CLAUDE.md, `docs/`, SKILL.md, roles) stay under 150 lines; other
  markdown under 250. Over the limit, split by topic. *Why:* small files are easy to find and to edit whole.
- **[DOCS-09]** One topic per file, named for the topic (`docs/rules/code.md`, not `notes2.md`).
- **[DOCS-10]** Rule IDs are `AREA-NN`, defined once as `- **[AREA-NN]** text`. Never reuse or renumber
  an ID; a deleted rule's ID stays retired. Mention a rule elsewhere as `[AREA-NN]`.
- **[DOCS-11]** Write repo paths from the root (`src/script/SKILL.md`). Paths inside an episode folder
  stay relative to it (`scripts/<slug>/audio/voice.wav`). *Why:* agents resolve paths literally.
- **[DOCS-12]** A new command is registered in `.claude/commands/<name>.md`, the router table in
  `src/core/SKILL.md`, and the README command list.
- **[DOCS-13]** A file taken from upstream claude-youtube keeps its content and is listed in `UPSTREAM.md`.

## Where each rule area lives

| Area | Home |
|---|---|
| SAFE, SKILL, DOCS-01..06 (edit protocol) | `CLAUDE.md` |
| GATE, COST | `src/core/SKILL.md` |
| STRUCT | [structure.md](structure.md) |
| CODE | [code.md](code.md) |
| DOCS-07+ | this file |
