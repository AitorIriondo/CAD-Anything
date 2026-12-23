"""Build the C4 wheel assemblies and the interior, check every part, and render a studio still of each.

    python examples/parking-lot/c4_parts_check.py     # -> out/parts_wheel.jpg, out/parts_interior.jpg
"""
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import c4_interior as CI                                              # noqa: E402
import c4_wheels as CW                                                # noqa: E402
from cadanything.model import Model                                   # noqa: E402
from cadanything.render_blender import render                         # noqa: E402

OUT = HERE / "out"


def report(name, parts):
    bad = [lb for lb, s, m in parts if not (s.val() if hasattr(s, "val") else s).isValid()]
    lo = np.min([[b.xmin, b.ymin, b.zmin] for b in [(s.val() if hasattr(s, "val") else s).BoundingBox() for _, s, _ in parts]], 0)
    hi = np.max([[b.xmax, b.ymax, b.zmax] for b in [(s.val() if hasattr(s, "val") else s).BoundingBox() for _, s, _ in parts]], 0)
    print(f"{name}: {len(parts)} parts, invalid {bad or 'none'}, extents x {lo[0]:.0f}..{hi[0]:.0f}, y {lo[1]:.0f}..{hi[1]:.0f}, "
          f"z {lo[2]:.0f}..{hi[2]:.0f} mm")
    return bad


def main():
    OUT.mkdir(exist_ok=True)
    t = time.time()
    wheels = {}
    for front in (True, False):
        for side in (1, -1):
            t0 = time.time()
            wheels[(front, side)] = CW.wheel_assembly(side=side, front=front)
            print(f"wheel {'front' if front else 'rear'} {'left' if side > 0 else 'right'}: {time.time() - t0:.1f} s")
    bad = report("front left wheel", wheels[(True, 1)]) + report("rear left wheel", wheels[(False, 1)])
    print("tyre diameter 205/55 R16:", round(CW.tyre_diameter("205/55 R16"), 1), "mm")
    t0 = time.time()
    inter = CI.interior()
    print(f"interior built in {time.time() - t0:.1f} s")
    bad += report("interior", inter)

    m = Model("C4 front left wheel")
    m.extend("Wheel", wheels[(True, 1)])
    render(m, OUT / "parts_wheel.png", camera={"az": 60, "el": 14, "lens": 70, "margin": 1.05}, size=(1400, 1100), samples=160,
           studio=True, view_transform="AgX", look="Medium High Contrast")
    m2 = Model("C4 interior")
    m2.extend("Interior", [p for p in inter if not (p[0] == "roof lining" or p[0].endswith("right"))])   # opened for the view
    render(m2, OUT / "parts_interior.png", camera={"location_mm": (700, -2300, 2300), "target_mm": (1300, 200, 750), "lens": 24},
           size=(1600, 1000), samples=160, studio=True, view_transform="AgX", look="Medium High Contrast")
    from PIL import Image
    for n in ("parts_wheel", "parts_interior"):
        Image.open(OUT / f"{n}.png").convert("RGB").save(OUT / f"{n}.jpg", quality=90)
    print(f"all done in {time.time() - t:.0f} s; invalid parts: {bad or 'none'}")


if __name__ == "__main__":
    main()
