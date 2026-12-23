# Contributing to CAD-Anything

Contributions are welcome: new examples, new sources, better measuring, fixes and accuracy reports. This page says how
to set up, what must pass, and the rules every example follows.

## Set up

Python 3.11 or 3.12, the versions CI tests (CadQuery wheels lag behind the newest Python).

```bash
git clone https://github.com/AitorIriondo/CAD-Anything
cd CAD-Anything
python -m venv .venv            # or: uv venv --python 3.12 .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[all]"         # or: uv pip install -e ".[all]"
cadanything-doctor              # what is installed, what is optional, what is missing
```

The extras are `render` (videos through imageio-ffmpeg), `video` (structure from motion with pycolmap), `pdf`
(PDF sources through pypdfium2) and `all`, which holds the other three.
Blender (for renders) and SAM 3 (for outlines from text prompts) are installed separately; `cadanything-doctor`
says how. Neither is needed for the tests.

When `claude plugin eval` is used, keep the virtual environment outside the repository, or create it with
`UV_LINK_MODE=copy`: the CLI refuses a plugin folder full of hard links.

## Check your change

```bash
python -m unittest discover tests -v          # unit tests, no GPU, no Blender
python evals/run_checks.py --reference        # one eval case per source type, graded by the package's checks
cadanything-doctor --quick
```

CI runs the same on every push. A change to an example should also re-run that example's scripts (`measure.py`,
`build.py`, then the render and drawing scripts) and keep its check clean: no penetrations, no floating parts.

## Rules for examples and sources

- **Credit every author in the file name** of the source (`<object>_photo-by-<author>_<site>-<id>.jpg`), and add a
  row to `CREDITS.md` with the licence and a link. Use only sources whose licence allows publishing.
- **No logos, badges or lettering** of brands in models or renders. A product may be named descriptively in a README.
- **No people** in models. Leave them out, and leave out any source that shows a recognisable person unless its
  licence and the person's consent allow it.
- **No private photos**: nothing from employers, partners or clients, and nothing you would not publish yourself.
- **Every number in a README comes from a script** of that example (or a file it writes). Do not round by hand or
  copy a number from an earlier run. State what was guessed and what is not right yet.
- **Evidence on every part**: measured, stated, estimated, typical or guessed, with the reason.

## Pull requests

Keep one topic per pull request, describe what changed and how it was checked, and attach before and after pictures
for visible changes. The pull request template lists the checks.
