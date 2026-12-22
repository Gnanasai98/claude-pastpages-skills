"""Episode state: which stage a video is at, and which gate is waiting on the owner.

Each episode keeps scripts/<slug>/state.json. Every command reads it first and
writes HANDOFF.md last, so a new short session can pick up from the handoff alone
instead of replaying an old long thread (that replay is what made video one cost ~57M tokens).
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from core.config import channel, episode_dir, slugify, workspace

# Stage order. Each "*_review" stage is an approval gate: only /approve moves past it.
STAGES = [
    ("picked", "title and length chosen", "/script"),
    ("script_review", "script delivered, waiting for approval", "/approve or /revise <notes>"),
    ("script_approved", "script approved", "/audio"),
    ("audio_done", "voice, music and effects ready", "/storyboard"),
    ("storyboard_review", "contact sheet of every shot delivered, waiting for approval", "/approve"),
    ("storyboard_approved", "shots approved", "/video preview"),
    ("preview_review", "editable page delivered, waiting for approval", "/approve, or edit the page and send your edits"),
    ("preview_approved", "film approved", "/video"),
    ("video_review", "final MP4 rendered and checked, waiting for the owner", "/approve, then upload it yourself or /publish"),
    ("video_approved", "video approved", "/publish (optional; uploads private only)"),
    ("published", "uploaded as private", "set it public in YouTube Studio"),
]
NAMES = [s[0] for s in STAGES]
APPROVE = {"script_review": "script_approved", "storyboard_review": "storyboard_approved",
           "preview_review": "preview_approved", "video_review": "video_approved"}


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def state_path(slug: str) -> Path:
    return episode_dir(slug) / "state.json"


def load(slug: str) -> dict:
    p = state_path(slug)
    if not p.exists():
        raise SystemExit(f"No episode '{slug}'. Start one with: python pp.py pick \"<title>\"")
    return json.loads(p.read_text())


def save(st: dict) -> None:
    st["updated"] = _now()
    state_path(st["slug"]).write_text(json.dumps(st, indent=1, ensure_ascii=False))
    write_handoff(st)


def current() -> str | None:
    """Slug of the most recently updated episode that is not finished."""
    root = workspace() / "scripts"
    best = None
    for p in root.glob("*/state.json"):
        st = json.loads(p.read_text())
        if st.get("stage") == "published":
            continue
        if best is None or st.get("updated", "") > best[0]:
            best = (st.get("updated", ""), st["slug"])
    return best[1] if best else None


def resolve(slug: str | None) -> str:
    s = slug or current()
    if not s:
        raise SystemExit("No episode in progress. Start one with: python pp.py pick \"<title>\"")
    return s


def create(title: str, seconds: int | None = None) -> dict:
    ch = channel()
    seconds = seconds or ch.data["defaults"]["length_s"]
    slug = slugify(title)
    d = episode_dir(slug)
    if state_path(slug).exists():
        raise SystemExit(f"'{slug}' already exists at stage '{load(slug)['stage']}'. Continue it, or pick another title.")
    d.mkdir(parents=True, exist_ok=True)
    st = {"slug": slug, "title": title, "channel": ch.slug, "seconds": seconds,
          "words": ch.words_for(seconds), "stage": "picked", "history": [{"stage": "picked", "at": _now()}],
          "notes": []}
    (d / "brief.md").write_text(
        f"# Brief\n- Title: {title}\n- Length: {seconds} s ({st['words']} words, +/-8%)\n"
        f"- Picked: {dt.date.today().isoformat()}\n")
    save(st)
    return st


def advance(slug: str, stage: str, note: str | None = None) -> dict:
    if stage not in NAMES:
        raise SystemExit(f"Unknown stage {stage}. Stages: {', '.join(NAMES)}")
    st = load(slug)
    st["stage"] = stage
    st["history"].append({"stage": stage, "at": _now(), **({"note": note} if note else {})})
    if note:
        st["notes"].append(note)
    save(st)
    return st


def approve(slug: str) -> dict:
    st = load(slug)
    nxt = APPROVE.get(st["stage"])
    if not nxt:
        raise SystemExit(f"Nothing is waiting for approval: '{slug}' is at '{st['stage']}'.")
    return advance(slug, nxt, "approved by owner")


def describe(st: dict) -> tuple[str, str]:
    for name, what, nxt in STAGES:
        if name == st["stage"]:
            return what, nxt
    return st["stage"], "?"


def write_handoff(st: dict) -> None:
    d = episode_dir(st["slug"])
    what, nxt = describe(st)
    files = sorted(p.name for p in d.iterdir() if p.is_file() and p.name not in ("HANDOFF.md", "state.json"))
    open_notes = st.get("notes", [])[-5:]
    lines = [
        f"# {st['slug']} handoff",
        f"- Title: {st['title']}",
        f"- Length: {st['seconds']} s ({st['words']} words), channel {st['channel']}",
        f"- Stage: {st['stage']} ({what})",
        f"- Next: {nxt}",
        f"- Files: {', '.join(files) if files else 'none yet'}",
    ]
    if open_notes:
        lines.append("- Recent notes: " + " | ".join(open_notes))
    lines.append("- A new session reads only this file and state.json, never the old thread.")
    (d / "HANDOFF.md").write_text("\n".join(lines) + "\n")
