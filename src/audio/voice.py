"""The spoken voice: free local narration (Kokoro-82M on the CPU), or timings for the owner's own recording.

  python pp.py audio [slug] [--voice am_michael] [--speed 1.1]
  python src/audio/voice.py script.md <out folder> [--recording voice.mp3]

Writes vo.wav and vo_timing.json ([{text, start, end}], one per script line) for sound.py.
Kokoro needs `pip install kokoro-onnx soundfile`; its model (about 350 MB) downloads once to ~/.cache/kokoro.
A recording must read the script's lines in order; its line starts are found from the pauses.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.markup import script_lines  # noqa: E402

BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
CACHE = Path.home() / ".cache" / "kokoro"
SR, HOP, GAP = 24000, 240, .4   # Hz, samples per loudness step (10 ms), seconds between spoken lines


def model() -> list[str]:
    CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        f = CACHE / name
        if not f.exists():
            part = f.with_suffix(".part")
            urllib.request.urlretrieve(BASE + name, part)
            part.replace(f)
        out.append(str(f))
    return out


def speak(lines: list[str], voice: str, speed: float) -> tuple[np.ndarray, list[dict]]:
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        raise SystemExit("kokoro-onnx is missing. Run: pip install kokoro-onnx soundfile, "
                         "or save your own recording as audio/voice.mp3 in the episode folder.") from None
    k = Kokoro(*model())
    chunks, timing, t = [], [], 0.0
    for text in lines:
        x, sr = k.create(text, voice=voice, speed=speed, lang="en-us")
        if sr != SR:
            raise SystemExit(f"Kokoro returned {sr} Hz, expected {SR}.")
        loud = np.where(np.abs(x) > .01)[0]
        pad = int(.04 * SR)
        x = x[max(0, loud[0] - pad):loud[-1] + pad]
        d = len(x) / SR
        timing.append({"text": text, "start": round(t, 3), "end": round(t + d, 3)})
        chunks += [x, np.zeros(int(GAP * SR), dtype="float32")]
        t += d + GAP
    return np.concatenate(chunks), timing


def decode(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, "f4")


def split(x: np.ndarray, lines: list[str]) -> list[dict]:
    """Line times in a recording: choose the pauses that best match each line's share of the speech."""
    n = len(x) // HOP
    rms = np.sqrt((x[:n * HOP].reshape(n, HOP) ** 2).mean(1))
    on = rms > .06 * np.percentile(rms, 95)
    idx = np.where(on)[0]
    if not len(idx):
        raise SystemExit("The recording is silent.")
    first, last = int(idx[0]), int(idx[-1]) + 1
    gaps = [(int(a) + 1, int(b)) for a, b in zip(idx[:-1], idx[1:]) if b - a > 12]   # pauses over 0.12 s
    if len(gaps) < len(lines) - 1:
        raise SystemExit(f"Found {len(gaps)} pauses for {len(lines)} lines. Leave a short pause after each line and record again.")
    talk = np.concatenate([[0], np.cumsum(on)])          # speech so far, without the pauses
    size = np.array([len(re.sub(r"\W", "", s)) + 2 for s in lines], float)
    want = np.cumsum(size)[:-1] / size.sum() * talk[last]
    unit = talk[last] / len(lines)
    cost = np.array([[((talk[a] - w) / unit * 3) ** 2 - min(b - a, 90) / 30 for a, b in gaps] for w in want]).reshape(len(lines) - 1, len(gaps))
    best, back = np.full_like(cost, np.inf), np.zeros(cost.shape, int)
    for i in range(len(cost)):
        for j in range(i, len(gaps)):
            if i == 0:
                best[i, j] = cost[i, j]
            else:
                back[i, j] = int(np.argmin(best[i - 1, :j]))
                best[i, j] = cost[i, j] + best[i - 1, back[i, j]]
    pick = []
    if len(cost):
        j = int(np.argmin(best[-1]))
        for i in range(len(cost) - 1, -1, -1):
            pick.insert(0, gaps[j])
            j = back[i, j]
    starts, ends = [first] + [b for _, b in pick], [a for a, _ in pick] + [last]
    return [{"text": s, "start": round(a * HOP / SR, 3), "end": round(b * HOP / SR, 3)} for s, a, b in zip(lines, starts, ends)]


def make(script: Path, out: Path, voice: str = "am_michael", speed: float = 1.1, recording: Path | None = None) -> list[dict]:
    lines = [s["text"] for s in script_lines(script.read_text(encoding="utf-8"))]
    if not lines:
        raise SystemExit(f"No numbered lines ('1. ...') in {script}.")
    if recording:
        x = decode(recording)
        timing = split(x, lines)
    else:
        x, timing = speak(lines, voice, speed)
    from scipy.io import wavfile
    out.mkdir(parents=True, exist_ok=True)
    wavfile.write(out / "vo.wav", SR, (x / np.abs(x).max() * .89 * 32767).astype("i2"))
    (out / "vo_timing.json").write_text(json.dumps(timing, indent=1, ensure_ascii=False), encoding="utf-8")
    return timing


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("script", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--voice", default="am_michael")
    p.add_argument("--speed", type=float, default=1.1)
    p.add_argument("--recording", type=Path)
    a = p.parse_args()
    t = make(a.script, a.out, a.voice, a.speed, a.recording)
    print(f"{len(t)} lines, {t[-1]['end']:.1f} s -> {a.out / 'vo.wav'}")


if __name__ == "__main__":
    main()
