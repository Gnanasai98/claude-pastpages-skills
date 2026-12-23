"""Sound measurements for /reverse: words, voice, music and sound effects. Called by reverse.py.

    from reverse.listen import hear
    facts = hear(Path("video.mp4"), start=0, end=55.7)

Free and local. The speech model (faster-whisper, about 550 MB) and the voice remover (Spleeter, 80 MB)
download once. Effects are found by taking the voice out, then subtracting what the music repeats every bar.
They are described by their shape (low hit, click, whoosh): what made the sound is for the reader to judge.
"""
from __future__ import annotations

import re
import subprocess
import urllib.request
from pathlib import Path

import numpy as np

CACHE = Path.home() / ".cache" / "pp-listen"
STEMS = "https://huggingface.co/csukuangfj/sherpa-onnx-spleeter-2stems/resolve/main/"
SR, HOP, WIN = 22050, 220, 1024     # analysis rate, 10 ms steps
FR = SR / HOP
NEED = .4            # how far a sound must stand out of the music, in doublings averaged over all bands

LONG = ("riser", "swell", "whoosh", "hit with a long tail")


def pcm(path: Path, sr: int, ch: int, start: float, end: float) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(start), "-t", str(end - start), "-i", str(path),
                          "-vn", "-ac", str(ch), "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "f4").reshape(-1, ch)


# ---------- words ----------

def words(path: Path, start: float, end: float, lang: str | None) -> tuple[list[dict], str]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise SystemExit("faster-whisper is missing. Run: pip install -r requirements.txt") from None
    x = pcm(path, 16000, 1, start, end)[:, 0].copy()
    if not lang:
        lang = WhisperModel("tiny", device="cpu", compute_type="int8").detect_language(x[:16000 * 60])[0]
    model = WhisperModel("small.en" if lang == "en" else "small", device="cpu", compute_type="int8", cpu_threads=4)
    segs, info = model.transcribe(x, word_timestamps=True, language=lang)
    out = [{"w": w.word.strip(), "a": round(float(w.start) + start, 2), "b": round(float(w.end) + start, 2),
            "sure": round(float(w.probability), 2)} for s in segs if s.no_speech_prob < .8 for w in s.words]
    return out, info.language


def really_said(ws: list[dict], v: np.ndarray, start: float) -> list[dict]:
    """Drop words the speech model imagined: there is almost no voice at that moment."""
    loud = [np.abs(v[int((w["a"] - start) * SR):int((w["b"] - start) * SR) + 1]).max(initial=0) for w in ws]
    need = max(.01, .08 * float(np.percentile(loud, 80))) if loud else 0
    return [w for w, q in zip(ws, loud) if q >= need]


def sentences(ws: list[dict]) -> list[dict]:
    """Spoken lines: split at the end of a sentence, or at a pause over 0.7 s."""
    out, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        last = i + 1 == len(ws)
        if last or re.search(r"[.?!।]$", w["w"]) or ws[i + 1]["a"] - w["b"] > .7:
            out.append({"n": len(out) + 1, "a": cur[0]["a"], "b": cur[-1]["b"], "text": " ".join(x["w"] for x in cur),
                        "unsure": [x["w"] for x in cur if x["sure"] < .5]})
            cur = []
    return out


# ---------- voice and backing ----------

