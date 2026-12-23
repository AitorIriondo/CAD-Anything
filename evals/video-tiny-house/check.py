"""Grade a video run: structure from motion on the tiny-house frames (cadanything.sfm). Skipped when pycolmap is not
installed. The camera path and points are scale-free, so the checks are about completeness and consistency: the
share of frames solved, the number of points and their reprojection error, and a camera path without jumps."""
import importlib.util

import numpy as np

from common import Verdict

N_FRAMES = 86                 # every third frame of the 8.6 s video (examples/tiny-house/reconstruct.py)
MIN_SOLVED, MIN_POINTS, MAX_ERR_PX, MAX_JUMP = 0.9, 3000, 1.5, 6.0


def grade(out):
    v = Verdict("video-tiny-house")
    if importlib.util.find_spec("pycolmap") is None:
        return v.skip("pycolmap is not installed (pip install 'cad-anything[video]')")
    f = out / "sfm.npz"
    if not v.check("sfm.npz exists", f.exists(), str(f)):
        return v
    d = np.load(f, allow_pickle=False)
    n = len(d["frames"])
    v.check(f"at least {MIN_SOLVED:.0%} of {N_FRAMES} frames solved", n >= MIN_SOLVED * N_FRAMES, f"{n}")
    v.check(f"at least {MIN_POINTS} points", len(d["X"]) >= MIN_POINTS, f"{len(d['X'])}")
    err = float(np.mean(d["err"])) if len(d["err"]) else float("inf")
    v.check(f"mean reprojection error <= {MAX_ERR_PX} px", err <= MAX_ERR_PX, f"{err:.2f} px")
    C = -np.einsum("nji,nj->ni", d["R"], d["t"])              # camera centres, R world-to-camera
    C = C[np.argsort(d["frames"])]
    step = np.linalg.norm(np.diff(C, axis=0), axis=1)
    med = float(np.median(step)) if len(step) else 0.0
    jump = float(step.max() / med) if med > 0 else float("inf")
    v.check(f"camera path without jumps (largest step <= {MAX_JUMP:g} x median)", jump <= MAX_JUMP, f"{jump:.1f} x")
    return v
