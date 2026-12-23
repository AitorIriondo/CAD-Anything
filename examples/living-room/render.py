"""Living room: renders and checks of the model.

    python examples/living-room/render.py [--quick] [--hero] [--samples 256]

out/match.png        Blender render from the photo's solved camera (the same view)
out/compare.jpg      photo | render, side by side
out/overlay.jpg      the model's edges drawn over the photo (one colour per object)
out/edges.txt        edge agreement: how far the model's edges lie from edges in the photo, per object
out/hero_*.png       views the photo never had (only with --hero)
"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import build as B                                                     # noqa: E402
from cadanything.camera import Camera                                 # noqa: E402
from cadanything.overlay import overlay, side_by_side, edge_agreement, px_text  # noqa: E402
from cadanything.render_blender import render, Light                  # noqa: E402

PHOTO = HERE / "source" / B.MEAS["photo"]
OUT = HERE / "out"


GAIN = 0.5650     # light level, calibrated with overlay.exposure_offset on matt patches (see calibrate())
PATCHES = [(1000, 1500, 1200, 1700), (3400, 4300, 3500, 4400), (2000, 300, 2300, 500), (500, 6700, 1500, 7000),
           (1900, 5200, 2100, 5400), (3870, 5300, 3950, 5500), (2820, 4300, 2900, 4400)]   # wall, wall, wall, floor, pouf, side table, vase


def lights(m, gain=None):
    """Light read from the photo: soft daylight from the right, a little in front (the plants' shadows fall left on the
    wall), the floor lamp's bowl washing the wall above it, the table lamp glowing; warm ambient light."""
    g = GAIN if gain is None else gain
    L = [Light.area((5200, 3600, 3400), 1300, 11000, target_mm=(0, 7600, 900), rgb=(255, 252, 247), size_y_mm=2400),
            Light.area((-2600, 1500, 4800), 3000, 450, target_mm=(0, 7000, 1000), rgb=(250, 250, 252)),
            Light.area((0, -2000, 5000), 4000, 400, target_mm=(0, 6000, 0), rgb=(252, 250, 248)),
            Light.point((B.MEAS["floor_lamp"]["stem_x"], B.MEAS["floor_lamp"]["y"], B.MEAS["floor_lamp"]["dome_up"]["z"][1] + 40), 15, 200,
                        rgb=(255, 214, 160))]
    for l in L:
        l.energy *= g
    return L


def calibrate(m, rounds=3):
    """Quick 1/8-size renders; each round moves the light level by the median stop difference on the matt patches."""
    from cadanything.overlay import exposure_offset
    global GAIN
    c = B.CAM
    cam = Camera.look(c.pos, 0.0, B.C["pitch_deg"], c.f / 8, round(c.w / 8), round(c.h / 8))
    for i in range(rounds):
        r = render(m, OUT / "calib.png", camera=cam, lights=lights(m), world=(0.98, 0.98, 1.0, 0.08 * GAIN / 0.125), samples=24,
                   studio=False, view_transform="Standard", look=None, log=lambda *_: None)
        st, per = exposure_offset(str(PHOTO), str(r), PATCHES)
        print(f"round {i}: gain {GAIN:.4f} -> off by {st:+.2f} stops (patches {[round(x, 2) for x in per]})")
        GAIN *= 2 ** st
    print(f"calibrated gain {GAIN:.4f}: set GAIN in render.py")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="1/8 size, few samples")
    ap.add_argument("--final", action="store_true", help="half size (2250 x 4000)")
    ap.add_argument("--hero", action="store_true")
    ap.add_argument("--hero-only", action="store_true")
    ap.add_argument("--samples", type=int, default=192)
    ap.add_argument("--no-blender", action="store_true")
    ap.add_argument("--exposure", type=float, default=0.0, help="stops (fit with overlay.exposure_offset)")
    ap.add_argument("--calibrate", action="store_true", help="fit the light level on matt patches with quick renders")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    t = time.time()
    m = B.build()
    if a.calibrate:
        calibrate(m)
        return
    k = 0.125 if a.quick else (0.5 if a.final else 0.25)
    if a.hero_only:
        a.no_blender, a.hero = True, True
    c = B.CAM
    cam = Camera.look(c.pos, 0.0, B.C["pitch_deg"], c.f * k, round(c.w * k), round(c.h * k))
    rep = edge_agreement(m, B.CAM, PHOTO, scale=0.25) if not a.hero_only else None
    lines = [] if rep is None else [f"edge agreement at 1/4 size: median {rep['median_px']:.1f} px (full-resolution pixels), "
             f"{100 * rep['within']:.0f} % of model edge pixels within {rep['tol_px']:.0f} px of a photo edge",
             f"per object (median px, share within {rep['tol_px']:.0f} px, edge pixels):"]
    if rep:
        lines += [f"  {o:28s} {px_text(d, rep['cap_px'], 6)}  {100 * w:5.0f} %  {n:6d}" for o, (d, w, n) in rep["objects"].items()]
        (OUT / "edges.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines[:2]))
        overlay(m, B.CAM, PHOTO, OUT / "overlay.jpg", scale=0.25, thick=2)
    if not a.no_blender:
        r = render(m, OUT / "match.png", camera=cam, lights=lights(m), world=(0.98, 0.98, 1.0, 0.08 * GAIN / 0.125), samples=24 if a.quick else a.samples,
                   studio=False, view_transform="Standard", look=None, exposure=a.exposure)
        if r:
            side_by_side(str(PHOTO), str(r), OUT / "compare.jpg", height=1600, labels=("photo (Spacejoy, Unsplash)", "CAD model, rendered from the solved camera"))
            from PIL import Image as _I
            _I.open(r).convert("RGB").save(OUT / "match.jpg", quality=90)
    if a.hero:
        for name, cfg in {"hero_right": {"location_mm": (2900, 3900, 1650), "target_mm": (-150, 7300, 650), "lens": 26},
                          "hero_left": {"location_mm": (-2900, 4300, 1300), "target_mm": (400, 7300, 700), "lens": 26},
                          "hero_top": {"location_mm": (0, 3400, 5200), "target_mm": (0, 6900, 300), "lens": 26}}.items():
            r = render(m, OUT / f"{name}.png", camera=cfg, lights=lights(m), world=(0.98, 0.98, 1.0, 0.08 * GAIN / 0.125), size=(1600, 1100),
                       samples=a.samples, studio=False, view_transform="Standard", look=None)
            if r:
                from PIL import Image as _I
                _I.open(r).convert("RGB").save(OUT / f"{name}.jpg", quality=90)
    print(f"done in {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
