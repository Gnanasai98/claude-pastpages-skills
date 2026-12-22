# Checklist: done means

A change is done only when every box is true. Each line points to the rule it checks.

```bash
python3 -m py_compile pp.py $(git ls-files 'src/*.py')
python pp.py --help && python pp.py status
python pp.py docs                     # rule IDs, duplicates, links, file sizes
```

Changed the engine or the example film? Also make an episode in a scratch `PP_WORKSPACE` and look at its stills:
`pick`, copy the example's `script.md`, `audio`, then `film <slug> stills`.

- [ ] Files are where they belong: [STRUCT-01] to [STRUCT-05].
- [ ] The commands above all pass.
- [ ] New scripts have a usage docstring and run through `pp.py`: [CODE-05], [CODE-06].
- [ ] Output is 1 to 3 lines; big results go to a file: [CODE-09], [CODE-10].
- [ ] New env vars are in `.env.example`; no secret in the diff: [SAFE-02].
- [ ] No gate skipped, uploads still private: [GATE-00], [SAFE-01].
- [ ] Doc edits followed the edit protocol: [DOCS-01] to [DOCS-06].
- [ ] Moved or renamed a file? `git grep` its old path and fix every hit.
- [ ] New command registered: [DOCS-12].
- [ ] `CHANGELOG.md` has one dated line for this change: [DOCS-06].
- [ ] PR follows `.github/PULL_REQUEST_TEMPLATE.md`.
