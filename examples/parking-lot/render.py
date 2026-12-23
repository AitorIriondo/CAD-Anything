"""Parking lot: renders of the model built from the brief.

    python examples/parking-lot/render.py [--quick] [--samples 128]

out/hero_overview.jpg   the whole lot from above the south-west corner
out/hero_car.jpg        the car in bay 3, from the aisle, low
out/hero_aisle.jpg      along the aisle from the west
out/hero_side.jpg       the car's side, from the empty bays
out/hero_rear.jpg       the car's rear three-quarter, from the verge
out/hero_rear34.jpg     the car's rear three-quarter, low
out/hero_studio.jpg, out/hero_studio_rear.jpg   the car alone in a studio, front and rear three-quarters
There is no photo to match, so there is no overlay or edge score here: the checks are the brief table (out/brief.md)
and the consistency check (out/check.txt).
"""
import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import build as B                                                     # noqa: E402
from cadanything.render_blender import render, Light                  # noqa: E402
import cadanything.render_blender as _RB                              # noqa: E402
import cadanything.mesh as _MESH                                       # noqa: E402

# The renderer meshes every part bigger than 1.5 m at 0.08 mm; in this scene that includes the asphalt, the kerbs, the
# hedge, the building and the car's body and glass, and the scene takes hours to mesh. 0.35 mm and 0.12 rad are
# plenty at 1600 px (the body keeps its true normals, so it still shades smoothly).
_tri, _vn = _MESH.triangles, getattr(_MESH, "vertex_normals", None)
_RB.triangles = lambda s, t, a: _tri(s, max(t, 0.35), max(a, 0.12))
if _vn is not None:
    _MESH.vertex_normals = lambda s, t, a: _vn(s, max(t, 0.35), max(a, 0.12))

OUT = HERE / "out"
SUN = (36, 215)                     # elevation, azimuth (deg): a mid-morning sun from the south-west (guessed)
X_CAR = B.BAY_X[B.CAR_BAY - 1]
VIEWS = {
    "hero_overview": {"location_mm": (-7000, -17500, 10500), "target_mm": (8300, 0, 0), "lens": 32},
    "hero_car": {"location_mm": (X_CAR + 3300, -2600, 620), "target_mm": (X_CAR - 120, 2050, 760), "lens": 42},
    "hero_aisle": {"location_mm": (-5200, -3300, 1650), "target_mm": (9500, 1800, 700), "lens": 30},
    "hero_side": {"location_mm": (X_CAR + 5600, 2430, 820), "target_mm": (X_CAR, 2430, 700), "lens": 38},
    "hero_rear34": {"location_mm": (X_CAR - 3300, 5560, 820), "target_mm": (X_CAR + 200, 3200, 760), "lens": 26},
    "hero_rear": {"location_mm": (X_CAR - 2700, 5600, 2250), "target_mm": (X_CAR + 100, 3300, 650), "lens": 26},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--samples", type=int, default=192)
    ap.add_argument("--only", default=None)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    t = time.time()
    m = B.build()
    world = {"kind": "sky", "sun_elevation_deg": SUN[0], "sun_rotation_deg": SUN[1], "strength": 0.28}
    lights = [Light.sun(SUN, 2.6, rgb=(255, 244, 228), angle_deg=3.0)]                     # a soft sun
    floor = {"size_mm": 80000, "z_mm": -5, "centre_mm": (8000, 0), "material": "grass"}
    size = (800, 550) if a.quick else (1600, 1100)
    for name, cfg in VIEWS.items():
        if a.only and a.only != name:
            continue
        r = render(m, OUT / f"{name}.png", camera=cfg, lights=lights, world=world, size=size, floor=floor,
                   samples=24 if a.quick else a.samples, studio=False, view_transform="AgX", look="Medium High Contrast",
                   exposure=-0.4)
        if r:
            from PIL import Image
            Image.open(r).convert("RGB").save(OUT / f"{name}.jpg", quality=90)
    studio_views = {"hero_studio": {"az": -38, "el": 9, "lens": 70, "margin": 1.12},
                    "hero_studio_rear": {"az": -142, "el": 10, "lens": 70, "margin": 1.12}}
    for name, cam in studio_views.items():                  # the car alone, on a dark studio backdrop
        if a.only and a.only != name:
            continue
        from cadanything.model import Model
        car = Model("Car")
        parts, info = B.CAR_PARTS[0] if B.CAR_PARTS else B.car_parts()
        for lb, s_, mat in parts:
            car.add(f"Car | {lb}", s_, mat)
        r = render(car, OUT / f"{name}.png", camera=cam, studio=True,
                   world=(0.02, 0.022, 0.026, 0.35), size=size, samples=24 if a.quick else a.samples, view_transform="AgX",
                   look="Medium High Contrast")
        if r:
            from PIL import Image
            Image.open(r).convert("RGB").save(OUT / f"{name}.jpg", quality=90)
    print(f"done in {time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
