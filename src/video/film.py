"""The 3D film steps: check shots, open the editor page, render the MP4, check the result.

  python pp.py film <slug> shots                          list every shot with its time
  python pp.py film <slug> stills [hook:.5,grip:.8] [--samples 4]    contact sheet (default: the middle of every shot)
  python pp.py film <slug> preview [--port 8770]          serve the editable page on this computer
  python pp.py film <slug> edits edits.json               make the page's "Copy my edits" the film's default
  python pp.py film <slug> moves [shot,shot]              can real bodies do this? hands, wrists, arms, feet, jerks
  python pp.py film <slug> swing                          solve the bat swing again after changing WANT in players.js
  python pp.py film <slug> render [--workers 4] [--samples 7]        1080x1920 MP4; needs moves to pass; run again to resume
  python pp.py film <slug> qa                             length, loudness, black or frozen parts, contact sheet

Edit the film in scripts/<slug>/site/film.js. How: src/video/references/new-film.md.
"""
from __future__ import annotations

import argparse
import contextlib
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

from core.config import engine_dir, episode_dir, workspace
from core.site import LIBS, site_dir

FPS = 30


def video_path(slug: str) -> Path:
    return workspace() / "videos" / slug / f"{slug}-upload.mp4"


# ---------- the page server and the headless renderer ----------

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def server(site: Path, port: int = 0) -> http.server.ThreadingHTTPServer:
    return http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Quiet, directory=str(site)))


@contextlib.contextmanager
def serve(site: Path):
    """Serve the site on a free port; yields the environment shoot.js needs."""
    s = server(site)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        yield {**os.environ, "FILM_URL": f"http://127.0.0.1:{s.server_address[1]}/"}
    finally:
        s.shutdown()


def node(env: dict, tool: str, *args) -> subprocess.Popen:
    return subprocess.Popen(["node", str(engine_dir() / "tools" / tool), *map(str, args)],
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def shoot(env: dict, out: Path, *args) -> subprocess.Popen:
    return node(env, "shoot.js", out, *args)


def finish(p: subprocess.Popen) -> str:
    log = p.communicate()[0]
    if p.returncode or "PERR" in log:
        raise SystemExit(f"The film failed to draw:\n{log[-1200:]}\nIf Chrome is missing, set PP_BROWSER in .env to its path.")
    return log


def info(env: dict, d: Path) -> dict:
    return next(json.loads(x) for x in finish(shoot(env, d, "info")).splitlines() if x.startswith("{"))


def ffmpeg(*args) -> None:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *map(str, args)], check=True)


# ---------- steps ----------

def shots(a) -> None:
    with serve(site_dir(a.slug)) as env:
        i = info(env, episode_dir(a.slug))
    print(f"{i['end']:.1f} s: " + ", ".join(f"{n} {t:.1f}" for n, t, _ in i["S"]))


def stills(a) -> None:
    d = episode_dir(a.slug)
    out = d / "stills"
    shutil.rmtree(out, ignore_errors=True)
    with serve(site_dir(a.slug)) as env:
        at = (a.at or ",".join(f"{s[0]}:.5" for s in info(env, d)["S"])).split(",")
        w = min(a.workers, len(at))
        jobs = [shoot(env, out / str(k), "stills", ",".join(at[k::w]), a.samples) for k in range(w)]
        for p in jobs:
            finish(p)
    for i in range(len(at)):                         # back into shot order
        (out / str(i % w) / f"s_{i // w:03d}.jpg").rename(out / f"s_{i:03d}.jpg")
    cols = min(len(at), 7)
    ffmpeg("-framerate", 1, "-i", out / "s_%03d.jpg", "-vf", f"scale=270:-1,tile={cols}x{-(-len(at) // cols)}", "-frames:v", 1, d / "storyboard.jpg")
    print(f"{len(at)} shots -> {d / 'storyboard.jpg'}")


def preview(a) -> None:
    s = server(site_dir(a.slug), a.port)
    print(f"Editor: http://127.0.0.1:{s.server_address[1]}/index.html  (Ctrl+C stops it)", flush=True)
    with contextlib.suppress(KeyboardInterrupt):
        s.serve_forever()


