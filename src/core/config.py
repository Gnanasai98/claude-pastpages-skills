"""Channel profile and workspace paths. Shared by every feature.

Environment variables (see .env.example):
  PP_CHANNEL    channel folder under src/channels/ (default: past-pages)
  PP_WORKSPACE  where reports, episodes, state and videos are written (default: ./workspace)

Workspace layout:
  reports/<date>.md          daily report written by Claude
  state/snapshots/<date>.json  raw daily data from src/research/daily_snapshot.py
  scripts/<slug>/            one folder per video: brief, state.json, factsheet, drafts, reviews,
                             script.md, audio/, site/ (the film and its editor page), HANDOFF.md
  videos/<slug>/             final renders
"""
from __future__ import annotations

import os
import re
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent   # src/: feature folders (channels/, video/, ...)
ROOT = SRC.parent                               # repo root: .env, workspace/


def _load_dotenv() -> None:
    """Read a local .env (never committed) without needing python-dotenv."""
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


@dataclass(frozen=True)
class Channel:
    slug: str
    dir: Path
    data: dict

    @property
    def name(self) -> str:
        return self.data["channel"]["name"]

    def file(self, key: str) -> Path:
        return self.dir / self.data["files"][key]

    @property
    def competitors(self) -> list[dict]:
        return self.data.get("competitors", [])

    def words_for(self, seconds: int) -> int:
        return round(seconds * self.data["defaults"]["words_per_minute"] / 60)


@lru_cache(maxsize=None)
def channel(slug: str | None = None) -> Channel:
    slug = slug or os.environ.get("PP_CHANNEL", "past-pages")
    d = SRC / "channels" / slug
    f = d / "channel.toml"
    if not f.exists():
        raise SystemExit(f"No channel profile at {f}. Copy src/channels/past-pages and edit it.")
    return Channel(slug, d, tomllib.loads(f.read_text()))


def workspace() -> Path:
    w = Path(os.environ.get("PP_WORKSPACE", ROOT / "workspace")).expanduser()
    w.mkdir(parents=True, exist_ok=True)
    return w


def episode_dir(slug: str) -> Path:
    return workspace() / "scripts" / slug


def slugify(title: str, n: int = 60) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:n].rstrip("-")


def engine_dir() -> Path:
    return SRC / "video" / "engine"
