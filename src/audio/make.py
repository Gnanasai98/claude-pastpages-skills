"""Voice, word times, music and effects for one episode, written into its film folder.

  python pp.py audio [slug] [--voice am_michael] [--speed 1.1]

Uses audio/voice.mp3 (or .wav, .m4a) in the episode folder when the owner recorded one, else the free local voice.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from audio import voice as vo
from core.config import channel, episode_dir
from core.site import ensure_site


def make(slug: str, title: str, voice: str | None = None, speed: float | None = None) -> dict:
    d = episode_dir(slug)
    if not (d / "script.md").exists():
        raise SystemExit(f"No script.md in {d}. Run /script first.")
    site, cfg = ensure_site(slug, title), channel().data["voice"]
    recording = next((f for f in (d / "audio" / f"voice.{e}" for e in ("wav", "mp3", "m4a")) if f.exists()), None)
    timing = vo.make(d / "script.md", d / "audio", voice or cfg["name"], speed or cfg["speed"], recording)
    subprocess.run([sys.executable, str(Path(__file__).with_name("sound.py")), str(d / "audio"), str(site)],
                   check=True, stdout=subprocess.DEVNULL)
    return {"lines": len(timing), "seconds": round(sum(t["end"] - t["start"] for t in timing), 1),
            "voice": recording.name if recording else voice or cfg["name"]}
