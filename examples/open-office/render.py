"""Open office: renders and checks of the model.

    python examples/open-office/render.py [--quick] [--final] [--hero] [--hero-only] [--calibrate] [--samples 160]

out/match.png, out/compare.jpg   Blender render from the solved camera, and photo | render
out/overlay.jpg, out/edges.txt   the model's edges over the photo; how far they lie from the photo's edges
out/hero_*.jpg                   views the photo never had (with --hero)
"""
import argparse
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

PHOTO = B.PHOTO
OUT = HERE / "out"
GAIN = 0.3514        # light level, calibrated with overlay.exposure_offset on matt patches (see calibrate())
PATCHES = [(3400, 1550, 3600, 1700), (6300, 1650, 6500, 1800), (3000, 4200, 3400, 4500), (5200, 2800, 5400, 2880),
           (3080, 2500, 3250, 2900)]       # two white walls, the floor, a desk top, the big column


def lights(m, gain=None):
    """Daylight through the back windows (an area light behind each), the LED pendants (an area light under each,
    facing down) and a soft fill from the room behind the camera."""
    g = GAIN if gain is None else gain
    L = []
    for p in m.parts:
        if not (p.label.endswith("| diffuser") or p.label.endswith("| glass")):
            continue
        bb = p.shape.BoundingBox()
        if p.label.endswith("| diffuser"):
            cx, cy = (bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2
            L.append(Light.area((cx, cy, bb.zmin - 3), max(bb.xlen, bb.ylen, 200), 60 * max(bb.xlen, 400) / 1000,
                                target_mm=(cx, cy, 0), rgb=(255, 244, 228), size_y_mm=min(bb.xlen, bb.ylen, 300) or 80))
        elif p.label.endswith("| glass"):
            cx, cz = (bb.xmin + bb.xmax) / 2, (bb.zmin + bb.zmax) / 2
            L.append(Light.area((cx, bb.ymin - 20, cz), bb.xlen, 900 * bb.xlen * bb.zlen / 1e6, target_mm=(cx, 0, 900),
                                rgb=(232, 240, 255), size_y_mm=bb.zlen))
    L.append(Light.area((0, -1500, 2600), 5000, 900, target_mm=(1500, 6000, 600), rgb=(255, 246, 236)))
    for l in L:
        l.energy *= g
    return L


def cam_at(k):
    c = B.CAM
    return Camera(c.pos, c.R, c.f * k, round(c.w * k), round(c.h * k), cx=c.cx * k, cy=c.cy * k)


WORLD = (0.95, 0.97, 1.0, 0.25)


def calibrate(m, rounds=3):
    from cadanything.overlay import exposure_offset
    global GAIN
    for i in range(rounds):
        r = render(m, OUT / "calib.png", camera=cam_at(0.1), lights=lights(m), world=WORLD[:3] + (WORLD[3] * GAIN,), samples=24,
                   studio=False, view_transform="Standard", look=None, log=lambda *_: None)
        st, per = exposure_offset(str(PHOTO), str(r), PATCHES)
        print(f"round {i}: gain {GAIN:.4f} -> off by {st:+.2f} stops (patches {[round(x, 2) for x in per]})")
        GAIN *= 2 ** st
    print(f"calibrated gain {GAIN:.4f}: set GAIN in render.py")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true"); ap.add_argument("--final", action="store_true")
    ap.add_argument("--hero", action="store_true"); ap.add_argument("--hero-only", action="store_true")
    ap.add_argument("--samples", type=int, default=160); ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--no-blender", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    t = time.time()
    m = B.build()
    if a.calibrate:
        calibrate(m); return
    k = 0.1 if a.quick else (0.5 if a.final else 0.25)
    world = WORLD[:3] + (WORLD[3] * GAIN,)
    if not a.hero_only:
        rep = edge_agreement(m, B.CAM, PHOTO, scale=0.25)
        from cadanything.model import Model
        sub = Model("no room"); sub.parts = [p for p in m.parts if not p.object.startswith(("Room", "Ceiling"))]
        r2 = edge_agreement(sub, B.CAM, PHOTO, scale=0.25)
        lines = [f"edge agreement at 1/4 size: median {rep['median_px']:.1f} px (full-resolution pixels), "
                 f"{100 * rep['within']:.0f} % of model edge pixels within {rep['tol_px']:.0f} px of a photo edge",
                 f"without the room shell and the ceiling: median {r2['median_px']:.1f} px, {100 * r2['within']:.0f} % within {r2['tol_px']:.0f} px",
                 "per object (median px, share within 8 px, edge pixels):"]
        lines += [f"  {o:30s} {px_text(d, rep['cap_px'], 6)}  {100 * w:5.0f} %  {n:6d}" for o, (d, w, n) in rep["objects"].items()]
        (OUT / "edges.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines[:2]))
        overlay(m, B.CAM, PHOTO, OUT / "overlay.jpg", scale=0.25, thick=2)
    if not (a.no_blender or a.hero_only):
        r = render(m, OUT / "match.png", camera=cam_at(k), lights=lights(m), world=world, samples=24 if a.quick else a.samples,
                   studio=False, view_transform="Standard", look=None)
        if r:
            side_by_side(str(PHOTO), str(r), OUT / "compare.jpg", height=1300,
                         labels=("photo (tiago-ib-machado, Unsplash)", "CAD model, rendered from the solved camera"))
            from PIL import Image as _I
            _I.open(r).convert("RGB").save(OUT / "match.jpg", quality=90)
    if a.hero or a.hero_only:
        views = {"hero_aisle": {"location_mm": (-1500, 1500, 1700), "target_mm": (3500, 7000, 900), "lens": 24},
                 "hero_pod": {"location_mm": (7200, 2200, 2100), "target_mm": (3500, 4600, 700), "lens": 24},
                 "hero_top": {"location_mm": (2500, -800, 3500), "target_mm": (2500, 6000, 300), "lens": 22}}
        for name, cfg in views.items():
            r = render(m, OUT / f"{name}.png", camera=cfg, lights=lights(m), world=world, size=(1600, 1000),
                       samples=a.samples, studio=False, view_transform="Standard", look=None)
            if r:
                from PIL import Image as _I
                _I.open(r).convert("RGB").save(OUT / f"{name}.jpg", quality=90)
    print(f"done in {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
