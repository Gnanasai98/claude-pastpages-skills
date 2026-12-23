"""The finished breakdown: one self-contained page for people, one markdown file for the next session.

    from reverse.page import html, markdown
    html(facts, notes, {"001a": "<base64 jpeg>"})
"""
from __future__ import annotations

from html import escape as e

PARTS = [("hook", "Hook"), ("story_pattern", "Story pattern"), ("script", "Script"), ("voice", "Voice"), ("music", "Music and sound"),
         ("look", "Look"), ("captions", "Text on screen")]
LISTS = [("works", "What works"), ("weak", "What is weak"), ("recipe", "Recipe to reuse")]


def clock(t: float) -> str:
    return f"{int(t // 60)}:{t % 60:04.1f}"


def sounds(s: dict, N: dict) -> list[str]:
    """Effects of one shot: Claude's name for it when notes.json has one, else its measured shape."""
    return [f"{clock(f['at'])} " + (N["effects"].get(str(f["at"])) or f["kind"] + (" (faint)" if f["strength"] < .6 else "")) for f in s["effects"]]


def numbers(F: dict) -> list[tuple[str, str]]:
    p, a = F["pace"], F["sound"]
    v, b = a.get("voice", {}), a.get("backing", {})
    out = [("Length", f"{F['section'][1] - F['section'][0]:.0f} s"), ("Shots", str(p["shots"])), ("Average shot", f"{p['average_shot']} s"),
           ("Cuts in first 5 s", str(p["cuts_in_first_5s"]))]
    if v.get("spoken"):
        out += [("Words", str(v["words"])), ("Words a minute", str(v["words_per_minute"])), ("Voice pitch", f"{v.get('pitch_hz', '?')} Hz")]
    if b:
        out += [("Music", f"{b['beats_per_minute']:.0f} bpm" if b["beats_per_minute"] else "no steady beat")]
        if b["db_below_voice"] is not None:
            out += [("Backing under voice", f"{b['db_below_voice']} dB")]
    return out


CSS = """
:root{--bg:#f7f5f0;--ink:#1d1c1a;--soft:#6a665e;--line:#ddd8cd;--card:#fff;--key:#a8321f}
@media(prefers-color-scheme:dark){:root{--bg:#171614;--ink:#efece5;--soft:#a39e93;--line:#36332e;--card:#201e1b;--key:#f08a6f}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main{max-width:1080px;margin:auto;padding:32px 16px 80px}h1{font-size:30px;line-height:1.2;margin:0 0 8px;text-wrap:balance}
h2{font-size:20px;margin:40px 0 12px}h3{font-size:16px;margin:0 0 4px}p{margin:0 0 12px;max-width:70ch}.soft{color:var(--soft);font-size:14px}
dl{display:flex;flex-wrap:wrap;gap:12px 28px;margin:20px 0;padding:16px 0;border-block:1px solid var(--line)}dt{font-size:13px;color:var(--soft)}
dd{margin:0;font-size:20px;font-weight:650;font-variant-numeric:tabular-nums}.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:20px 32px}
.shot{display:grid;grid-template-columns:minmax(0,330px) minmax(0,1fr);gap:18px;padding:16px 0;border-top:1px solid var(--line)}
.wide .shot{grid-template-columns:minmax(0,480px) minmax(0,1fr)}.pics{display:grid;grid-template-columns:repeat(3,1fr);gap:4px}.pics img{width:100%;display:block;border-radius:4px}
.said{font-weight:600}.at{color:var(--key);font-weight:650;font-variant-numeric:tabular-nums}.shot p{margin:0 0 6px}li{margin-bottom:6px;max-width:70ch}ol,ul{padding-left:22px}
.nopics .shot{grid-template-columns:1fr}table{border-collapse:collapse;width:100%}td,th{text-align:left;vertical-align:top;padding:8px 12px 8px 0;border-top:1px solid var(--line)}.scroll{overflow-x:auto}
@media(max-width:640px){.shot,.wide .shot{grid-template-columns:1fr}}"""


