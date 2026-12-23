# /storyboard and /video: the 3D film

The film is code: `scripts/<slug>/site/film.js`, a copy of a finished example that this episode rewrites.
Every step below is `python pp.py film <slug> <step>` and prints 1 to 3 lines.

## /storyboard (gate 5)
1. Read `references/new-film.md`, the channel's `video_rules.md` and `art/ART_STYLE.md`. Read `script.md` with its
   SHOW notes; they are the shot list.
2. Write `shots.md`: one row per shot with line and word, what the viewer sees, camera, on-screen text, sound.
   Name the example scene it reuses, or "new".
3. Build the shots in `film.js`: the `shots` list first, then new scenes, props and physics.
4. `moves` measures every person in every frame against what a real body can do: hands on the bat, wrists, elbows,
   arms, feet, jerks. Fix the pose until it passes, before anyone looks at a picture. `render` runs it again and stops
   on a failure; `--skip-moves` only when the owner says so.
5. `stills` renders the middle of every shot into `storyboard.jpg`. View that ONE sheet, fix what fails
   `qa_checklist.md`, then check only the fixed shots: `stills hook:.2,hook:.8`.
6. `python pp.py stage <slug> storyboard_review`. Deliver `storyboard.jpg` and `shots.md`. Stop.

## /video preview (gate 6)
1. Update the editor page to match the film (the "Editor page" section of `references/new-film.md`).
2. Publish `scripts/<slug>/site/` as a private Claude Artifact with the `sample` and `downloads` capabilities, so the
   owner can play the film and edit scenes, physics and words by prompt. Without artifact tools, give the owner
   `python pp.py film <slug> preview`; the prompt box is off there, the other controls work.
3. `python pp.py stage <slug> preview_review`. Send the link. Stop.
4. The owner's edits come back as JSON from "Copy my edits". Save it to a file and run `edits <file>`. For notes
   in words, change `film.js` and publish again.

## /video (full, gate 7)
1. `render` draws every frame, mixes the sound and writes `videos/<slug>/<slug>-upload.mp4`. A 56 s film takes about
   an hour on 4 CPU cores. It resumes after a stop, and draws everything again after any change in `site/`.
2. `qa` checks length, loudness, black and frozen parts, and writes `qa.jpg`. View that ONE sheet against
   `qa_checklist.md`.
3. `python pp.py stage <slug> video_review`. Deliver the MP4 and say honestly what still falls short. Stop.