def edits(a) -> None:
    film = site_dir(a.slug) / "film.js"
    pj = json.loads(Path(a.file).read_text(encoding="utf-8"))
    if not isinstance(pj.get("shots"), list) or not isinstance(pj.get("global"), dict):
        raise SystemExit(f"{a.file} is not the JSON from the page's 'Copy my edits' button.")
    text, n = re.subn(r"^export const DEFAULT = \{.*?^\};$", lambda _: "export const DEFAULT = " + json.dumps(pj, indent=1, ensure_ascii=False) + "\n;",
                      film.read_text(encoding="utf-8"), count=1, flags=re.S | re.M)
    if not n:
        raise SystemExit(f"No 'export const DEFAULT = {{ ... }};' block in {film}.")
    film.write_text(text.replace("}\n;", "};", 1), encoding="utf-8")
    print(f"{len(pj['shots'])} shots saved -> {film}")


def last_edit(site: Path) -> float:
    return max(f.stat().st_mtime for f in site.rglob("*") if f.is_file() and f.name not in LIBS)


def check_moves(slug: str, only: str | None = None, workers: int = 1) -> tuple[list[str], Path]:
    """Measure every person in every frame against what a body can do. Returns the failures, worst first, and the report."""
    d, tmp = episode_dir(slug), []
    with serve(site_dir(slug)) as env:
        ids = [s[0] for s in info(env, d)["S"]]
        if only and (wrong := set(only.split(",")) - set(ids)):
            raise SystemExit(f"No shot called {', '.join(sorted(wrong))}. Shots: {', '.join(ids)}")
        ids = [i for i in dict.fromkeys(ids) if not only or i in only.split(",")]
        w = min(workers, len(ids))
        tmp = [d / f"moves-{k}.json" for k in range(w)]
        for p in [node(env, "moves.js", tmp[k], FPS, ",".join(ids[k::w])) for k in range(w)]:
            finish(p)
    shots = sorted((r for f in tmp for r in json.loads(f.read_text(encoding="utf-8"))), key=lambda r: ids.index(r["shot"]))
    for f in tmp:
        f.unlink()
    out = d / ("moves-part.json" if only else "moves.json")
    out.write_text(json.dumps(shots, indent=1), encoding="utf-8")
    fails = [(e["bad"] / e["n"], f"{r['shot']}, {who}: {name} ({e['worst']}, limit {e['lim']}, at {e['at']} s)")
             for r in shots for who, g in r["people"].items() for name, e in g.items()]
    return [text for _, text in sorted(fails, key=lambda f: -f[0])], out


def moves(a) -> None:
    fails, out = check_moves(a.slug, a.only, a.workers)
    if fails:
        raise SystemExit(f"{len(fails)} movement checks fail -> {out}\n" + "; ".join(fails[:3]))
    print(f"every movement check passes -> {out}")


def swing(a) -> None:
    out = site_dir(a.slug) / "swing.js"
    with serve(site_dir(a.slug)) as env:
        log = finish(node(env, "bake_swing.js", out))
    print(f"{log.strip()} -> {out}  Now run: python pp.py film {a.slug} moves")


