#!/usr/bin/env python3
"""compare: pull the facts for /compare-video, /compare-channel and /compare-channel-strats.

Code gathers and measures; Claude only reads the compact JSON + one contact sheet and judges.

  python pp.py compare video <url|id> [<url|id> ...] [--video] [--name NAME]
  python pp.py compare channel <@handle|url|UCid> [--vs ours|<channel>] [-n 30] [--name NAME]
  python pp.py compare strats <@handle|url|UCid> [<channel> ...] [-n 30] [--name NAME]

Outputs go to $PP_WORKSPACE/compare/<name>/ :
  summary.json          the only file Claude needs to read (small)
  <videoid>/            meta.json, transcript.txt (timestamped), sheet.jpg (storyboard contact sheet)
  thumbs.jpg            channel modes: thumbnails of the top videos, tiled

Sources and what works where:
  - Metadata and channel stats: YouTube Data API v3 (key from env YOUTUBE_API_KEY, or injected by
    the cloud proxy). 1 quota unit per call, ~3 calls per channel.
  - Captions and storyboard frames: yt-dlp. These work from cloud sessions.
  - The full video file (--video, for exact cut counts) is served from googlevideo.com. Cloud
    sessions usually can't reach it. Run the same command on your own computer, or add
    googlevideo.com to the cloud environment's network allowlist. Everything else still runs
    without it: storyboard frames give an estimated visual-change rate.
"""
from __future__ import annotations

import argparse
import email
import io
import json
import re
import shutil
import statistics as st
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
from core.config import channel as load_channel, slugify, workspace  # noqa: E402
from core.youtube.api import YTDLP, api, iso_dur, video_id  # noqa: E402

SHORT_MAX_S = 180

# ---------- channels and uploads ----------

def resolve_channel(raw: str) -> dict:
    raw = raw.strip()
    if raw == "ours":
        raw = load_channel().data["channel"]["youtube_id"]
    m = re.search(r"(UC[\w-]{22})", raw)
    part = "snippet,statistics,contentDetails"
    if m:
        res = api("channels", part=part, id=m.group(1))
    else:
        h = re.search(r"@([\w.\-]+)", raw)
        handle = h.group(1) if h else raw.rstrip("/").split("/")[-1]
        res = api("channels", part=part, forHandle="@" + handle)
    if not res.get("items"):
        raise SystemExit(f"channel not found: {raw}")
    return res["items"][0]


def videos(ids: list[str]) -> list[dict]:
    out = []
    for i in range(0, len(ids), 50):
        out += api("videos", part="snippet,statistics,contentDetails",
                   id=",".join(ids[i:i + 50])).get("items", [])
    return out


def channel_uploads(ch: dict, n: int) -> list[dict]:
    pl = ch["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, tok = [], None
    while len(ids) < n:
        p = {"part": "contentDetails", "playlistId": pl, "maxResults": 50}
        if tok:
            p["pageToken"] = tok
        r = api("playlistItems", **p)
        ids += [x["contentDetails"]["videoId"] for x in r.get("items", [])]
        tok = r.get("nextPageToken")
        if not tok:
            break
    return videos(ids[:n])


def vrow(v: dict, now: datetime) -> dict:
    s, sn = v.get("statistics", {}), v["snippet"]
    pub = datetime.fromisoformat(sn["publishedAt"].replace("Z", "+00:00"))
    age = max((now - pub).total_seconds() / 86400, 0.5)
    views = int(s.get("viewCount", 0))
    dur = iso_dur(v["contentDetails"].get("duration", ""))
    return {
        "id": v["id"], "title": sn["title"], "published": sn["publishedAt"][:16],
        "age_days": round(age, 1), "dur_s": dur, "short": dur <= SHORT_MAX_S,
        "views": views, "views_per_day": round(views / age, 1),
        "likes": int(s.get("likeCount", 0)), "comments": int(s.get("commentCount", 0)),
        "tags": len(sn.get("tags", [])),
        "desc_chars": len(sn.get("description", "")),
        "chapters": len(re.findall(r"^\s*\(?\d{1,2}:\d{2}", sn.get("description", ""), re.M)),
        "thumb": (sn.get("thumbnails", {}).get("medium") or sn.get("thumbnails", {}).get("default", {})).get("url"),
    }


# ---------- captions ----------

def transcript(vid: str, d: Path) -> list[tuple[float, str]]:
    """Timestamped caption lines via yt-dlp (manual subs preferred, else auto)."""
    for f in d.glob("cap*.vtt"):
        f.unlink()
    subprocess.run(YTDLP + ["--skip-download", "--write-subs", "--write-auto-subs",
                            "--sub-langs", "en.*,en", "--sub-format", "vtt",
                            "-o", str(d / "cap"), f"https://www.youtube.com/watch?v={vid}"],
                   capture_output=True, timeout=180)
    vtts = sorted(d.glob("cap*.vtt"), key=lambda p: ("orig" in p.name, len(p.name)))
    if not vtts:
        return []
    segs, last = [], ""
    for block in vtts[0].read_text(errors="ignore").split("\n\n"):
        m = re.search(r"(\d+):(\d+):(\d+)\.(\d+) -->", block)
        if not m:
            continue
        t = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])
        lines = [re.sub(r"<[^>]+>", "", l).strip() for l in block.split("\n")[1:]]
        lines = [l for l in lines if l and "-->" not in l]
        for l in lines:  # auto-captions repeat the previous line; keep only new text
            if l != last and not last.endswith(l):
                segs.append((t, l))
                last = l
    return segs


