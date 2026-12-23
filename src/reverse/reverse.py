"""Take a finished video apart: script, voice, music, effects, cuts, camera and frames for /reverse.

  python pp.py reverse <file or YouTube link> [--name NAME] [--start 0 --end 60] [--lang en]
  python pp.py reverse <YouTube link> --browser browser.json     facts read by browser.js, when the file is blocked
  python pp.py reverse build <name>                              notes.json + facts -> breakdown.html and breakdown.md

Everything lands in $PP_WORKSPACE/reverse/<name>/ :
  facts.md        measured facts, the small file Claude reads
  facts.json      the same with every word time
  hook.jpg, shots-N.jpg   frames to look at (start, middle and end of every shot)
  notes.json      Claude's half: what is seen and why it works (skeleton written on the first run)
  breakdown.html, breakdown.md   the finished breakdown
"""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from core.config import slugify, workspace
from core.youtube.api import YTDLP, api, video_id

MAX_S = 600      # longest section taken apart in one go
FAINT = .6       # effects weaker than this are often the music


def home(name: str) -> Path:
    return workspace() / "reverse" / name


def probe(path: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,avg_frame_rate:stream_side_data=rotation",
                        "-of", "json", str(path)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"{path} is not a video ffmpeg can read.")
    d = json.loads(r.stdout)
    pic = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    if not pic:
        raise SystemExit(f"{path} has no picture, only sound.")
    a, b = (int(x) for x in pic["avg_frame_rate"].split("/"))
    w, h = pic["width"], pic["height"]
    if any(abs(int(s.get("rotation", 0))) % 180 == 90 for s in pic.get("side_data_list", [])):
        w, h = h, w
    return {"seconds": float(d["format"]["duration"]), "width": w, "height": h, "fps": a / b if a and b else 30,
            "sound": any(s["codec_type"] == "audio" for s in d["streams"])}


