---
runs: 1
max_turns: 60
timeout_seconds: 2400
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
tags: [photo, cad-anything]
---

The CAD-Anything repository (this plugin's source, with its examples) is at the path in the environment variable
`CAD_ANYTHING_REPO`; below, `$REPO` means that path. If the variable is not set, say so and stop. Work in the current
directory: every output goes under `eval_out/photo-living-room/` here (create it).

Use the cad-anything skill to turn the photo
`$REPO/examples/living-room/source/living-room_photo-by-Spacejoy_Unsplash-IH7wPsjwomc.jpg` into CAD.

Measure the scene from the photo itself: the camera (focal length in px, height in mm) and every object, scaled by
objects of known size, with at least one known size kept out of the fit as a hold-out check.

Write into `eval_out/photo-living-room/`:

1. `measurements.json` with `camera.height_mm` and `camera.f_px`, and the scale report of
   `cadanything.knownsize.ScaleResult.markdown()` under the key `scale_H` (and `scale_f` for the focal length, if
   you scale it from known sizes too).
2. `living-room.step`: the whole scene written with `cadanything.mesh.export`, parts labelled `"Object | part"`,
   the room's walls under `Room` and the floor under `Floor`.

The scene must pass `cadanything.check.check`: no penetrations and nothing floating. Measure; do not copy the files
of `$REPO/examples/living-room/`.

When the outputs are written, grade them with the repository's checks and keep the report:

    python "$REPO/evals/run_checks.py" --case photo-living-room --out eval_out/photo-living-room > eval_out/photo-living-room/grade.txt

Read grade.txt; if a check fails, fix the work and grade again. Do not edit grade.txt or anything under `$REPO`.
End your reply with the last line of grade.txt.
