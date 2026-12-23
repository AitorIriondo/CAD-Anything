---
runs: 1
max_turns: 40
timeout_seconds: 1800
allowed_tools: [Read, Glob, Grep, Skill, Bash, Write, Edit]
tags: [text, cad-anything]
---

The CAD-Anything repository (this plugin's source, with its examples) is at the path in the environment variable
`CAD_ANYTHING_REPO`; below, `$REPO` means that path. If the variable is not set, say so and stop. Work in the current
directory: every output goes under `eval_out/text-workbench/` here (create it).

Use the cad-anything skill to make CAD of this workbench from its description alone.

> A shop workbench. The top is a beech slab 1500 mm long, 750 mm deep and 40 mm thick, and its upper surface is
> 900 mm above the floor. Four square steel legs, 70 x 70 mm, stand under the corners of the top. A lower shelf of
> 18 mm plywood rests on rails between the legs; the underside of the shelf is 150 mm above the floor. Add whatever
> else a workbench like this usually has, at typical sizes.

Model it with the package (a cadanything `Model`, parts labelled `"Workbench | <part>"`, x along the length, y along
the depth, z up, the floor at z = 0). Tag each object's evidence honestly: what the text states is `stated`, what you
add from usual practice is `typical`, what you choose freely is `guessed`.

Write into `eval_out/text-workbench/`:

1. `workbench.step` written with `cadanything.mesh.export`;
2. `evidence.md` written from `Model.evidence_markdown()`.

The parts must not penetrate each other and nothing may float (`cadanything.check.check`).

When the outputs are written, grade them with the repository's checks and keep the report:

    python "$REPO/evals/run_checks.py" --case text-workbench --out eval_out/text-workbench > eval_out/text-workbench/grade.txt

Read grade.txt; if a check fails, fix the work and grade again. Do not edit grade.txt or anything under `$REPO`.
End your reply with the last line of grade.txt.
