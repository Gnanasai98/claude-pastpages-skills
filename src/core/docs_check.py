#!/usr/bin/env python3
"""Check the instruction docs so edits stay in one place. Run before every PR (CI runs it too).

  python pp.py docs
  python src/core/docs_check.py [--root .]

Fails (exit 1) on:
  1. a rule ID defined twice        - a rule is defined as `- **[AREA-NN]** ...` (or in a table cell)
  2. a rule ID used but never defined
  3. the same instruction line copied into two instruction files
  4. a broken link: [text](relative/path) or a backticked repo path (`src/...`, `docs/...`) that is missing
  5. an oversized file: instruction files > 150 lines, other markdown > 250 lines

Instruction files: CLAUDE.md, docs/**, .claude/commands/*, src/*/SKILL.md, src/script/roles/*.
Prints one line per problem, then a one-line summary.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

RULE_LIMIT, OTHER_LIMIT = 150, 250
SKIP = ("src/channels/_templates/", ".github/ISSUE_TEMPLATE/", "CHANGELOG.md")
DEF = re.compile(r"^\s*(?:[-*]|\d+\.|\|)\s*\*\*\[([A-Z]+-\d{2})\]\*\*")
USE = re.compile(r"\[([A-Z]+-\d{2})\]")
LINK = re.compile(r"\]\(([^)\s]+)\)")
TICK = re.compile(r"`((?:src|docs|\.claude|\.github)/[^`\s]+)`")
PLACEHOLDER = re.compile(r"[<>*${}]|\.\.\.")


def is_rule_file(rel: str) -> bool:
    return (rel == "CLAUDE.md" or rel.startswith(("docs/", ".claude/commands/", "src/script/roles/"))
            or re.fullmatch(r"src/[^/]+/SKILL\.md", rel) is not None)


def md_files(root: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "*.md"],
                         cwd=root, capture_output=True, text=True, check=True).stdout.split()
    return sorted(f for f in out if not f.startswith(SKIP) and (root / f).exists())


def strip_code_blocks(text: str) -> list[tuple[int, str]]:
    lines, fenced = [], False
    for i, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            lines.append((i, line))
    return lines


def check(root: Path) -> list[str]:
    errs: list[str] = []
    defs: dict[str, str] = {}
    uses: list[tuple[str, str]] = []
    seen_lines: dict[str, str] = {}
    for rel in md_files(root):
        path = root / rel
        text = path.read_text(encoding="utf-8")
        n = text.count("\n") + 1
        limit = RULE_LIMIT if is_rule_file(rel) else OTHER_LIMIT
        if n > limit:
            errs.append(f"{rel}: {n} lines (limit {limit}); split it into smaller one-topic files")
        for i, line in strip_code_blocks(text):
            where = f"{rel}:{i}"
            m = DEF.match(line)
            if m:
                rid = m.group(1)
                if rid in defs:
                    errs.append(f"{where}: rule [{rid}] already defined at {defs[rid]}; link to it instead")
                else:
                    defs[rid] = where
            for rid in USE.findall(line):
                uses.append((rid, where))
            for target in LINK.findall(line):
                t = target.split("#")[0]
                if not t or "://" in t or t.startswith(("mailto:", "#")) or PLACEHOLDER.search(t):
                    continue
                if not (path.parent / t).exists():
                    errs.append(f"{where}: broken link ({target})")
            for target in TICK.findall(line):
                t = target.rstrip(".,:;")
                if PLACEHOLDER.search(t):
                    continue
                if not (root / t).exists():
                    errs.append(f"{where}: missing path `{t}`")
            if is_rule_file(rel) and not rel.startswith(".claude/commands/"):   # commands are pointers
                norm = re.sub(r"[^a-z0-9 ]", "", USE.sub("", line).lower()).strip()
                norm = re.sub(r"\s+", " ", norm)
                if len(norm) >= 50:
                    other = seen_lines.get(norm)
                    if other and not other.startswith(rel + ":"):
                        errs.append(f"{where}: same line as {other}; keep one home and link to it")
                    else:
                        seen_lines.setdefault(norm, where)
    for rid, where in uses:
        if rid not in defs:
            errs.append(f"{where}: rule [{rid}] is used but not defined anywhere")
    return errs


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[2]))
    root = Path(ap.parse_args().root).resolve()
    errs = check(root)
    for e in errs:
        print(e)
    print(f"docs check: {len(errs)} problem(s)" if errs else "docs check: ok")
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
