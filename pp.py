#!/usr/bin/env python3
"""pp: the mechanical half of the pipeline. Code does this; Claude only does judgment.

Each slash command in .claude/commands/ calls one of these, then Claude writes or reviews.

  python pp.py setup                         install and build the film engine (once per machine)
  python pp.py report                        daily data pull -> compact JSON (src/research/)
  python pp.py pick "<title>" [--sec 55]     start an episode (src/ideas/)
  python pp.py status [slug]                 stage, what is waiting, next command
  python pp.py approve [slug]                pass the current approval gate
  python pp.py stage <slug> <stage> [--note] set a stage (used by the skills)
  python pp.py stats [slug] [file]           word budget and script checks (src/script/)
  python pp.py audio [slug] [--voice am_michael] [--speed 1.1]   voice, word times, music, effects (src/audio/)
  python pp.py film <slug> shots|stills|preview|edits|moves|swing|render|qa  the 3D film (src/video/)
  python pp.py publish [slug] [--confirm]    upload PRIVATE (src/publish/)
  python pp.py quota                         YouTube API quota used today
  python pp.py docs                          check docs: rule IDs, copied lines, links, file sizes
  python pp.py compare video|channel|strats ...   facts for the /compare-* commands (src/compare/)
  python pp.py reverse <file|link> | build <name>   take a video apart for /reverse (src/reverse/)
  python pp.py yt channel|analytics|search|transcript|auth ...   upstream YouTube API scripts (src/research/)

[slug] defaults to the most recently touched unfinished episode.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent
SRC = REPO / "src"   # every feature folder lives here
sys.path.insert(0, str(SRC))

from core import episode  # noqa: E402
from core.config import channel, episode_dir, workspace  # noqa: E402


def cmd_setup(a):
    from core.config import engine_dir
    from core.site import install
    install()
    print(f"film engine ready -> {engine_dir()}")


def cmd_report(a):
    subprocess.run([sys.executable, str(SRC / "research" / "daily_snapshot.py")], check=True)


def cmd_pick(a):
    st = episode.create(a.title, a.sec)
    print(f"picked '{st['title']}' -> {episode_dir(st['slug'])}  ({st['seconds']} s, {st['words']} words)")


def cmd_status(a):
    if a.slug:
        slugs = [a.slug]
    else:
        root = workspace() / "scripts"
        slugs = [p.parent.name for p in sorted(root.glob("*/state.json"), key=lambda p: p.stat().st_mtime, reverse=True)][:5]
    if not slugs:
        print(f"No episodes yet in {workspace()}. Start with /report or /pick.")
        return
    for s in slugs:
        st = episode.load(s)
        what, nxt = episode.describe(st)
        wait = " (WAITING ON YOU)" if st["stage"].endswith("_review") else ""
        print(f"{s}: {st['stage']}{wait} - {what}. Next: {nxt}")


def cmd_approve(a):
    st = episode.approve(episode.resolve(a.slug))
    print(f"{st['slug']}: now {st['stage']}. Next: {episode.describe(st)[1]}")


def cmd_stage(a):
    st = episode.advance(a.slug, a.stage, a.note)
    print(f"{st['slug']}: {st['stage']}")


def cmd_stats(a):
    from script.script_stats import run, summary
    slug = episode.resolve(a.slug)
    d = episode_dir(slug)
    f = d / a.file if a.file else max(d.glob("draft_v*.md"), key=lambda p: int(p.stem.split("_v")[1]), default=d / "script.md")
    if not f.exists():
        raise SystemExit(f"No draft at {f}. Write draft_v1.md first.")
    st = episode.load(slug)
    ch = channel()
    r = run(f, st["words"], ch.data["defaults"]["words_per_minute"], ch.file("style_guide"))
    print(f"{f.name}: {summary(r)}")


def cmd_audio(a):
    from audio.make import make
    slug = episode.resolve(a.slug)
    r = make(slug, episode.load(slug)["title"], a.voice, a.speed)
    st = episode.advance(slug, "audio_done", f"{r['seconds']} s of speech, voice {r['voice']}")
    print(f"{slug}: {r['lines']} lines, {r['seconds']} s of speech for a {st['seconds']} s target, voice {r['voice']}. Next: /storyboard")


def cmd_film(a):
    from video.film import main as film_main
    film_main(a.args)


def cmd_publish(a):
    from publish.upload import upload
    print(json.dumps(upload(episode.resolve(a.slug), a.confirm)))


def cmd_docs(a):
    sys.exit(subprocess.run([sys.executable, str(SRC / "core" / "docs_check.py"), "--root", str(REPO)]).returncode)


def cmd_quota(a):
    subprocess.run([sys.executable, str(SRC / "core" / "youtube" / "quota_tracker.py"), "--check"], check=True)


def cmd_compare(a):
    from compare.compare import main as compare_main
    compare_main(a.args)


def cmd_reverse(a):
    from reverse.reverse import main as reverse_main
    reverse_main(a.args)


YT = {
    "channel": "research/youtube_data/fetch_channel_data.py",
    "analytics": "research/youtube_data/fetch_video_analytics.py",
    "search": "research/youtube_data/search_competitor_videos.py",
    "transcript": "research/youtube_data/fetch_transcript.py",
    "auth": "core/youtube/youtube_auth.py",
}


def cmd_yt(a):
    if not a.args or a.args[0] not in YT:
        sys.exit("usage: pp.py yt " + "|".join(YT) + " [args]  (see each script's --help)")
    sys.exit(subprocess.run([sys.executable, str(SRC / YT[a.args[0]]), *a.args[1:]]).returncode)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup").set_defaults(f=cmd_setup)
    sub.add_parser("report").set_defaults(f=cmd_report)
    s = sub.add_parser("pick"); s.add_argument("title"); s.add_argument("--sec", type=int); s.set_defaults(f=cmd_pick)
    s = sub.add_parser("status"); s.add_argument("slug", nargs="?"); s.set_defaults(f=cmd_status)
    s = sub.add_parser("approve"); s.add_argument("slug", nargs="?"); s.set_defaults(f=cmd_approve)
    s = sub.add_parser("stage"); s.add_argument("slug"); s.add_argument("stage"); s.add_argument("--note"); s.set_defaults(f=cmd_stage)
    s = sub.add_parser("stats"); s.add_argument("slug", nargs="?"); s.add_argument("file", nargs="?"); s.set_defaults(f=cmd_stats)
    s = sub.add_parser("audio"); s.add_argument("slug", nargs="?"); s.add_argument("--voice"); s.add_argument("--speed", type=float); s.set_defaults(f=cmd_audio)
    s = sub.add_parser("film", add_help=False); s.add_argument("args", nargs=argparse.REMAINDER); s.set_defaults(f=cmd_film)
    s = sub.add_parser("publish"); s.add_argument("slug", nargs="?"); s.add_argument("--confirm", action="store_true"); s.set_defaults(f=cmd_publish)
    sub.add_parser("quota").set_defaults(f=cmd_quota)
    sub.add_parser("docs").set_defaults(f=cmd_docs)
    s = sub.add_parser("compare", add_help=False); s.add_argument("args", nargs=argparse.REMAINDER); s.set_defaults(f=cmd_compare)
    s = sub.add_parser("reverse", add_help=False); s.add_argument("args", nargs=argparse.REMAINDER); s.set_defaults(f=cmd_reverse)
    s = sub.add_parser("yt", add_help=False); s.add_argument("args", nargs=argparse.REMAINDER); s.set_defaults(f=cmd_yt)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
