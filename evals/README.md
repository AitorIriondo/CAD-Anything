# Evals

One task per source type, graded only by checks the package already has: sizes measured on the STEP's mesh, hold-out
checks of the known-size scale, `cadanything.check.check` (penetrations, floating objects), the evidence table, and
the SfM solution's own statistics. No grader judges a picture or a text.

| case | source | input | passes when |
|---|---|---|---|
| `photo-living-room` | photo | `examples/living-room/source/*.jpg` | `measurements.json` exists; camera height within ±5 % of the shipped example's (1403 mm); every hold-out check reads **passes**; `check()` on the STEP: 0 penetrations, 0 floating |
| `text-workbench` | text | a new brief (in the prompt) | `workbench.step` exists; on its mesh the top is 1500 × 750 × 40 mm with its upper face at z 900, four legs 70 × 70 mm, an 18 mm shelf with its underside at z 150, each within 1 mm; `evidence.md` marks the workbench `stated`; `check()`: 0 penetrations, 0 floating |
| `drawing-bracket` | drawing | `drawing-bracket/drawing.png` (synthetic, made by `make_drawing.py`) | `bracket.step` is one solid; 120 × 80 × 10, 4 × Ø9 holes at 100 × 60, Ø30 bore, 4 × R8 corners, pattern centred, each within 0.5 mm (outer sizes on the mesh, radii and hole axes from the B-rep) |
| `video-tiny-house` | video | `examples/tiny-house/source/*.mp4` | `sfm.npz`: ≥ 90 % of the 86 frames solved, ≥ 3000 points, mean reprojection error ≤ 1.5 px, no jump in the camera path (largest step ≤ 6 × median). **Skipped** when pycolmap is not installed |

The drawing case uses a synthetic drawing made by `make_drawing.py`. Every size on it is known exactly, so the check
can grade a run to 0.5 mm. `examples/from-drawing` (the 1919 side-bearing drawing from Wikimedia Commons) now has a
build script and 33 tabled dimensions, and it could become a second drawing case with the same kind of `check.py`. It
is not one yet, since a grade on the scan needs a reading tolerance for each of those dimensions, and that work is
not part of this suite.

## Two ways to run

### 1. The deterministic checks (any machine, CI)

```
python evals/run_checks.py --reference                   # build each case's reference solution and grade it
python evals/run_checks.py --reference --case text-workbench
python evals/run_checks.py --case drawing-bracket --out eval_out/drawing-bracket   # grade a run's outputs
```

Each case folder holds `check.py` (the grade) and `reference.py` (a solution with the package, which proves the
checks are right and the task can be done). Exit code 1 when a graded case fails; a skip does not fail. The
temporary folders of the reference solutions are removed afterwards, unless `--keep` is given. Expected, measured on
2026-12-23 (Windows laptop, Python 3.12, pycolmap 4.2.1):

| case | result |
|---|---|
| photo-living-room | PASS (1403 mm, 2 hold-outs pass, 0 / 0); it rebuilds the living room |
| text-workbench | PASS |
| drawing-bracket | PASS |
| video-tiny-house | PASS (86 / 86 frames, 6228 points, 0.75 px, largest step 4.0 × median); SKIP without pycolmap |

All four took 4 min 24 s, of which the structure from motion of the video case took 178 s. COLMAP is not
deterministic, so the number of points changes from run to run. Three eval runs on 2026-12-23 gave 6985, 6265 and
6228 points. The photo case checks the living room's STEP with the skip pattern of the example before 2026-12-23,
`^(Room|Floor|Kitchen)`, which also leaves out the floor lamp. The example now checks the floor lamp and finds its
base 13 mm deep in a plant pot, so the eval keeps the old pattern until that overlap is resolved.

Wrong outputs fail: a top 1.5 mm too high, a shelf 10 mm too high, a workbench tagged `typical`, Ø9.8 holes and a
61 mm pitch were each caught. CI (`.github/workflows/test.yml`, job `package`) runs `--reference` on every push; the
video case reports a skip there, since CI installs no pycolmap.

### 2. As Claude Code plugin evals (`claude plugin eval`)

Each case folder is also a case of the `claude plugin eval` format: `prompt.md` (YAML front matter plus the user
prompt) and `graders/*.md`. The graders are:

- `checks-pass.md`: `type: regex`, `target: files`, pattern `EVAL PASS <case>` (`EVAL (PASS|SKIP)` for the video).
  The prompt has the run grade its own outputs with `run_checks.py` into `eval_out/<case>/grade.txt`, so the line
  comes from the repository's checks, never from the model.
- `output-exists.md`: `type: file_exists` on the main output.
- `used-skill.md`: `type: tool_used`, `tool: Skill` (a plugin-fired indicator under the default with/without
  ablation, not part of the score).

Run from the repository root, with the repository's path in `CAD_ANYTHING_REPO` (the runs start in an empty working
folder, so the prompts read their inputs through it):

```
export CAD_ANYTHING_REPO="$PWD"
claude plugin eval . --allow-tools Bash Write Edit --runs 1            # all four, with and without the plugin
claude plugin eval . --case drawing-bracket --allow-tools Bash Write Edit --ablation none
```

Where the format comes from, and what is not confirmed: the format was read from `claude plugin eval --help` and
`claude plugin eval init --bare` of Claude Code 2.1.357, and the grader keys from the CLI's own validation messages
(regex: `pattern`, `flags`, `match` = contains | not_contains | count:N, `target` = files | last_message;
file_exists: `path`, `exists`; tool_used: `tool`; prompt keys: `runs`, `max_turns`, `timeout_seconds`,
`allowed_tools`, `tags`, ...). The CLI loads and plans all four cases without advisories. No case has been run end
to end, for three reasons seen on 2026-12-23:

1. On Windows the CLI refuses every run that grants a shell ("this machine cannot confine it"); these cases need Bash
   for Python. Run them on Linux or macOS with the sandbox backend installed.
2. The CLI refuses a plugin folder that holds a hard link, and a virtual environment made by `uv` inside the
   repository is full of them (`.venv/Lib/site-packages/...`). Keep the venv outside the repository, or create it with
   `UV_LINK_MODE=copy`.
3. Whether a run sees `CAD_ANYTHING_REPO` from the shell that started `claude plugin eval` is not confirmed. The
   `scaffold_script` of a `case.yaml` (run with `--scaffold`) would stage the inputs instead; it did not run in two
   probes with the key at the top level and under `execution`, so its place in the schema is not confirmed either.

Outputs of the CLI go to `evals/results/` (ignored by `evals/.gitignore`).
