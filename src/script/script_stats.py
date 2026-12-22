"""Mechanical script checks, so the reviewer judges numbers instead of counting by hand.

  python pp.py stats [slug] [draft_v2.md]
  python src/script/script_stats.py <file.md> [--words-target 160] [--wpm 175] [--banned style_guide.md]

Writes stats_vN.json next to the draft and prints one summary line. Checks the word budget, the first line's
length, long lines and sentences, a missing SHOW note, digits the voice may misread, the closing question,
and the style guide's banned phrases.
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.markup import script_lines, sentences, words  # noqa: E402

HOOK_MAX, LINE_MAX, SENTENCE_MAX = 16, 22, 15   # words


def banned_phrases(style_guide: Path | None) -> list[str]:
    if not style_guide or not style_guide.exists():
        return []
    m = re.search(r"## Banned\s*\n(.+?)(\n## |\Z)", style_guide.read_text(encoding="utf-8"), re.S)
    return [p.strip() for p in re.findall(r'"([^"]+)"', m.group(1))] if m else []


def analyse(md: str, target: int | None, wpm: int, banned: list[str]) -> dict:
    lines = script_lines(md)
    if not lines:
        raise SystemExit("No numbered lines ('1. ...') in the script.")
    spoken = " ".join(s["text"] for s in lines)
    per_line = [len(words(s["text"])) for s in lines]
    per_sentence = [len(words(x)) for s in lines for x in sentences(s["text"])]
    n = sum(per_line)
    hits = sorted({b for b in banned if re.search(rf"\b{re.escape(b)}\b", spoken, re.I)})
    pick = lambda test: [i + 1 for i, s in enumerate(lines) if test(i, s)]  # noqa: E731
    checks = [
        (f"length {n} vs {target} words", target and abs(n - target) > .08 * target),
        (f"line 1 has {per_line[0]} words (max {HOOK_MAX})", per_line[0] > HOOK_MAX),
        (f"lines over {LINE_MAX} words: {pick(lambda i, s: per_line[i] > LINE_MAX)}", max(per_line) > LINE_MAX),
        (f"{sum(x > SENTENCE_MAX for x in per_sentence)} sentences over {SENTENCE_MAX} words", max(per_sentence) > SENTENCE_MAX),
        (f"no SHOW note: {pick(lambda i, s: not s['show'])}", any(not s["show"] for s in lines)),
        (f"digits in {pick(lambda i, s: re.search(r'[0-9]', s['text']))}: write them as spoken", re.search(r"\d", spoken)),
        ("the last line asks no question", "?" not in lines[-1]["text"]),
        (f"banned: {', '.join(hits)}", hits),
    ]
    return {"words": n, "target_words": target, "seconds_estimate": round(n / wpm * 60), "lines": len(lines),
            "words_per_line": per_line, "median_sentence_words": statistics.median(per_sentence),
            "first_line": lines[0]["text"], "last_line": lines[-1]["text"], "banned_phrases_found": hits,
            "flags": [text for text, bad in checks if bad]}


def summary(r: dict) -> str:
    return (f"{r['words']} words (~{r['seconds_estimate']} s) · {r['lines']} lines · median sentence {r['median_sentence_words']} · "
            + ("flags: " + "; ".join(r["flags"]) if r["flags"] else "no flags"))


def run(path: Path, target: int | None, wpm: int, style_guide: Path | None) -> dict:
    r = analyse(path.read_text(encoding="utf-8"), target, wpm, banned_phrases(style_guide))
    m = re.search(r"_v(\d+)", path.stem)
    out = path.with_name(f"stats_v{m.group(1)}.json" if m else f"{path.stem}_stats.json")
    out.write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    return r


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", type=Path)
    ap.add_argument("--words-target", type=int)
    ap.add_argument("--wpm", type=int, default=175)
    ap.add_argument("--banned", type=Path, help="style guide with a '## Banned' section")
    a = ap.parse_args()
    print(summary(run(a.file, a.words_target, a.wpm, a.banned)))


if __name__ == "__main__":
    main()
