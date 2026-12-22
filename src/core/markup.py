"""Script format: a numbered list of spoken lines, one or two short sentences each.

    1. This ball just bent in mid-air. And the secret is this line of stitches.
       > SHOW: the ball swings past the batter and hits the stumps

A "> SHOW:" note under a line says what the viewer sees. Notes, headings, header tables and everything
from a Sources heading on are never spoken. The film's shots point at these lines by number.
"""
from __future__ import annotations

import re

LINE = re.compile(r"^\s*\d+[.)]\s+(.+?)\s*$")
SHOW = re.compile(r"^\s*>\s*SHOW:\s*(.+?)\s*$", re.I)
STOP = re.compile(r"^#{1,3}\s*(sources|changes|references|open issues)\b", re.I)


def script_lines(md: str) -> list[dict]:
    """[{text, show}] in spoken order."""
    out: list[dict] = []
    for raw in md.splitlines():
        if STOP.match(raw.strip()):
            break
        if m := LINE.match(raw):
            out.append({"text": re.sub(r"\*\*|__|`", "", m.group(1)), "show": ""})
        elif out and (m := SHOW.match(raw)):
            out[-1]["show"] = m.group(1)
    return out


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?…])\s+", text.strip()) if s]


def words(text: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-]*", text)
