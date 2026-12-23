"""Small YouTube helpers shared by features: Data API calls, video ids, and the yt-dlp command.

    from core.youtube.api import YTDLP, api, iso_dur, video_id
    api("videos", part="snippet,statistics", id=video_id(url))     # 1 quota unit
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import urllib.request

API = "https://www.googleapis.com/youtube/v3/"
YTDLP = [sys.executable, "-m", "yt_dlp", "--quiet", "--no-warnings"]
if os.environ.get("YTDLP_COOKIES_FROM_BROWSER"):   # e.g. "chrome" on your own computer
    YTDLP += ["--cookies-from-browser", os.environ["YTDLP_COOKIES_FROM_BROWSER"]]


def api(path: str, **params) -> dict:
    key = os.environ.get("YOUTUBE_API_KEY")
    if key:
        params["key"] = key
    url = API + path + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def iso_dur(s: str) -> int:
    m = re.match(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", s or "")
    d, h, mi, se = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
    return d * 86400 + h * 3600 + mi * 60 + se


def video_id(raw: str) -> str:
    raw = raw.strip()
    if re.fullmatch(r"[\w-]{11}", raw):
        return raw
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/|live/)([\w-]{11})", raw)
    if not m:
        raise SystemExit(f"not a video url or id: {raw}")
    return m.group(1)
