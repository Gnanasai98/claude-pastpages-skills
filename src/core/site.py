"""The film's own folder: scripts/<slug>/site/, a copy of the example film in src/video/engine/site/.

Audio writes the voice and sound into it, and the video steps edit, preview and render it. The engine
in src/ stays untouched, so every episode starts from a film that works.
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
from pathlib import Path

from core.config import channel, engine_dir, episode_dir

LIBS = ("three.js", "rapier.js", "mediabunny.js")   # built from node_modules, git-ignored


def install() -> None:
    """Node packages plus the three browser libraries. Safe to run again."""
    eng = engine_dir()
    subprocess.run(["npm", "ci", "--no-audit", "--no-fund", "--silent"], cwd=eng, check=True)
    subprocess.run(["node", str(eng / "tools" / "build.js")], check=True, stdout=subprocess.DEVNULL)


def site_dir(slug: str) -> Path:
    d = episode_dir(slug) / "site"
    if not (d / "film.js").exists():
        raise SystemExit(f"No film folder at {d}. Run: python pp.py audio {slug}")
    return d


def ensure_site(slug: str, title: str) -> Path:
    """Copy the example film for this episode unless it already has one."""
    d = episode_dir(slug) / "site"
    if (d / "film.js").exists():
        return d
    src = engine_dir() / "site"
    if not all((src / f).exists() for f in LIBS):
        raise SystemExit("The film libraries are not built. Run: python pp.py setup")
    shutil.copytree(src, d)
    brand = d / "brand.js"
    text = brand.read_text(encoding="utf-8")
    for key, value in {"id": slug, "about": title, "board": channel().name.upper()}.items():
        text = re.sub(rf"^(\s*{key}: )'[^']*'", lambda m: m[1] + json.dumps(value, ensure_ascii=False), text, flags=re.M)
    brand.write_text(text, encoding="utf-8")
    page = d / "index.html"
    text = page.read_text(encoding="utf-8")
    for tag in ("title", "h1"):
        text = re.sub(rf"(<{tag}>)[^<]*", lambda m: m[1] + html.escape(title), text, count=1)
    page.write_text(text, encoding="utf-8")
    return d