def html(F: dict, N: dict, pics: dict[str, str]) -> str:
    o = [f"<h1>{e(F['title'])}</h1><p>{e(N['summary'])}</p>",
         "<dl>" + "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in numbers(F)) + "</dl>",
         "<div class=two>" + "".join(f"<section><h3>{t}</h3><p>{e(N[k])}</p></section>" for k, t in PARTS if N.get(k)) + "</div>"]
    if beats := [b for b in N.get("beats", []) if b.get("beat")]:
        o.append("<h2>Structure</h2><div class=scroll><table><tr><th>Time<th>Beat<th>Why it is there</tr>" + "".join(
            f"<tr><td class=at>{clock(b['from'])} to {clock(b['to'])}<td>{e(b['beat'])}<td>{e(b['why'])}</tr>" for b in beats) + "</table></div>")
    o += [f"<h2>{t}</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in N[k]) + "</ul>" for k, t in LISTS if N.get(k)]
    if F["sound"]["lines"]:
        o.append("<h2>Full script</h2><ol>" + "".join(f"<li><span class=at>{clock(x['a'])}</span> {e(x['text'])}</li>" for x in F["sound"]["lines"]) + "</ol>")
    o.append("<h2>Every shot</h2>")
    for s in F["shots"]:
        n = N["shots"][str(s["n"])]
        img = "".join(f"<img alt='' loading=lazy src='data:image/jpeg;base64,{pics[k]}'>" for k in (f"{s['n']:03d}{c}" for c in "abc") if k in pics)
        o.append(f"<div class=shot>{f'<div class=pics>{img}</div>' if img else ''}<div><p><span class=at>{s['n']}. {clock(s['start'])}</span> <span class=soft>{s['seconds']} s"
                 + (f", camera {e(s['camera'])}" if s.get("camera") not in (None, "unclear") else "") + "</span></p>"
                 + (f"<p class=said>“{e(s['said'])}”</p>" if s["said"] else "<p class=soft>No words</p>") + f"<p>{e(n['see'])}</p>"
                 + (f"<p class=soft>Text: {e(n['text'])}</p>" if n.get("text") else "") + (f"<p class=soft>Job: {e(n['job'])}</p>" if n.get("job") else "")
                 + (f"<p class=soft>Sound: {e('; '.join(sounds(s, N)))}</p>" if s["effects"] else "") + "</div></div>")
    o.append("<h2>What this could not tell</h2><ul>" + "".join(f"<li>{e(m)}</li>" for m in F["missing"] + N.get("unsure", [])) + "</ul>")
    kind = "" if F["video"]["height"] >= F["video"]["width"] else "wide"
    return (f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{e(F['title'])}: breakdown</title>"
            f"<style>{CSS}</style><main class='{kind if pics else 'nopics'}'>{''.join(o)}</main></html>")


def markdown(F: dict, N: dict) -> str:
    o = [f"# Breakdown: {F['title']}", "", f"Source: {F['source']}", "", N["summary"], "", ", ".join(f"{k} {v}" for k, v in numbers(F)), ""]
    for k, t in PARTS:
        if N.get(k):
            o += [f"**{t}:** {N[k]}", ""]
    if beats := [b for b in N.get("beats", []) if b.get("beat")]:
        o += ["## Structure", "", *(f"- {clock(b['from'])} to {clock(b['to'])}: {b['beat']}. {b['why']}" for b in beats), ""]
    for k, t in LISTS:
        if N.get(k):
            o += [f"## {t}", "", *(f"- {x}" for x in N[k]), ""]
    if F["sound"]["lines"]:
        o += ["## Full script", "", *(f"{x['n']}. [{clock(x['a'])}] {x['text']}" for x in F["sound"]["lines"]), ""]
    o += ["## Every shot", ""]
    for s in F["shots"]:
        n = N["shots"][str(s["n"])]
        o.append(f"{s['n']}. [{clock(s['start'])}, {s['seconds']} s, camera {s.get('camera', 'not measured')}] {n['see']}"
                 + (f" Text: {n['text']}." if n.get("text") else "") + (f" Job: {n['job']}" if n.get("job") else "")
                 + (f" Sound: {'; '.join(sounds(s, N))}." if s["effects"] else ""))
    return "\n".join(o + ["", "## What this could not tell", "", *(f"- {m}" for m in F["missing"] + N.get("unsure", []))]) + "\n"