def read_transcript(f: Path) -> list[tuple[float, str]]:
    """Read '[m:ss] text' lines (our format, or a transcript saved from vidIQ)."""
    segs = []
    for line in f.read_text(errors="ignore").splitlines():
        m = re.match(r"\s*\[?(?:(\d+):)?(\d+):(\d{2})(?:\.\d+)?\]?\s*[-–]?\s*(.+)", line)
        if m:
            segs.append((int(m[1] or 0) * 3600 + int(m[2]) * 60 + int(m[3]), m[4].strip()))
    return segs


def text_stats(segs: list[tuple[float, str]], dur: int) -> dict:
    if not segs:
        return {"captions": False}
    text = " ".join(s for _, s in segs)
    words = text.split()
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    spoken = max(segs[-1][0] - segs[0][0], 1)
    lw = [w.lower().strip(".,!?\"'") for w in words]
    hook = " ".join(s for t, s in segs if t < 30)
    return {
        "captions": True, "words": len(words),
        "wpm": round(len(words) / (spoken / 60)),
        "avg_sentence_words": round(len(words) / max(len(sents), 1), 1) if len(sents) > 3 else None,
        "questions": text.count("?"),
        "you_per_100w": round(100 * lw.count("you") / max(len(words), 1), 2),
        "numbers": len(re.findall(r"\b\d[\d,]*\b", text)),
        "hook_30s": hook[:700],
        "last_20s": " ".join(s for t, s in segs if t > dur - 20)[:400],
    }


# ---------- storyboard frames ----------