def about(vid: str) -> dict:
    """Title, channel and counts from the YouTube Data API. Empty when there is no key."""
    try:
        v = api("videos", part="snippet,statistics", id=vid)["items"][0]
    except Exception:
        return {}
    s = v.get("statistics", {})
    return {"title": v["snippet"]["title"], "channel": v["snippet"]["channelTitle"], "published": v["snippet"]["publishedAt"][:10],
            "views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)), "comments": int(s.get("commentCount", 0))}


def download(vid: str, folder: Path) -> Path:
    subprocess.run(YTDLP + ["-f", "bv*[height<=1280]+ba/b", "--merge-output-format", "mp4", "-o", str(folder / "video.%(ext)s"),
                            f"https://www.youtube.com/watch?v={vid}"], capture_output=True, text=True, timeout=900)
    got = next(folder.glob("video.*"), None)
    if not got:
        raise SystemExit("YouTube did not hand over the video file here. Either give the file itself (best: sound is heard too),\n"
                         "or read the link with src/reverse/browser.js in the built-in browser and pass --browser browser.json.")
    return got


def add_lines(shots: list[dict], lines: list[dict], words: list[dict], fx: list[dict]) -> None:
    """Tie the words and effects to the shots they fall in."""
    for s in shots:
        s["said"] = " ".join(w["w"] for w in words if s["start"] <= (w["a"] + w["b"]) / 2 < s["end"])
        s["lines"] = [x["n"] for x in lines if x["a"] < s["end"] and x["b"] > s["start"]]
        s["effects"] = [f for f in fx if s["start"] - .15 <= f["peak_at"] < s["end"] - .15]


def pace(shots: list[dict], end: float) -> dict:
    d = sorted(s["seconds"] for s in shots)
    start = shots[0]["start"]
    return {"shots": len(shots), "average_shot": round(sum(d) / len(d), 2), "median_shot": d[len(d) // 2],
            "shortest": d[0], "longest": d[-1], "cuts_in_first_5s": sum(start < s["start"] <= start + 5 for s in shots),
            "shots_per_10s": [sum(t <= s["start"] < t + 10 for s in shots) for t in [start + 10 * i for i in range(int((end - start - .01) // 10) + 1)]]}


def clock(t: float) -> str:
    return f"{int(t // 60)}:{t % 60:04.1f}"


def fx_text(f: dict) -> str:
    return f"{f['kind']} at {clock(f['at'])}" + (" (faint, may be music)" if f["strength"] < FAINT else "")


def facts_md(F: dict) -> str:
    v, a, p = F["video"], F["sound"], F["pace"]
    o = [f"# Measured facts: {F['title']}", "", f"Source: {F['source']}. {v['seconds']:.1f} s, {v['width']}x{v['height']}" + (f", {v['fps']:.0f} fps." if v["fps"] else ".")]
    if F["about"]:
        o.append("YouTube: " + ", ".join(f"{k} {x}" for k, x in F["about"].items() if k != "title"))
    o += ["", "Could not measure:", *(f"- {m}" for m in F["missing"])] if F["missing"] else []
    o += ["", f"**Pace:** {p['shots']} shots, average {p['average_shot']} s, median {p['median_shot']} s, {p['shortest']} to {p['longest']} s; "
          f"{p['cuts_in_first_5s']} cuts in the first 5 s; shots per 10 s: {p['shots_per_10s']}"]
    vo = a.get("voice", {})
    if vo.get("spoken"):
        o.append(f"**Voice:** {vo['words']} words, {vo['words_per_minute']} words a minute overall and {vo['words_per_minute_while_talking']} while talking; "
                 f"first word {vo['first_word_at']} s, {vo['tail_without_voice']} s left after the last. Pitch {vo.get('pitch_hz', '?')} Hz, "
                 f"moving {vo.get('pitch_range_semitones', '?')} semitones. Language {a['language']}.")
        o.append("**Pauses:** " + (", ".join(f"{q['seconds']} s at {clock(q['at'])}" for q in vo["pauses"]) or "none over 0.35 s"))
        o.append("**Said hardest:** " + ", ".join(vo.get("stressed_words", [])))
    if a.get("backing"):
        b = a["backing"]
        o.append(f"**Backing (music and effects):** {str(b['beats_per_minute']) + ' beats a minute' if b['beats_per_minute'] else 'no steady beat found'}, "
                 + (f"{b['db_below_voice']} dB under the voice; " if b["db_below_voice"] is not None else "") +
                 f"whole mix {a['loudness_lufs']} LUFS. Level every 2 s against its own middle, dB: {b['level_every_2s']}")
    o += ["", "## Script", ""]
    o += [f"{x['n']}. [{clock(x['a'])}] {x['text']}" + (f"  (unsure: {', '.join(x['unsure'])})" if x.get("unsure") else "") for x in a["lines"]] or ["No speech found."]
    o += ["", "## Shots", "", "| # | Start | Length | Camera | Said | Effects |", "|---|---|---|---|---|---|"]
    o += [f"| {s['n']} | {clock(s['start'])} | {s['seconds']} | {s.get('camera', '')} | {s['said']} | {'; '.join(map(fx_text, s['effects']))} |" for s in F["shots"]]
    return "\n".join(o) + "\n"


def skeleton(F: dict) -> dict:
    return {"summary": "", "story_pattern": "", "hook": "", "beats": [{"from": 0, "to": 0, "beat": "", "why": ""}],
            "shots": {str(s["n"]): {"see": "", "text": "", "job": ""} for s in F["shots"]}, "join": [], "effects": {},
            "script": "", "voice": "", "music": "", "look": "", "captions": "", "works": [], "weak": [], "recipe": [], "unsure": []}


def save(out: Path, F: dict) -> None:
    (out / "facts.json").write_text(json.dumps(F, ensure_ascii=False))
    (out / "facts.md").write_text(facts_md(F))
    if not (out / "notes.json").exists():
        (out / "notes.json").write_text(json.dumps(skeleton(F), indent=1))


def from_file(path: Path, a, name: str, title: str, info: dict) -> None:
    from reverse.listen import hear
    from reverse.picture import frame_sheets, read
    v = probe(path)
    start, end = a.start, min(a.end or v["seconds"], v["seconds"])
    if end - start <= 0:
        raise SystemExit(f"--start {start} is past the end of a {v['seconds']:.0f} s video.")
    if end - start > MAX_S:
        raise SystemExit(f"{(end - start) / 60:.0f} minutes is too long for one pass. Pick up to {MAX_S // 60} minutes with --start and --end (seconds).")
    out = home(name)
    out.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as ex:
        pic = ex.submit(read, path, start, end, v["width"], v["height"], v["fps"])
        snd = ex.submit(hear, path, start, end, a.lang) if v["sound"] else None
        shots, extra = pic.result()
        sound = snd.result() if snd else {"silent": True, "words": [], "lines": [], "effects": []}
    missing = ["the video has no sound"] if sound.get("silent") else ["quiet effects under loud music, and what made each sound: only a rough shape is measured, so names of sounds are inferred from the picture"]
    if start or end < v["seconds"]:
        missing.append(f"anything outside {clock(start)} to {clock(end)}")
    if not sound["lines"] and not sound.get("silent"):
        missing.append("a script: no speech was recognised")
    for old in out.glob("shots-*.jpg"):
        old.unlink()
    sheets = frame_sheets(shots, extra.pop("_hook"), out)
    (out / "frames").mkdir(exist_ok=True)
    for s in shots:
        for j, tag in zip(s.pop("_jpg"), "abc"):
            (out / "frames" / f"{s['n']:03d}{tag}.jpg").write_bytes(j.tobytes())
    add_lines(shots, sound["lines"], sound["words"], sound["effects"])
    F = {"name": name, "title": title, "source": a.source if info else path.name, "about": info, "video": v, "section": [start, end], "flashes": extra["flashes"],
         "pace": pace(shots, end), "sound": sound, "shots": shots, "missing": missing}
    save(out, F)
    print(f"{len(shots)} shots, {len(sound['lines'])} spoken lines, {len(sound['effects'])} effects -> {out}/facts.md\nLook at: {', '.join(sheets)}")


def from_browser(a, name: str, info: dict) -> None:
    b = json.loads(Path(a.browser).read_text())
    dur, cuts = b["duration"], b["cuts"]
    said = [{"n": i + 1, "a": t, "b": b["transcript"][i + 1][0] if i + 1 < len(b["transcript"]) else dur, "text": x}
            for i, (t, x) in enumerate(b["transcript"])]
    shots = [{"n": i + 1, "start": s, "end": e, "seconds": round(e - s, 2)} for i, (s, e) in enumerate(zip(cuts, [*cuts[1:], dur]))]
    for s in shots:
        s["lines"] = [x["n"] for x in said if x["a"] < s["end"] and x["b"] > s["start"]]
        s["said"], s["effects"] = " / ".join(x["text"] for x in said if x["n"] in s["lines"]), []
    F = {"name": name, "title": info.get("title") or b["title"], "source": a.source, "about": info, "section": [0, dur], "flashes": [],
         "video": {"seconds": dur, "width": b["width"], "height": b["height"], "fps": 0, "sound": True},
         "pace": pace(shots, dur), "sound": {"words": [], "lines": said, "effects": []}, "shots": shots,
         "missing": ["all sound: the voice, music and effects were not heard, only YouTube's transcript was read",
                     "camera moves, and some cuts between shots that look alike", *([] if said else ["the script: YouTube showed no transcript"])]}
    out = home(name)
    out.mkdir(parents=True, exist_ok=True)
    save(out, F)
    print(f"{len(shots)} shots, {len(said)} transcript lines, no sound -> {out}/facts.md")


def join(F: dict, numbers: list[int]) -> None:
    """Undo false cuts: glue each listed shot to the one before it."""
    for n in sorted(numbers, reverse=True):
        i = next((i for i, s in enumerate(F["shots"]) if s["n"] == n), 0)
        if i:
            a, b = F["shots"][i - 1], F["shots"].pop(i)
            a |= {"end": b["end"], "seconds": round(b["end"] - a["start"], 2), "said": f"{a['said']} {b['said']}".strip(),
                  "effects": a["effects"] + b["effects"], "lines": sorted({*a["lines"], *b["lines"]})}
            if "camera" in a:
                a["camera"] = "unclear"
    F["pace"] = pace(F["shots"], F["section"][1])


def build(name: str) -> None:
    from reverse.page import html, markdown
    out = home(name)
    if not (out / "facts.json").exists():
        raise SystemExit(f"Nothing measured in {out}. Run: python pp.py reverse <file or link> --name {name}")
    F, N = (json.loads((out / f).read_text()) for f in ("facts.json", "notes.json"))
    join(F, N.get("join", []))
    blank = [s["n"] for s in F["shots"] if not N["shots"].get(str(s["n"]), {}).get("see")]
    empty = [k for k in ("summary", "hook", "look", "recipe") if not N.get(k)]
    if blank or empty:
        raise SystemExit(f"notes.json is not finished. Shots without a description: {blank or 'none'}. Empty parts: {', '.join(empty) or 'none'}.")
    pics = {}
    for f in sorted((out / "frames").glob("*.jpg")):
        r = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(f), "-vf", "scale='if(gt(iw,ih),300,170)':-2", "-q:v", "5", "-f", "mjpeg", "-"],
                           capture_output=True, check=True)
        pics[f.stem] = base64.b64encode(r.stdout).decode()
    (out / "breakdown.html").write_text(html(F, N, pics))
    (out / "breakdown.md").write_text(markdown(F, N))
    print(f"breakdown ready -> {out}/breakdown.html and breakdown.md")


def main(argv: list[str]) -> None:
    if argv[:1] == ["build"]:
        if len(argv) != 2:
            raise SystemExit("usage: pp.py reverse build <name>")
        return build(argv[1])
    p = argparse.ArgumentParser(prog="pp.py reverse", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("source"); p.add_argument("--name"); p.add_argument("--browser"); p.add_argument("--lang")
    p.add_argument("--start", type=float, default=0); p.add_argument("--end", type=float)
    a = p.parse_args(argv)
    f = Path(a.source).expanduser()
    if f.is_file():
        return from_file(f, a, slugify(a.name or f.stem), a.name or f.stem, {})
    if "youtu" not in a.source and not a.source.startswith("http"):
        raise SystemExit(f"No file at {f}. Give a video file or a YouTube link.")
    vid = video_id(a.source)
    info = about(vid)
    name = slugify(a.name or info.get("title", "") or vid) or vid.lower()
    if a.browser:
        return from_browser(a, name, info)
    with tempfile.TemporaryDirectory() as d:       # the download is only measured, never kept
        from_file(download(vid, Path(d)), a, name, info.get("title", vid), info)