def split_voice(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """44.1 kHz stereo in; the voice and everything else out, mono at SR. Works through long files in pieces."""
    import sherpa_onnx as so
    CACHE.mkdir(parents=True, exist_ok=True)
    for name in ("vocals.onnx", "accompaniment.onnx"):
        f = CACHE / name
        if not f.exists():
            urllib.request.urlretrieve(STEMS + name, f.with_suffix(".part"))
            f.with_suffix(".part").replace(f)
    m = so.OfflineSourceSeparationModelConfig(num_threads=4)
    m.spleeter.vocals, m.spleeter.accompaniment = str(CACHE / "vocals.onnx"), str(CACHE / "accompaniment.onnx")
    sep = so.OfflineSourceSeparation(so.OfflineSourceSeparationConfig(model=m))
    pad, piece, out = 44100, 44100 * 60, ([], [])
    for i in range(0, len(x), piece):      # one second of margin each side: the model is wrong at its edges
        a, b = i - pad, min(len(x), i + piece)
        y = np.zeros((b + pad - a, 2), "f4")
        src = x[max(0, a):b + pad]
        y[max(0, -a):max(0, -a) + len(src)] = src
        for keep, st in zip(out, sep.process(sample_rate=44100, samples=np.ascontiguousarray(y.T)).stems):
            keep.append(np.clip(np.array(st.data).mean(0)[pad:pad + b - i], -1, 1))
    return tuple(np.concatenate(k)[::2] for k in out)


def mel(x: np.ndarray, bands: int = 40) -> tuple[np.ndarray, np.ndarray]:
    """Power per band every 10 ms, and each band's centre in Hz."""
    x = np.pad(x, WIN // 2)
    fr = np.lib.stride_tricks.sliding_window_view(x, WIN)[::HOP]
    win, f = np.hanning(WIN).astype("f4"), np.fft.rfftfreq(WIN, 1 / SR)
    edge = 700 * (10 ** (np.linspace(0, 2595 * np.log10(1 + 10000 / 700), bands + 2) / 2595) - 1)
    fb = np.array([np.interp(f, edge[i:i + 3], [0, 1, 0]) for i in range(bands)], "f4").T
    fb /= np.maximum(fb.sum(0), 1e-6)
    out = [(np.abs(np.fft.rfft(fr[i:i + 4000] * win)).astype("f4") ** 2) @ fb for i in range(0, len(fr), 4000)]
    return np.concatenate(out), edge[1:-1]


def level(p: np.ndarray) -> float:
    return round(float(10 * np.log10(max(p.mean(), 1e-12))), 1)


def voice_facts(v: np.ndarray, ws: list[dict], start: float, end: float) -> dict:
    """Pace, pauses, pitch and the words said hardest."""
    if not ws:
        return {"spoken": False}
    pitch, loud = [], []
    for w in ws:
        s = v[int((w["a"] - start) * SR):int((w["b"] - start) * SR)]
        loud.append(20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-6) if len(s) else -120)
        best = []
        for i in range(0, len(s) - 1024, 512):
            z = s[i:i + 1024] - s[i:i + 1024].mean()
            ac = np.fft.irfft(np.abs(np.fft.rfft(z, 2048)) ** 2)[:SR // 60]
            k = SR // 400 + int(np.argmax(ac[SR // 400:]))
            if ac[0] > 1e-3 and ac[k] > .5 * ac[0]:
                best.append(SR / k)
        pitch.append(float(np.median(best)) if best else np.nan)
    pitch, loud = np.array(pitch), np.array(loud)
    talk = sum(w["b"] - w["a"] for w in ws)
    gaps = [(a["b"], round(b["a"] - a["b"], 2)) for a, b in zip(ws, ws[1:]) if b["a"] - a["b"] >= .35]
    span = ws[-1]["b"] - ws[0]["a"]
    out = {"spoken": True, "words": len(ws), "words_per_minute": round(len(ws) / max(span, 1) * 60),
           "words_per_minute_while_talking": round(len(ws) / max(talk, 1) * 60),
           "first_word_at": ws[0]["a"], "last_word_ends": ws[-1]["b"], "tail_without_voice": round(end - ws[-1]["b"], 2),
           "pauses": [{"at": a, "seconds": s} for a, s in gaps]}
    if np.isfinite(pitch).sum() > 5:
        mid = float(np.nanmedian(pitch))
        semi = 12 * np.log2(pitch / mid)
        lo, hi = np.nanpercentile(semi, [10, 90])
        score = np.nan_to_num(semi) / 3 + (loud - np.median(loud)) / 4
        top = [i for i in np.argsort(-score)[:max(5, len(ws) // 14)] if len(ws[i]["w"]) > 2]
        out |= {"pitch_hz": round(mid), "pitch_range_semitones": round(float(hi - lo), 1),
                "stressed_words": [f"{ws[i]['w'].strip('.,!?')} ({ws[i]['a']:.1f}s)" for i in sorted(top)]}
    return out


# ---------- music and effects ----------

def tempo(P: np.ndarray) -> tuple[float | None, int | None]:
    """Beats per minute and the bar length in steps, or None when nothing repeats."""
    Q = np.log10(P + np.median(P, axis=0) * .3 + 1e-10)     # every band counts the same
    flux = np.maximum(0, np.diff(Q, axis=0)).mean(1)
    flux = flux - np.convolve(flux, np.ones(100) / 100, "same")
    if len(flux) < 800:
        return None, None
    ac = np.fft.irfft(np.abs(np.fft.rfft(flux, 2 * len(flux))) ** 2)[:len(flux)]
    ac = ac / (np.arange(len(flux), 0, -1) * max(flux.var(), 1e-9))
    ac = ac - np.median(ac[50:len(ac) // 2])
    lag = np.arange(1, len(ac))
    beat = 60 / np.where(lag, lag / FR, 1)
    ok = np.where((beat >= 70) & (beat <= 180))[0] + 1
    mult = (1, 2, 3, 4, 6, 8, 12, 16)
    noise = ac[50:len(ac) // 2].std() / np.sqrt(len(mult)) + 1e-9
    comb = lambda k: np.mean([ac[round(k * m) - 1:round(k * m) + 2].mean() for m in mult if k * m + 2 < len(ac) // 2])
    fine = np.arange(ok.min(), ok.max(), .05)
    val = np.array([comb(k) * np.exp(-.5 * (np.log2(60 * FR / k / 115) / .9) ** 2) for k in fine])
    k = float(fine[val.argmax()])
    if comb(k) < 4 * noise:
        return None, None
    near = np.arange(4 * k - 3, 4 * k + 3, .25)       # sharpen on four bars
    long = [np.mean([np.interp(q * m, np.arange(len(ac)), ac) for m in (1, 2, 3, 4) if q * m < len(ac) - 1]) for q in near]
    bar = float(near[int(np.argmax(long))])
    return round(60 * FR / (bar / 4), 1), bar


def effects(B: np.ndarray, V: np.ndarray, hz: np.ndarray, bar: float | None) -> list[dict]:
    """Sounds that are not the voice and that the music does not repeat."""
    n = len(B)
    S = np.apply_along_axis(lambda c: np.convolve(c, np.ones(3) / 3, "same"), 0, B)
    base = np.percentile(S, 20, axis=0)
    usual = np.tile(base, (n, 1))
    if bar:
        wide = np.max([np.roll(S, k, 0) for k in range(-3, 4)], axis=0)      # the beat may land 30 ms off
        copies = []
        for k in (-4, -3, -2, -1, 1, 2, 3, 4):
            at = np.arange(n) + round(k * bar)
            c = np.where(((at >= 0) & (at < n))[:, None], wide[np.clip(at, 0, n - 1)], np.nan)
            copies.append(c)
        usual = np.fmax(np.nan_to_num(np.nanmedian(np.array(copies), axis=0)), usual)
    else:
        slow = np.array([np.median(S[max(0, i - 150):i + 150], axis=0) for i in range(0, n, 25)])
        usual = np.fmax(usual, slow[np.minimum(np.arange(n) // 25, len(slow) - 1)])
    typical = np.median(S, axis=0) * .5 + 1e-10
    usual = np.fmax(1.5 * usual, .25 * V) + typical      # a quarter of the voice leaks into the backing
    over = np.clip(np.log2((S + typical) / usual), 0, 5)
    extra = over * np.sqrt(np.maximum(0, S - usual) / typical)
    s = np.convolve(over.mean(1), np.hanning(7) / np.hanning(7).sum(), "same")
    found: list[dict] = []
    peaks = [i for i in range(1, n - 1) if s[i] >= s[i - 1] and s[i] > s[i + 1] and s[i] > NEED and s[i] == s[max(0, i - 12):i + 13].max()]
    for p in peaks:
        a = b = p
        while a > 0 and s[a - 1] > .2 * s[p] and s[a - 1] <= s[a] * 1.25:
            a -= 1
        while b < n - 1 and s[b + 1] > .2 * s[p] and s[b + 1] <= s[p]:
            b += 1
        band = extra[a:b + 1].sum(0)
        mid = float(np.exp((np.log(hz) * band).sum() / band.sum()))
        half = max(1, (p - a) // 2)
        c0 = extra[a:a + half + 1].sum(0); c1 = extra[max(a, p - half):p + 1].sum(0)
        cen = lambda q: float(np.exp((np.log(hz) * q).sum() / max(q.sum(), 1e-9))) if q.sum() else mid
        rise, long = (p - a) / FR, (b - a) / FR
        low = float(band[hz < 200].sum() / band.sum())
        climbs = cen(c1) > 1.25 * cen(c0)
        half_up = int(np.argmax(s[a:p + 1] >= .5 * s[p])) / FR     # time to get loud
        if rise > .11 and half_up < .06:
            kind = "hit with a long tail"
        elif rise > .6:
            kind = "riser" if climbs else "swell"
        elif rise > .11:
            kind = "whoosh" if long < 1.3 else "swell"
        elif low > .5:
            kind = "low hit"
        elif long < .16:
            kind = "click or pop"
        else:
            kind = "sharp hit" if mid > 500 else "thud"
        new = {"at": round((a if kind in LONG else p) / FR, 2), "kind": kind, "seconds": round(long, 2),
               "peak_at": round(p / FR, 2), "centre_hz": round(mid), "strength": round(float(s[p]), 1), "_b": b, "_s": s[p]}
        if found and a <= found[-1]["_b"] and (kind in LONG) == (found[-1]["kind"] in LONG):
            was = found[-1]                       # two peaks of one sound
            top = new if s[p] > was["_s"] else was
            first = min(was["peak_at"], new["peak_at"])
            sudden = top["seconds"] > .5 and first - was["at"] < .25
            found[-1] = top | {"at": was["at"], "peak_at": first if sudden else top["peak_at"],
                               "kind": "hit with a long tail" if sudden else top["kind"],
                               "seconds": round(max(was["at"] + was["seconds"], new["at"] + new["seconds"]) - was["at"], 2)}
            continue
        found.append(new)
    for f in found:
        del f["_b"], f["_s"]
    return found


def hear(path: Path, start: float, end: float, lang: str | None = None) -> dict:
    x = pcm(path, 44100, 2, start, end)
    if not len(x) or np.abs(x).max() < 1e-4:
        return {"silent": True, "words": [], "lines": [], "effects": []}
    ws, spoken = words(path, start, end, lang)
    v, b = split_voice(x)
    ws = really_said(ws, v, start)
    V, hz = mel(v)
    B, _ = mel(b)
    bpm, bar = tempo(B)
    n = min(len(V), len(B))
    fx = effects(B[:n], V[:n], hz, bar)
    for f in fx:
        f["at"], f["peak_at"] = round(f["at"] + start, 2), round(f["peak_at"] + start, 2)
    talk = np.zeros(n, bool)
    for w in ws:
        talk[int((w["a"] - start) * FR):int((w["b"] - start) * FR)] = True
    pb, pv = B[:n].sum(1), V[:n].sum(1)
    k = round(2 * FR)
    curve = [level(pb[i:i + k]) for i in range(0, n - k // 2, k)]
    ref = float(np.median(curve))
    loud = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(start), "-t", str(end - start), "-i", str(path), "-vn",
                           "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)
    return {"language": spoken, "words": ws, "lines": sentences(ws), "voice": voice_facts(v, ws, start, end),
            "loudness_lufs": float(lufs[-1]) if lufs else None,
            "backing": {"beats_per_minute": bpm,
                        "db_below_voice": round(level(pv[talk]) - level(pb[talk]), 1) if talk.any() else None,
                        "level_every_2s": [round(c - ref) for c in curve]},
            "effects": fx}