def storyboard(vid: str, d: Path, dur: int) -> dict:
    """Grab YouTube's storyboard sprites (works from the cloud), cut them into frames,
    estimate the visual-change rate and save one contact sheet."""
    from PIL import Image, ImageChops, ImageStat
    info = subprocess.run(YTDLP + ["-J", f"https://www.youtube.com/watch?v={vid}"],
                          capture_output=True, text=True, timeout=180)
    try:
        fmts = json.loads(info.stdout)["formats"]
    except Exception:
        return {"frames": 0}
    sb = [f for f in fmts if str(f.get("format_id", "")).startswith("sb")]
    if not sb:
        return {"frames": 0}
    f = max(sb, key=lambda x: x.get("width") or 0)
    rows, cols = f.get("rows") or 5, f.get("columns") or 5
    path = d / "sb.mhtml"
    subprocess.run(YTDLP + ["-f", f["format_id"], "-o", str(path),
                            f"https://www.youtube.com/watch?v={vid}"], capture_output=True, timeout=300)
    if not path.exists():
        return {"frames": 0}
    msg = email.message_from_bytes(path.read_bytes())
    frames = []
    for part in msg.walk():
        if not part.get_content_type().startswith("image"):
            continue
        sprite = Image.open(io.BytesIO(part.get_payload(decode=True))).convert("RGB")
        w, h = sprite.width // cols, sprite.height // rows
        for r in range(rows):
            for c in range(cols):
                tile = sprite.crop((c * w, r * h, (c + 1) * w, (r + 1) * h))
                if ImageStat.Stat(tile).mean != [0.0, 0.0, 0.0]:
                    frames.append(tile)
    path.unlink()
    if len(frames) < 2:
        return {"frames": len(frames)}
    step = dur / len(frames)
    small = [fr.resize((32, 18)).convert("L") for fr in frames]
    changes = [i for i in range(1, len(small))
               if ImageStat.Stat(ImageChops.difference(small[i], small[i - 1])).mean[0] > 18]
    first60 = sum(1 for i in changes if i * step <= 60)
    # contact sheet: first 60 s densely, then the rest evenly, 48 frames max, timestamp under each
    from PIL import ImageDraw
    idx = [i for i in range(len(frames)) if i * step <= 60][:16]
    rest = [i for i in range(len(frames)) if i * step > 60]
    if rest:
        k = max(1, len(rest) // (48 - len(idx)))
        idx += rest[::k][: 48 - len(idx)]
    tw, th = frames[0].size
    cols_s = 8
    sheet = Image.new("RGB", (cols_s * tw, ((len(idx) + cols_s - 1) // cols_s) * (th + 14)), "black")
    dr = ImageDraw.Draw(sheet)
    for n, i in enumerate(idx):
        x, y = (n % cols_s) * tw, (n // cols_s) * (th + 14)
        sheet.paste(frames[i], (x, y))
        t = int(i * step)
        dr.text((x + 3, y + th + 1), f"{t // 60}:{t % 60:02d}", fill="white")
    sheet.save(d / "sheet.jpg", quality=80)
    return {
        "frames": len(frames), "seconds_per_frame": round(step, 1),
        "visual_changes_per_min": round(len(changes) / (dur / 60), 1),
        "visual_changes_first_60s": first60,
        "note": "estimate from storyboard frames; misses cuts shorter than seconds_per_frame",
        "sheet": str(d / "sheet.jpg"),
    }


def full_video_cuts(vid: str, d: Path) -> dict:
    """Exact cut count from the real file. Needs googlevideo.com (usually blocked in the cloud)."""
    out = d / "video.mp4"
    r = subprocess.run(YTDLP + ["-f", "bv*[height<=360][ext=mp4]/bv*[height<=360]/18", "-o", str(out),
                                f"https://www.youtube.com/watch?v={vid}"], capture_output=True, text=True, timeout=900)
    got = next(d.glob("video.*"), None)
    if not got:
        why = ("blocked by this environment's network" if "403" in r.stderr
               else "YouTube bot check" if "not a bot" in r.stderr else r.stderr.strip()[-200:])
        return {"video": False, "why": why,
                "fix": "run this command on your own computer, or download the video yourself and pass --file <id>=<path>"}
    res = cuts_from_file(got)
    got.unlink()
    return res


def cuts_from_file(got: Path) -> dict:
    """Scene cuts in a local video file with ffmpeg's scene filter."""
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(got), "-vf", "select='gt(scene,0.3)',showinfo",
                        "-an", "-f", "null", "-"], capture_output=True, text=True)
    ts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", p.stderr)]
    if not ts:
        return {"video": True, "cuts": 0}
    gaps = [b - a for a, b in zip([0] + ts, ts)]
    return {"video": True, "cuts": len(ts), "avg_shot_s": round(st.mean(gaps), 1),
            "median_shot_s": round(st.median(gaps), 1), "cuts_first_60s": sum(t <= 60 for t in ts)}


# ---------- modes ----------

def analyse_video(vid: str, base: Path, now: datetime, full: bool, local: str | None = None) -> dict:
    d = base / vid
    d.mkdir(parents=True, exist_ok=True)
    items = videos([vid])
    if not items:
        return {"id": vid, "error": "not found"}
    row = vrow(items[0], now)
    row["channel"] = items[0]["snippet"]["channelTitle"]
    (d / "meta.json").write_text(json.dumps(items[0], indent=1))
    tf = d / "transcript.txt"
    segs = read_transcript(tf) if tf.exists() and tf.stat().st_size > 50 else transcript(vid, d)
    if segs:
        tf.write_text("\n".join(f"[{int(t) // 60}:{int(t) % 60:02d}] {s}" for t, s in segs))
    row["script"] = text_stats(segs, row["dur_s"])
    row["visual"] = storyboard(vid, d, row["dur_s"])
    if local:
        row["cuts"] = cuts_from_file(Path(local))
    elif full:
        row["cuts"] = full_video_cuts(vid, d)
    row["transcript_file"] = str(d / "transcript.txt")
    return row


def channel_profile(raw: str, n: int, now: datetime) -> dict:
    ch = resolve_channel(raw)
    rows = [vrow(v, now) for v in channel_uploads(ch, n)]
    longs = [r for r in rows if not r["short"]]
    shorts = [r for r in rows if r["short"]]
    s = ch["statistics"]

    def summ(rs):
        if not rs:
            return None
        vpd = [r["views_per_day"] for r in rs]
        med = st.median(vpd)
        dates = sorted(datetime.fromisoformat(r["published"] + ":00+00:00") for r in rs)
        gaps = [(b - a).total_seconds() / 86400 for a, b in zip(dates, dates[1:])]
        titles = [r["title"] for r in rs]
        top = sorted(rs, key=lambda r: r["views_per_day"], reverse=True)
        return {
            "count": len(rs), "median_views": int(st.median(r["views"] for r in rs)),
            "median_views_per_day": round(med, 1),
            "median_days_between_uploads": round(st.median(gaps), 1) if gaps else None,
            "median_minutes": round(st.median(r["dur_s"] for r in rs) / 60, 1),
            "like_rate_pct": round(100 * sum(r["likes"] for r in rs) / max(sum(r["views"] for r in rs), 1), 2),
            "comment_rate_pct": round(100 * sum(r["comments"] for r in rs) / max(sum(r["views"] for r in rs), 1), 3),
            "titles": {
                "avg_chars": round(st.mean(len(t) for t in titles)),
                "pct_number": round(100 * sum(bool(re.search(r"\d", t)) for t in titles) / len(titles)),
                "pct_question": round(100 * sum("?" in t for t in titles) / len(titles)),
                "pct_colon_or_dash": round(100 * sum(bool(re.search(r"[:|\-–—]", t)) for t in titles) / len(titles)),
                "pct_caps_word": round(100 * sum(bool(re.search(r"\b[A-Z]{3,}\b", t)) for t in titles) / len(titles)),
                "pct_why_how_what": round(100 * sum(bool(re.match(r"(why|how|what|the)\b", t, re.I)) for t in titles) / len(titles)),
            },
            "pct_with_chapters": round(100 * sum(r["chapters"] >= 3 for r in rs) / len(rs)),
            "avg_tags": round(st.mean(r["tags"] for r in rs), 1),
            "upload_weekday_utc": max(set(d.strftime("%a") for d in dates), key=lambda w: sum(x.strftime("%a") == w for x in dates)),
            "upload_hour_utc_median": int(st.median(d.hour for d in dates)),
            "outliers": [{"title": r["title"], "id": r["id"], "views": r["views"], "x_median": round(r["views_per_day"] / max(med, 0.1), 1),
                          "minutes": round(r["dur_s"] / 60, 1), "age_days": r["age_days"]} for r in top[:5]],
            "flops": [{"title": r["title"], "views": r["views"], "x_median": round(r["views_per_day"] / max(med, 0.1), 2)}
                      for r in top[-3:] if r["age_days"] > 7],
        }

    return {
        "channel": ch["snippet"]["title"], "id": ch["id"],
        "handle": ch["snippet"].get("customUrl"), "created": ch["snippet"]["publishedAt"][:10],
        "subscribers": int(s.get("subscriberCount", 0)), "total_views": int(s.get("viewCount", 0)),
        "video_count": int(s.get("videoCount", 0)), "sampled": len(rows),
        "long": summ(longs), "shorts": summ(shorts), "_rows": rows,
    }


def thumbs_sheet(rows: list[dict], out: Path, k: int = 12) -> str | None:
    from PIL import Image, ImageDraw
    tiles = []
    for r in rows[:k]:
        try:
            with urllib.request.urlopen(r["thumb"], timeout=20) as f:
                tiles.append((Image.open(io.BytesIO(f.read())).convert("RGB").resize((320, 180)), r))
        except Exception:
            pass
    if not tiles:
        return None
    cols = 4
    sheet = Image.new("RGB", (cols * 320, ((len(tiles) + cols - 1) // cols) * 200), "black")
    dr = ImageDraw.Draw(sheet)
    for n, (im, r) in enumerate(tiles):
        x, y = (n % cols) * 320, (n // cols) * 200
        sheet.paste(im, (x, y))
        dr.text((x + 3, y + 183), f"{r['views']:,} views  {r['title'][:38]}", fill="white")
    sheet.save(out, quality=80)
    return str(out)


def main(argv=None):
    p = argparse.ArgumentParser(prog="pp.py compare")
    sub = p.add_subparsers(dest="mode", required=True)
    v = sub.add_parser("video"); v.add_argument("videos", nargs="+"); v.add_argument("--video", action="store_true")
    v.add_argument("--file", action="append", default=[], help="<id or url>=<path to a video you downloaded>")
    c = sub.add_parser("channel"); c.add_argument("target"); c.add_argument("--vs", default="ours")
    s = sub.add_parser("strats"); s.add_argument("targets", nargs="+")
    for x in (v, c, s):
        x.add_argument("--name"); x.add_argument("-n", type=int, default=30)
    a = p.parse_args(argv)
    now = datetime.now(timezone.utc)
    stamp = now.strftime("%Y-%m-%d")

    if a.mode == "video":
        ids = [video_id(x) for x in a.videos]
        files = {video_id(k): v for k, v in (f.split("=", 1) for f in a.file)}
        base = workspace() / "compare" / (a.name or f"{stamp}-video-{'-vs-'.join(ids)}")
        base.mkdir(parents=True, exist_ok=True)
        out = {"mode": "video", "videos": [analyse_video(i, base, now, a.video, files.get(i)) for i in ids]}
    else:
        targets = [a.target, a.vs] if a.mode == "channel" else a.targets
        if a.mode == "strats" and "ours" not in targets:
            targets.append("ours")
        profs = [channel_profile(t, a.n, now) for t in targets]
        base = workspace() / "compare" / (a.name or f"{stamp}-{a.mode}-" + "-vs-".join(slugify(p_["channel"], 20) for p_ in profs))
        base.mkdir(parents=True, exist_ok=True)
        for pr in profs:
            rows = sorted([r for r in pr.pop("_rows") if not r["short"]], key=lambda r: r["views_per_day"], reverse=True)
            pr["thumbs_sheet"] = thumbs_sheet(rows, base / f"thumbs-{slugify(pr['channel'], 20)}.jpg")
            # strategy mode: hooks of the top 2 long videos per channel (captions only, no frames)
            if a.mode == "strats":
                pr["top_hooks"] = []
                for r in rows[:2]:
                    d = base / r["id"]; d.mkdir(exist_ok=True)
                    segs = transcript(r["id"], d)
                    ts = text_stats(segs, r["dur_s"])
                    pr["top_hooks"].append({"title": r["title"], "wpm": ts.get("wpm"), "hook_30s": ts.get("hook_30s")})
        out = {"mode": a.mode, "channels": profs}

    out["dir"] = str(base)
    (base / "summary.json").write_text(json.dumps(out, indent=1))
    print(f"{base}/summary.json")
    for x in out.get("videos", []):
        vi = x.get("visual", {})
        print(f"  {x.get('channel')}: {x.get('title', '')[:50]} | {x.get('script', {}).get('wpm')} wpm | "
              f"{vi.get('visual_changes_per_min')} changes/min | captions={x.get('script', {}).get('captions')}"
              + (f" | video: {x['cuts'].get('cuts', x['cuts'].get('why'))}" if "cuts" in x else ""))
    for x in out.get("channels", []):
        lg = x["long"] or {}
        print(f"  {x['channel']}: {x['subscribers']:,} subs | long median {lg.get('median_views')} views, "
              f"every {lg.get('median_days_between_uploads')} days, {lg.get('median_minutes')} min")


if __name__ == "__main__":
    main()
