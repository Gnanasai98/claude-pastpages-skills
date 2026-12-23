# Making a new film from the example

The example in `src/video/engine/site/` is a finished 56 s Short about cricket swing. An episode gets its own copy,
and all edits happen there. Keep the engine parts, replace the topic parts.

| File in `site/` | Keep or replace |
|---|---|
| `post.js`, `render.html` | Keep: film look, frame and audio rendering |
| `film.js` | Keep `timeline`, `F.draw`, `F.text`, `F.audio`; replace `DEFAULT.shots`, `SCENES`, `SH` and `F.cues` |
| `players.js` | Keep the human rig (`Player`, `arm`, `look`, `mood`, `curl`); replace cricket moves and kit |
| `rig.js` | Keep: joints, muscles and cloth folds |
| `grip.js` | Keep: fixes two hands on a bat handle and scores how strained an arm is |
| `swing.js` | Written by `python pp.py film <slug> swing`; never edit by hand |
| `world.js` | Keep skies and light; replace the stadium when the topic is elsewhere |
| `phys.js` | Keep the Rapier setup; replace the ball delivery with this topic's bodies, in metres and kilograms |
| `ball.js`, `air.js` | Topic props: the ball and the airflow. Replace, or reuse for another ball |
| `ui.js`, `index.html` | Keep the player, shots, words, look and MP4 parts; replace the topic controls |
| `brand.js` | Fill in |
| `lines.json`, `assets/*.mp3` | Written by `python pp.py audio`; never edit by hand |

## The project JSON (`DEFAULT`)
- `global`: every number the owner may want to change: speeds, sizes, sky, levels. Shots read from here.
- `gaps`: seconds of silence after each line, one entry per script line. Give payoffs room.
- `shots`: `{ id, scene, line, word }`, both counted from 0. A shot starts on that word and lasts until the next.
  Optional: `nudge` (seconds earlier or later), `slow` (playback speed), `label`, `title` (`|` breaks the line),
  and the camera changes from the editor (`zoom`, `orbit`, `height`, `panX`, `panY`, `blur`).

## A scene (`SH.name`)
`name(u, d, s)` poses everything for `u` seconds into a shot of `d` seconds and returns the camera:

```js
{ p: [x, y, z], a: [x, y, z],   // camera position, look-at point (metres)
  fov: 36, f: 3.2, ap: .02,     // lens angle, focus distance, blur size
  c: [x, y, z], sz: 3,          // centre and size of the area with sharp shadows
  labels: [{ t: 'THE SEAM', at: () => point, dx: 0, dy: -.2, u }] }   // on-screen label with a pointer
```

- A scene depends only on `u`, `d`, the shot and `global`. No `Math.random()` and no state kept between frames:
  frames are drawn in any order by several workers.
- Every new scene needs its name in `SCENES` (the editor and the prompt use it) and its sounds in `F.cues`.
- Objects a scene shows must be hidden again at the start of `setShot`.
- Return `sc: st` and `bg` for the dark studio (see-inside and airflow shots).
- Hands reach with inverse kinematics: give `arm` a target on the prop, then place the prop from `handPoint`.
- Physics runs once per setting and is sampled by time, so slow motion and jumps stay exact.

## Editor page
- `G` and `S` in `ui.js` list the sliders with their limits. Prompt edits are clamped to the same limits.
- The "Where the ball goes" section, `pad()` and `$('stat')` are cricket only. Swap in this topic's main control.
- The prompt text in `$('ask').onclick` explains what the numbers mean. Rewrite that paragraph for the topic.
- In `index.html`, rewrite the placeholder, the loading text and the search description.
- The published page may not fetch `blob:` links. Textures inside GLB files load through `TextureLoader`, as in
  `players.js`.

## New people or moves
People move like real ones: start from a captured clip (`run`, `trot`, `listen`, `explain`, `argue`, `joy`, `pitch` in
`clips.json`), or key the move from published joint measurements, as `bowl` and `drive` do. Note the source in the
factsheet. `stand` plants both feet.

- Run `python pp.py film <slug> moves <shot>` after every new pose. It names the person, the joint, the worst value,
  its limit and the second it happens. The limits are at the top of `src/video/engine/tools/moves.js`.
- `holdBat` closes both hands on the handle and keeps them there. Never pose the hands of a batter one by one. Without
  elbow angles it takes the easiest ones for that moment, which suits a still pose.
- A new swing: change the wanted path `WANT` in `players.js`, then run `swing`. It bends that path as little as it can
  until real arms can follow, and writes `swing.js`.
- One stance to another: blend with `snap` and `mix`, or slerp the hand. Blending direction numbers makes hands flip.
- Set `player.noStumps = true` for a batter who is not standing at the stumps.

`src/video/engine/tools/characters/` rebuilds the three GLB people and `clips.json`. It reads two free downloads, both
placed in its git-ignored `data/` folder: the npm package `ara3d-data@1.4.0` unpacked to `ara3d-data/package/` (only
data files are read; its code is never run) and `UAL1_Standard.glb` from Quaternius' Universal Animation Library.

`retarget.py` writes `clips.json` from scratch, so run `mocap.py <folder>` after it to put the captured clips back. It
reads these takes from Carnegie Mellon's free motion library as `.bvh` files: 09_01, 19_08, 35_20, 79_69, 80_48, 124_13.

## Licences
MakeHuman bodies and clothes CC0 · Quaternius motion CC0 · CMU motion capture (mocap.cs.cmu.edu), free to use · three.js MIT · Rapier Apache-2.0 · mediabunny MPL-2.0 ·
Anton and Inter fonts OFL · Kokoro voice model Apache-2.0. Music and effects are generated by `src/audio/sound.py`.
