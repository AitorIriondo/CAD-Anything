---
runs: 1
max_turns: 30
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
tags: [video, cad-anything]
---

The CAD-Anything repository (this plugin's source, with its examples) is at the path in the environment variable
`CAD_ANYTHING_REPO`; below, `$REPO` means that path. If the variable is not set, say so and stop. Work in the current
directory: every output goes under `eval_out/video-tiny-house/` here (create it).

Use the cad-anything skill to recover the camera path and a sparse point cloud from the video
`$REPO/examples/tiny-house/source/tiny-house_video-by-Sururi-Ballidag_Pexels.mp4` (structure from motion).

Take every third frame at half size (86 frames) and solve them with one shared camera, using the package's video path
(`cadanything.sfm`). Write the result to `eval_out/video-tiny-house/sfm.npz`, and keep the frames and COLMAP files
under `eval_out/video-tiny-house/` too.

If pycolmap is not installed, say so, and still run the grading step below: the checks then report a skip.

When the outputs are written, grade them with the repository's checks and keep the report:

    python "$REPO/evals/run_checks.py" --case video-tiny-house --out eval_out/video-tiny-house > eval_out/video-tiny-house/grade.txt

Read grade.txt; if a check fails, fix the work and grade again. Do not edit grade.txt or anything under `$REPO`.
End your reply with the last line of grade.txt.
