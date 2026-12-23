"""Picture measurements for /reverse: cuts, camera moves, brightness and frame sheets. Called by reverse.py.

    from reverse.picture import read, frame_sheets
    shots, fps = read(Path("video.mp4"), start=0, end=55.7)
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np

LONG = 640          # long side of the frames that are kept
MIN_SHOT = .2       # seconds; a change that is undone sooner than this is a flash, not a cut


def _size(w: int, h: int) -> tuple[int, int]:
    k = LONG / max(w, h)
    return round(w * k / 2) * 2, round(h * k / 2) * 2


def _camera(a: np.ndarray, b: np.ndarray) -> tuple[float, float, float] | None:
    """Zoom, right and down movement of the picture between two grey frames (background vote)."""
    p = cv2.goodFeaturesToTrack(a, 300, .01, 8)
    if p is None or len(p) < 12:
        return None
    q, ok, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None)
    ok = ok.ravel() == 1
    if ok.sum() < 12:
        return None
    m, inside = cv2.estimateAffinePartial2D(p[ok], q[ok], ransacReprojThreshold=2)
    if m is None or inside.mean() < .35:
        return None
    h, w = a.shape
    cx, cy = m @ np.array([w / 2, h / 2, 1])
    return float(np.hypot(m[0, 0], m[1, 0])), (cx - w / 2) / w, (cy - h / 2) / h


def _move(steps: list, tries: int) -> str:
    """Name the camera move. 'unclear' when the background could not be followed."""
    if tries == 0 or len(steps) < max(1, tries * .5):
        return "unclear"
    z = float(np.prod([s[0] for s in steps]))
    x, y = sum(s[1] for s in steps), sum(s[2] for s in steps)
    out = []
    if abs(z - 1) > .05:
        out.append(f"{'push in' if z > 1 else 'pull out'} {abs(z - 1) * 100:.0f}%")
    if abs(x) > .06:                       # the picture slides left when the camera turns right
        out.append(f"{'right' if x < 0 else 'left'} {abs(x) * 100:.0f}%")
    if abs(y) > .06:
        out.append(f"{'down' if y < 0 else 'up'} {abs(y) * 100:.0f}%")
    return ", ".join(out) or "still"


def _cuts(small: np.ndarray, hist: np.ndarray, fps: float) -> tuple[list[int], list[int]]:
    """Frame numbers where a new shot starts, and where the picture only flashes."""
    n = len(small)
    if n < 3:
        return [], []
    f = small.astype("i2")
    d = np.r_[0, np.abs(f[1:] - f[:-1]).mean((1, 2, 3))]
    hd = np.r_[0, np.abs(hist[1:] - hist[:-1]).sum(1) / 2]
    r, cand = max(3, round(fps * .3)), []
    for i in range(1, n):
        near = np.r_[d[max(1, i - r):i], d[i + 1:i + r + 1]]
        usual = float(np.median(near)) if len(near) else 0
        if d[i] > 7 and d[i] > 2.6 * usual + 3 and d[i] >= near.max(initial=0) * .8 and (hd[i] > .12 or d[i] > 22):
            cand.append(i)
    cuts, flash, gap = [], [], max(2, round(MIN_SHOT * fps))
    groups: list[list[int]] = []
    for i in cand:                         # several changes in a moment belong together
        if groups and i - groups[-1][-1] < gap:
            groups[-1].append(i)
        else:
            groups.append([i])
    for g in groups:
        back = np.abs(f[min(g[-1] + 2, n - 1)] - f[max(g[0] - 2, 0)]).mean()
        if len(g) > 1 and back < .6 * d[g].max():   # the old picture came back
            flash.append(g[0])
        else:
            cuts.append(max(g, key=lambda i: d[i]))
    return cuts, flash


def read(path: Path, start: float, end: float, w: int, h: int, fps: float) -> tuple[list[dict], dict]:
    """One pass over the video. Returns the shots (with JPEG frames) and picture facts."""
    W, H = _size(w, h)
    sw, sh = (36, 64) if H >= W else (64, 36)
    rate = min(fps, 30)
    keep = 1 if end - start <= 240 else 3   # kept JPEGs: every frame, or every third in a long section
    p = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", str(start), "-t", str(end - start), "-i", str(path),
                          "-an", "-vf", f"fps={rate},scale={W}:{H}:flags=area", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE)
    small, hist, jpg, grey, n = [], [], {}, {}, 0
    step = max(1, round(rate / 5))
    while len(buf := p.stdout.read(W * H * 3)) == W * H * 3:
        im = np.frombuffer(buf, "u1").reshape(H, W, 3)
        s = cv2.resize(im, (sw, sh), interpolation=cv2.INTER_AREA)
        small.append(s)
        q = (s >> 6).astype("i4")
        hist.append(np.bincount((q[..., 0] * 16 + q[..., 1] * 4 + q[..., 2]).ravel(), minlength=64) / (sw * sh))
        if n % keep == 0:
            jpg[n] = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 85])[1]
        if n % step == 0:
            grey[n] = cv2.cvtColor(cv2.resize(im, (W // 2, H // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        n += 1
    if p.wait() or not n:
        raise SystemExit(f"ffmpeg could not read the picture in {path}. Is it a video file?")
    small, hist = np.array(small), np.array(hist)
    cuts, flash = _cuts(small, hist, rate)
    edge = [0, *cuts, n]
    shots = []
    for k, (a, b) in enumerate(zip(edge, edge[1:])):
        at = [i for i in range(a + 1, b - 1) if i in grey] or [a]
        steps = [_camera(grey[i], grey[j]) for i, j in zip(at, at[1:])]
        part = small[a:b].astype("f4")
        pad = min(2, (b - a) // 4)
        pick = [a + pad, (a + b) // 2, b - 1 - pad]
        shots.append({
            "n": k + 1, "start": round(start + a / rate, 2), "end": round(start + b / rate, 2), "seconds": round((b - a) / rate, 2),
            "camera": _move([s for s in steps if s], len(steps)),
            "motion": round(float(np.abs(np.diff(part, axis=0)).mean()) if b - a > 1 else 0, 1),
            "light": round(float(part.mean()) / 255, 2),
            "_jpg": [jpg[min(jpg, key=lambda i: abs(i - q))] for q in pick],
        })
    hook = [(start + i / rate, jpg[min(jpg, key=lambda j: abs(j - i))])
            for i in (round(q * rate) for q in np.arange(0, 3, .25)) if i < n]
    return shots, {"fps": round(fps, 2), "flashes": [round(start + i / rate, 2) for i in flash], "_hook": hook}


def _label(im: np.ndarray, text: str) -> np.ndarray:
    bar = np.zeros((26, im.shape[1], 3), "u1")
    cv2.putText(bar, text, (4, 19), cv2.FONT_HERSHEY_SIMPLEX, .5, (0, 255, 255), 1, cv2.LINE_AA)
    return np.vstack([bar, im])


def _grid(cells: list[np.ndarray], cols: int, out: Path) -> str:
    cells += [np.zeros_like(cells[0])] * (-len(cells) % cols)
    cv2.imwrite(str(out), np.vstack([np.hstack(cells[i:i + cols]) for i in range(0, len(cells), cols)]),
                [cv2.IMWRITE_JPEG_QUALITY, 82])
    return out.name


def frame_sheets(shots: list[dict], hook: list, out: Path) -> list[str]:
    """hook.jpg (a frame every 0.25 s for 3 s) and shots-N.jpg (start, middle, end of each shot)."""
    def cell(j, width, text):
        im = cv2.imdecode(j, cv2.IMREAD_COLOR)
        return _label(cv2.resize(im, (width, round(im.shape[0] * width / im.shape[1])), interpolation=cv2.INTER_AREA), text)

    tall = shots and (lambda i: i.shape[0] > i.shape[1])(cv2.imdecode(shots[0]["_jpg"][0], cv2.IMREAD_COLOR))
    width, across, per = (200, 3, 12) if tall else (320, 2, 12)
    names = [_grid([cell(j, 260 if tall else 400, f"{t:.2f}s") for t, j in hook], 6 if tall else 4, out / "hook.jpg")] if hook else []
    for i in range(0, len(shots), per):
        cells = []
        for s in shots[i:i + per]:
            for j, tag in zip(s["_jpg"], (f"#{s['n']} {s['start']:.1f}s", "middle", f"end {s['end']:.1f}s")):
                cells.append(cell(j, width, tag))
        names.append(_grid(cells, across * 3, out / f"shots-{i // per + 1}.jpg"))
    return names
