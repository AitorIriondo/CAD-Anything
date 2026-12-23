"""Run the deterministic checks of the eval cases.

    python evals/run_checks.py --case text-workbench --out eval_out/text-workbench   # grade one run's output
    python evals/run_checks.py --reference                                         # grade the reference solutions
    python evals/run_checks.py --reference --case drawing-bracket                  # one case

--reference builds (or reads) each case's reference solution into a temporary folder and grades it: it proves the
checks themselves are right and that the package can solve the task. Exit code 1 when a graded case fails; skipped
cases (an optional dependency missing) do not fail. The temporary folders are removed afterwards unless --keep
is given.
"""
import argparse
import importlib.util
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CASES = ["photo-living-room", "text-workbench", "drawing-bracket", "video-tiny-house"]


def load(case, name):
    f = HERE / case / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"{case}_{name}".replace("-", "_"), f)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", action="append", choices=CASES)
    ap.add_argument("--out", help="the folder a run wrote its outputs to (with one --case)")
    ap.add_argument("--reference", action="store_true", help="grade the reference solutions")
    ap.add_argument("--keep", action="store_true", help="keep the temporary folders of the reference solutions")
    a = ap.parse_args()
    cases = a.case or CASES
    if a.out and len(cases) != 1:
        ap.error("--out needs exactly one --case")
    failed = 0
    for case in cases:
        chk = load(case, "check")
        if a.reference:
            ref = load(case, "reference")
            out = Path(tempfile.mkdtemp(prefix=f"cadany_eval_{case}_"))
            ref.solve(out)
        else:
            out = Path(a.out or Path("eval_out") / case)
        v = chk.grade(out)
        print(v.report(), flush=True)
        if a.reference:
            if a.keep:
                print(f"  kept {out}")
            else:
                shutil.rmtree(out, ignore_errors=True)
        failed += (not v.passed and v.skipped is None)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
