# /shorts and /repurpose: plan clips from a long video

For long videos the owner already has. The 3D Shorts this repo makes start at `/pick`, not here. Read
`src/core/references/upstream-map.md` first, then only the reference the command names. Nothing here uploads anything.

| Command | Follow | Writes |
|---|---|---|
| `/shorts [video or topic]` | `references/shorts.md` + `references/shorts-playbook.md` | `$PP_WORKSPACE/growth/<date>-shorts-<name>.md` |
| `/repurpose [video]` | `references/repurpose.md` + `references/repurposing-guide.md` | `$PP_WORKSPACE/growth/<date>-repurpose-<name>.md` |

- Get the transcript with `python pp.py yt transcript <video>`; plan cuts by its timestamps.
- An idea worth a full 3D Short goes to the owner as a title for `/pick`.
- Cross-platform posting is the owner's job, never automatic.
- Send the path and a 3-line summary. Stop.
