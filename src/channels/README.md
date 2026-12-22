# Channel profiles

Everything that makes a channel *that* channel lives in one folder here. The rest of the repo is generic.

```
src/channels/<name>/
  channel.toml        id, competitors, default length, narrator voice, report and publish settings
  style_guide.md      promise, Short structure, voice, honesty rules, banned phrases
  title_patterns.md   story patterns, title wording and rules
  video_rules.md      pace, shots, physics, on-screen text, sound
  art/ART_STYLE.md    the look: people, places, light, type, covers
```

## Reusing the pipeline for another channel
1. `cp -r src/channels/past-pages src/channels/<new>`, then edit every file (start with `channel.toml`).
2. Set `PP_CHANNEL=<new>` and a separate `PP_WORKSPACE` in `.env`.
3. New episodes put the channel's name on the boards by themselves. A different look means changing `post.js` and the
   skies in `world.js`, and writing it down in `art/ART_STYLE.md`.

`_templates/` holds upstream's nine channel-type templates, used by the advisory commands.