def render(a) -> None:
    d, site = episode_dir(a.slug), site_dir(a.slug)
    edited, checked = last_edit(site), d / "moves.json"
    if not a.skip_moves and not (checked.exists() and checked.stat().st_mtime > edited
                                 and not any(g for r in json.loads(checked.read_text(encoding="utf-8")) for g in r["people"].values())):
        moves(argparse.Namespace(slug=a.slug, only=None, workers=a.workers))    # stops here when a check fails
    frames = d / "frames"
    frames.mkdir(exist_ok=True)
    done = frames / "samples.txt"
    if done.exists() and done.read_text() != str(a.samples):   # never mix two qualities in one film
        shutil.rmtree(frames)
        frames.mkdir()
    done.write_text(str(a.samples))
    for f in frames.glob("f_*.jpg"):                 # a stale or half-written frame is drawn again
        if f.stat().st_mtime < edited or f.read_bytes()[-2:] != b"\xff\xd9":
            f.unlink()
    with serve(site) as env:
        end = info(env, d)["end"]
        total = int(end * FPS) + 1
        todo = [i for i in range(total) if not (frames / f"f_{i:05d}.jpg").exists()]
        w = min(a.workers, len(todo))
        cuts = [todo[i * len(todo) // w] for i in range(w)] + [total] if todo else []
        jobs = [shoot(env, frames, "frames", x, y, a.samples) for x, y in zip(cuts, cuts[1:])]
        for p in jobs:
            finish(p)
        finish(shoot(env, d, "audio"))
    out = video_path(a.slug)
    out.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg("-framerate", FPS, "-i", frames / "f_%05d.jpg", "-f", "s16le", "-ar", 48000, "-ac", 2, "-i", d / "mix.pcm",
           "-frames:v", total, "-c:v", "libx264", "-crf", 17, "-pix_fmt", "yuv420p",
           "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
           "-af", "loudnorm=I=-14:TP=-1.2:LRA=9,aresample=48000", "-c:a", "aac", "-b:a", "256k",
           "-shortest", "-movflags", "+faststart", out)
    print(f"{end:.1f} s, {total} frames -> {out}")


def qa(a) -> None:
    mp4 = video_path(a.slug)
    if not mp4.exists():
        raise SystemExit(f"No {mp4}. Run: python pp.py film {a.slug} render")
    with serve(site_dir(a.slug)) as env:
        end = info(env, episode_dir(a.slug))["end"]
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(mp4), "-vf", "blackdetect=d=0.2,freezedetect=n=0.0005:d=0.5",
                          "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                               capture_output=True, text=True, check=True).stdout)
    loud = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)[-1])
    flags = [f"length {dur:.1f} s, film {end:.1f} s"] if abs(dur - end) > .2 else []
    flags += [f"loudness {loud}"] if abs(loud + 14) > 1.5 else []
    flags += [f"peak {peak} dB"] if peak > -.5 else []
    flags += [f"black at {t} s" for t in re.findall(r"black_start:([\d.]+)", log)]
    flags += [f"frozen at {t} s" for t in re.findall(r"freeze_start: ([\d.]+)", log)]
    sheet, step = mp4.with_name("qa.jpg"), max(1.0, dur / 28)
    rows = -(-int(dur / step + .999) // 7)
    ffmpeg("-i", mp4, "-vf", f"fps=1/{step:.3f},scale=216:-1,tile=7x{rows}", "-frames:v", 1, sheet)
    print(f"{dur:.1f} s, {loud} LUFS, peak {peak} dB, {'flags: ' + '; '.join(flags) if flags else 'no flags'} -> {sheet}")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="pp.py film", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("slug")
    sub = p.add_subparsers(dest="step", required=True)
    cores = max(1, min(4, os.cpu_count() or 1))
    sub.add_parser("shots").set_defaults(f=shots)
    s = sub.add_parser("stills")
    s.add_argument("at", nargs="?", help="shot:part pairs or seconds, comma separated")
    s.add_argument("--samples", type=int, default=4)
    s.add_argument("--workers", type=int, default=cores)
    s.set_defaults(f=stills)
    s = sub.add_parser("preview")
    s.add_argument("--port", type=int, default=8770)
    s.set_defaults(f=preview)
    s = sub.add_parser("edits")
    s.add_argument("file")
    s.set_defaults(f=edits)
    s = sub.add_parser("moves")
    s.add_argument("only", nargs="?", help="shot names, comma separated")
    s.add_argument("--workers", type=int, default=cores)
    s.set_defaults(f=moves)
    sub.add_parser("swing").set_defaults(f=swing)
    s = sub.add_parser("render")
    s.add_argument("--skip-moves", action="store_true", help="only when the owner says so")
    s.add_argument("--workers", type=int, default=cores)
    s.add_argument("--samples", type=int, default=7)
    s.set_defaults(f=render)
    sub.add_parser("qa").set_defaults(f=qa)
    a = p.parse_args(argv)
    a.f(a)
