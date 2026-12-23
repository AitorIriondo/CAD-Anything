"""Tiny house: camera path and sparse points from the video (structure from motion).

    python examples/tiny-house/reconstruct.py               # -> data/sfm_new.npz, compared with the shipped data/sfm.npz
    python examples/tiny-house/reconstruct.py --overwrite   # -> data/sfm.npz (replaces the shipped solution)
    python examples/tiny-house/reconstruct.py --compare     # only the comparison of data/sfm_new.npz with data/sfm.npz

The video (8.6 s, 2560 x 1440) walks in through the door of a tiny house. A moving camera sees every surface from
several places, so the room's shape comes from the video itself, without assumptions: COLMAP (pycolmap) finds and
matches features between frames, then solves every frame's camera and the 3D points they share. One camera model
for all frames (the same lens); the focal length and one radial distortion term are solved too.
The result has no scale: known sizes set it later (measure.py).

COLMAP is not deterministic, so two runs give slightly different solutions. The numbers in the README come from the
shipped data/sfm.npz, which is kept unless --overwrite is given. Without it the new solution goes to
data/sfm_new.npz, and its statistics and its scale (measure.py, without writing anything) are printed next to the
shipped ones.
"""
import argparse
import contextlib
import io
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
from cadanything import sfm                                         # noqa: E402

VIDEO = HERE / "source" / "tiny-house_video-by-Sururi-Ballidag_Pexels.mp4"
WORK = HERE.parents[1] / "work" / "tiny-house"          # frames and COLMAP files: big, not kept
STEP = 3                                                # every third frame: 86 frames, 0.1 s apart
SCALE = 0.5                                             # features on 1280 x 720 frames (fast); poses are scale-free
SHIPPED = HERE / "data" / "sfm.npz"
NEW = HERE / "data" / "sfm_new.npz"


def stats(path):
    """Frames, points, mean track length, mean reprojection error and focal length of one solution, and its scale
    from measure.py (nothing is written)."""
    import measure
    d = np.load(path, allow_pickle=True)
    with contextlib.redirect_stdout(io.StringIO()):
        m = measure.main(path, write=False)
    return {"frames solved": len(d["frames"]), "3D points": len(d["X"]), "mean track length": float(d["track"].mean()),
            "mean reprojection error (px)": float(d["err"].mean()), "focal length (px, 1280 x 720)": float(d["params"][0]),
            "scale (mm/unit)": m["mm_per_unit"], "counter (mm)": m["counter_height"], "plates (mm)": m["plate_d"],
            "glasses (mm)": m["glass_h"], "hold-out width (mm)": m["width"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--overwrite", action="store_true", help="write data/sfm.npz instead of data/sfm_new.npz")
    ap.add_argument("--compare", action="store_true", help="no new solve: compare data/sfm_new.npz with data/sfm.npz")
    a = ap.parse_args()
    if a.compare:
        return compare()
    out = SHIPPED if a.overwrite else NEW
    img_dir, n, total = sfm.video_frames(VIDEO, WORK / "frames", step=STEP, scale=SCALE)
    print(f"{n} frames of {total}")
    r = sfm.reconstruct(img_dir, WORK, out, camera_model="SIMPLE_RADIAL", max_features=8000,
                        overlap=12, scale=SCALE)
    print(r["summary"])
    print(f"{r['frames']} of {n} frames solved, {r['points']} points, camera {r['model']} "
          f"{[round(v, 4) for v in r['params']]} at {r['size'][0]} x {r['size'][1]}; {r['seconds']:.0f} s")
    print(f"wrote {out.relative_to(HERE)}")
    if not a.overwrite and SHIPPED.exists():
        compare()


def compare():
    old, new = stats(SHIPPED), stats(NEW)
    print("\n| | shipped data/sfm.npz | new data/sfm_new.npz | change |\n|---|---|---|---|")
    for k in old:
        ch = f"{100 * (new[k] / old[k] - 1):+.1f} %" if old[k] else ""
        fmt = (lambda v: f"{v:,.0f}") if isinstance(old[k], int) else (lambda v: f"{v:.2f}")
        print(f"| {k} | {fmt(old[k])} | {fmt(new[k])} | {ch} |")
    print("\nThe README numbers come from the shipped file. To build from the new solution, copy data/sfm_new.npz "
          "over data/sfm.npz, then run measure.py and build.py (git checkout data/sfm.npz brings the shipped one back).")


if __name__ == "__main__":
    main()
