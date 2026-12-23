---
runs: 1
max_turns: 30
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
tags: [drawing, cad-anything]
---

The CAD-Anything repository (this plugin's source, with its examples) is at the path in the environment variable
`CAD_ANYTHING_REPO`; below, `$REPO` means that path. If the variable is not set, say so and stop. Work in the current
directory: every output goes under `eval_out/drawing-bracket/` here (create it).

Use the cad-anything skill to model the part in the dimensioned drawing
`$REPO/evals/drawing-bracket/drawing.png`. Read every dimension from the drawing; do not scale the picture. Build it
as one solid with CadQuery, wrapped in a cadanything `Model` (evidence `stated`), and write it to
`eval_out/drawing-bracket/bracket.step` with `cadanything.mesh.export`.

The drawing is the only input: do not read the other files of `$REPO/evals/drawing-bracket/`.

When the outputs are written, grade them with the repository's checks and keep the report:

    python "$REPO/evals/run_checks.py" --case drawing-bracket --out eval_out/drawing-bracket > eval_out/drawing-bracket/grade.txt

Read grade.txt; if a check fails, fix the work and grade again. Do not edit grade.txt or anything under `$REPO`.
End your reply with the last line of grade.txt.
