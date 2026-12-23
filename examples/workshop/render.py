"""Workshop: renders and checks of the model.

    python examples/workshop/render.py [--quick] [--final] [--hero] [--calibrate] [--samples 192]

out/match.png        Blender render from the photo's solved camera (the same view)
out/compare.jpg      photo | render, side by side
out/overlay.jpg      the model's edges drawn over the photo (one colour per object)
out/edges.txt        edge agreement: how far the model's edges lie from edges in the photo, per object
out/hero_*.png       views the photo never had (only with --hero)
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

GAIN = 0.3692        # light level, calibrated with overlay.exposure_offset on matt patches (see calibrate())
PATCHES = [(500, 60, 900, 250), (4250, 600, 4450, 1000), (1500, 2620, 1900, 2850), (450, 1700, 600, 1820),
           (1000, 2380, 1150, 2500)]       # concrete above the left board, right wall, drawer front, left board, bench top


def lights(m, gain=None):
    """The room is lit by its own bulbs: the string of lights over the boards (sockets above, so most light goes down
    and out: an area light under each bulb facing down plus a weaker point light), the lamp under the receiver
    shining onto the bench, and a weak warm fill from the room behind the camera."""
    g = GAIN if gain is None else gain
    warm = B.PAL.light_rgb() if B.PAL is not None else (255, 210, 160)     # the cast measured on the grey surfaces
    L = []
    for p in m.parts:
        if p.label.startswith("String lights | bulb"):
            bb = p.shape.BoundingBox()
            c = ((bb.xmin + bb.xmax) / 2, bb.ymin - 30, (bb.zmin + bb.zmax) / 2)
            L.append(Light.point(c, 8, 30, rgb=warm))
            L.append(Light.area((c[0], c[1], bb.zmin - 5), 60, 22, target_mm=(c[0], c[1] - 300, c[2] - 1000), rgb=warm))
    rec = [p for p in m.parts if p.label == "Receiver | shelf"]
    if rec:
        bb = rec[0].shape.BoundingBox()
        L.append(Light.area(((bb.xmin + bb.xmax) / 2 + 300, bb.ymin - 60, bb.zmin - 40), 120, 30,
                            target_mm=((bb.xmin + bb.xmax) / 2 + 300, bb.ymin - 500, 900), rgb=(255, 214, 160)))
    L.append(Light.area((0, 800, 2300), 2000, 170, target_mm=(-200, 4200, 700), rgb=(255, 222, 180)))
    for l in L:
        l.energy *= g
    return L


def cam_at(k):
    c = B.CAM
    h, p, r = c.angles()
    return Camera.look(c.pos, h, p, c.f * k, round(c.w * k), round(c.h * k), r)


def calibrate(m, rounds=3):
    from cadanything.overlay import exposure_offset
    global GAIN
    for i in range(rounds):
        r = render(m, OUT / "calib.png", camera=cam_at(0.125), lights=lights(m), world=(1.0, 0.85, 0.7, 0.02 * GAIN), samples=24,
                   studio=False, view_transform="Standard", look=None, log=lambda *_: None)
        st, per = exposure_offset(str(PHOTO), str(r), PATCHES)
        print(f"round {i}: gain {GAIN:.4f} -> off by {st:+.2f} stops (patches {[round(x, 2) for x in per]})")
        GAIN *= 2 ** st
    print(f"calibrated gain {GAIN:.4f}: set GAIN in render.py")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="1/8 size, few samples")
    ap.add_argument("--final", action="store_true", help="half size")
    ap.add_argument("--hero", action="store_true")
    ap.add_argument("--hero-only", action="store_true")
    ap.add_argument("--samples", type=int, default=192)
    ap.add_argument("--no-blender", action="store_true")
    ap.add_argument("--exposure", type=float, default=0.0)
    ap.add_argument("--calibrate", action="store_true")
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
    world = (1.0, 0.85, 0.7, 0.02 * GAIN)
    if not a.hero_only:
        rep = edge_agreement(m, B.CAM, PHOTO, scale=0.25)
        lines = [f"edge agreement at 1/4 size: median {rep['median_px']:.1f} px (full-resolution pixels), "
                 f"{100 * rep['within']:.0f} % of model edge pixels within {rep['tol_px']:.0f} px of a photo edge",
                 f"per object (median px, share within {rep['tol_px']:.0f} px, edge pixels):"]
        from cadanything.model import Model
        sub = Model("no room"); sub.parts = [p for p in m.parts if p.object != "Room"]
        r2 = edge_agreement(sub, B.CAM, PHOTO, scale=0.25)
        lines.insert(1, f"without the room shell (walls, floor, ceiling; their corners are hardly seen): median {r2['median_px']:.1f} px, "
                        f"{100 * r2['within']:.0f} % within {r2['tol_px']:.0f} px")
        lines += [f"  {o:34s} {px_text(d, rep['cap_px'], 6)}  {100 * w:5.0f} %  {n:6d}" for o, (d, w, n) in rep["objects"].items()]
        (OUT / "edges.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print("\n".join(lines[:2]))
        overlay(m, B.CAM, PHOTO, OUT / "overlay.jpg", scale=0.3, thick=2)
    if not a.no_blender:
        r = render(m, OUT / "match.png", camera=cam_at(k), lights=lights(m), world=world, samples=24 if a.quick else a.samples,
                   studio=False, view_transform="Standard", look=None, exposure=a.exposure)
        if r:
            side_by_side(str(PHOTO), str(r), OUT / "compare.jpg", height=1400,
                         labels=("photo (camera-obscura, Unsplash)", "CAD model, rendered from the solved camera"))
            from PIL import Image as _I
            _I.open(r).convert("RGB").save(OUT / "match.jpg", quality=90)
    if a.hero:
        views = {"hero_left": {"location_mm": (-1250, 2900, 1500), "target_mm": (200, 4500, 1300), "lens": 24},
                 "hero_right": {"location_mm": (850, 3000, 1700), "target_mm": (-600, 4500, 1300), "lens": 24},
                 "hero_bench": {"location_mm": (-400, 3300, 1250), "target_mm": (-300, 4400, 1150), "lens": 28}}
        for name, cfg in views.items():
            r = render(m, OUT / f"{name}.png", camera=cfg, lights=lights(m), world=world, size=(1600, 1100),
                       samples=a.samples, studio=False, view_transform="Standard", look=None)
            if r:
                from PIL import Image as _I
                _I.open(r).convert("RGB").save(OUT / f"{name}.jpg", quality=90)
    print(f"done in {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
