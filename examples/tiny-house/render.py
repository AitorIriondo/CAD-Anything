"""Tiny house: renders from the video's own cameras, side by side with the frames, and new viewpoints.

    python examples/tiny-house/render.py [--calibrate] [--quick] [--hero] [--no-blender]

out/compare.jpg   three frames of the video (left) and the model rendered from the same solved cameras (right)
out/overlay.jpg   the model's edges over frame 129; out/edges.txt the edge agreement on three frames
out/hero_*.jpg    views the video never had
"""
import argparse
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import build as B                                                     # noqa: E402
from cadanything.overlay import overlay, edge_agreement, exposure_offset  # noqa: E402
from cadanything.render_blender import render, Light                  # noqa: E402

OUT = HERE / "out"
VIEWS = (66, 129, 201)
GAIN = 0.0180     # calibrated on three matt patches of frame 129 (see calibrate())
PATCHES = {129: [(74, 150, 186, 245), (1100, 520, 1160, 600), (650, 560, 740, 605)]}   # planks, sage door, peninsula top


def lights(gain=None):
    g = GAIN if gain is None else gain
    L = [Light.point((1855, 330, 1450), 40, 120, rgb=(255, 205, 150)),                     # inside the floor lamp's shade
         Light.point((2652, 1140, 2520), 35, 120, rgb=(255, 214, 170)),                    # the pendant
         Light.area((B.L_END + 900, 1200, 1350), 1400, 500, target_mm=(2500, 1200, 900), rgb=(246, 248, 255)),   # the hall's light through the end window
         Light.area((3150, B.W_IN + 900, 1400), 900, 300, target_mm=(3150, 1200, 900), rgb=(246, 248, 255)),
         Light.area((-400, 900, 2100), 1600, 2600, target_mm=(1400, 2000, 1200), rgb=(255, 244, 228))]          # the hall's light through the door behind the camera
    for l in L:
        l.energy *= g
    return L


def cam(frame, k=1.0):
    c = B.cam_of(frame)
    from cadanything.camera import Camera
    return Camera(c.pos, c.R, c.f * k, round(c.w * k), round(c.h * k), c.cx * k, c.cy * k)


def calibrate(m, rounds=3):
    global GAIN
    for i in range(rounds):
        r = render(m, OUT / "calib.png", camera=cam(129, 0.5), lights=lights(), world=(1, 0.97, 0.92, 0.25 * GAIN), samples=32,
                   studio=False, view_transform="Standard", look=None, log=lambda *_: None)
        st, per = exposure_offset(str(B.FRAMES / "f0129.jpg"), str(r), PATCHES[129])
        print(f"round {i}: gain {GAIN:.4f} -> off by {st:+.2f} stops (patches {[round(x, 2) for x in per]})")
        GAIN *= 2 ** st
    print(f"calibrated gain {GAIN:.4f}: set GAIN in render.py")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true"); ap.add_argument("--hero", action="store_true")
    ap.add_argument("--calibrate", action="store_true"); ap.add_argument("--samples", type=int, default=160)
    ap.add_argument("--no-blender", action="store_true", help="only the edge score and the overlay")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    t = time.time()
    m = B.build()
    if a.calibrate:
        calibrate(m); return
    world = (1, 0.97, 0.92, 0.25 * GAIN)
    lines = []
    for fr in VIEWS:
        rep = edge_agreement(m, B.cam_of(fr), B.FRAMES / f"f{fr:04d}.jpg", scale=1.0)
        lines.append(f"frame {fr}: median {rep['median_px']:.1f} px, {100 * rep['within']:.0f} % within {rep['tol_px']:.0f} px "
                     f"(1280 x 720 frames)")
    (OUT / "edges.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    overlay(m, B.cam_of(129), B.FRAMES / "f0129.jpg", OUT / "overlay.jpg", scale=1.0, thick=2)
    if a.no_blender:
        print(f"done in {time.time() - t:.0f} s")
        return
    rows = []
    for fr in VIEWS:
        r = render(m, OUT / f"match_{fr}.png", camera=cam(fr), lights=lights(), world=world, samples=24 if a.quick else a.samples,
                   studio=False, view_transform="Standard", look=None)
        if r:
            ph = cv2.imread(str(B.FRAMES / f"f{fr:04d}.jpg")); rd = cv2.resize(cv2.imread(str(r)), (ph.shape[1], ph.shape[0]))
            rows.append(np.hstack([ph, np.full((ph.shape[0], 8, 3), 255, np.uint8), rd]))
    if rows:
        sheet = np.vstack([np.vstack([r_, np.full((8, r_.shape[1], 3), 255, np.uint8)]) for r_ in rows])
        cv2.imwrite(str(OUT / "compare.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
    if a.hero:
        views = {"hero_kitchen": {"location_mm": (600, 400, 1500), "target_mm": (3300, 1600, 1100), "lens": 22},
                 "hero_back": {"location_mm": (3300, 900, 1550), "target_mm": (700, 1500, 900), "lens": 20},
                 "hero_table": {"location_mm": (2100, 300, 1250), "target_mm": (1100, 1900, 900), "lens": 26}}
        for name, cfg in views.items():
            r = render(m, OUT / f"{name}.png", camera=cfg, lights=lights(), world=world, size=(1600, 1000), samples=a.samples,
                       studio=False, view_transform="Standard", look=None)
            if r:
                cv2.imwrite(str(OUT / f"{name}.jpg"), cv2.imread(str(r)), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(f"done in {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
