"""A turntable GIF of the side bearing (examples/from-drawing), rendered in Blender's studio look.

    python tools/readme/turntable.py [--frames 60] [--size 720 540] [--samples 24]   # -> docs/media/bearing_turntable.gif

The solid is the drawing example's own build (examples/from-drawing/build.py). The camera stays put and the part
turns once about the vertical through its centre, so the studio light and backdrop stay still. It uses the package's
write_bundle (with tracks) and its Blender scene script, as render_animation does, but keeps the studio look.
"""
import argparse
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from common import EX, MEDIA, WORK, gif_from_frames, load  # noqa: E402

sys.path.insert(0, str(EX / "from-drawing"))
from cadanything.render_blender import SCRIPT, find_blender, write_bundle  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=60)
    ap.add_argument("--size", type=int, nargs=2, default=(720, 540))
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--fps", type=int, default=15)
    a = ap.parse_args()
    import build as B
    m = B.build()
    lo, hi = m.bbox()
    c = (np.asarray(lo) + np.asarray(hi)) / 2
    tracks = {}
    for p in m.parts:
        mats = []
        for f in range(a.frames):
            th = 2 * math.pi * f / a.frames
            R = np.eye(4)
            R[:2, :2] = [[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]]
            T, Ti = np.eye(4), np.eye(4)
            T[:2, 3], Ti[:2, 3] = c[:2], -c[:2]
            mats.append((T @ R @ Ti).tolist())
        tracks[p.label] = mats
    folder = Path(tempfile.mkdtemp(prefix="cadany_turn_"))
    frames_dir = WORK / "turntable_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for f in frames_dir.glob("f_*.png"):
        f.unlink()
    write_bundle(m, folder, camera={"az": -38, "el": 30, "lens": 85, "margin": 1.2}, size=tuple(a.size),
                 samples=a.samples, studio=True, view_transform="AgX", tol=0.05, ang=0.12, tracks=tracks, fps=a.fps)
    exe = find_blender()
    if not exe:
        sys.exit("Blender not found: set BLENDER to its executable")
    r = subprocess.run([exe, "-b", "--factory-startup", "-noaudio", "-P", str(SCRIPT), "--", str(folder / "scene.json"),
                        str(frames_dir / "f_")], capture_output=True, text=True, timeout=3600)
    for l in r.stdout.splitlines():
        if l.startswith("[cad-anything]"):
            print(l)
    pngs = sorted(frames_dir.glob("f_*.png"))
    if r.returncode != 0 or not pngs:
        sys.exit("Blender failed:\n" + "\n".join((r.stdout + r.stderr).splitlines()[-25:]))
    out = gif_from_frames([load(p) for p in pngs], MEDIA / "bearing_turntable.gif", fps=a.fps, max_mb=3.5)
    shutil.rmtree(folder, ignore_errors=True)
    print("wrote", out, f"{out.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
