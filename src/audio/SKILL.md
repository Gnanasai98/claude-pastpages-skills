# /audio: voice, word times, music and effects

Runs right after the script is approved. All code, almost no Claude tokens, no paid service. No gate.

1. `python pp.py audio [slug]`. It copies the example film into `scripts/<slug>/site/` (first run only), voices
   each numbered line of `script.md`, finds every word's time, and makes the music and sound effects.
2. If speech plus pauses is more than 10% off the target length, say so and suggest which line to cut.
3. Reply with the length and "next: /storyboard". Stop.

## Voices
- **Default:** Kokoro, free and local. The voice name and speed are in `channel.toml [voice]`; `--voice` and
  `--speed` override them for one run.
- **The owner's own recording:** save it as `scripts/<slug>/audio/voice.mp3` (or `.wav`, `.m4a`) and run the same
  command. It must read the script's lines in order with a short pause after each. Line starts come from the pauses.

Changed any words? Run `/audio` again: shots are tied to lines and words, so the cuts move with the voice.

Outputs: `audio/vo.wav`, `audio/vo_timing.json`, `site/lines.json` (word times), `site/assets/*.mp3`.
