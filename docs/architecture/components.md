# Components

## The channel profile

The active channel is chosen by `PP_CHANNEL` (default `past-pages`). What each file in a profile holds
and how to add a channel: `src/channels/README.md`. Rule: [STRUCT-04].

## The film engine

`src/video/engine/site/` is a finished film in plain JavaScript modules: three.js draws it, Rapier runs the physics,
and `mediabunny` makes an MP4 inside the browser. Each episode gets its own copy (`src/core/site.py`), so a topic can
change anything without touching the engine. `index.html` is the editor page. `render.html` is what headless Chrome
opens through `tools/shoot.js`: it draws any moment by time, so several workers share the frames and a stopped render
resumes. Shots start on script words, so a new voice moves the cuts by itself.

## External services

| Service | Used by | Credential |
|---|---|---|
| YouTube Data API | research, compare, publish | `YOUTUBE_API_KEY`, quota tracked in `src/core/youtube/quota_tracker.py` |
| YouTube OAuth | publish (private upload), analytics | `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` |
| Whisper, Spleeter models | reverse | none; download once, then run offline |
| Kokoro voice model | audio | none; downloads once, then runs offline |

Making a film calls no paid service. Keys: [SAFE-02]. Quota and paid calls: [SAFE-03].
