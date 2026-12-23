"""Reference solution: the brief built with the package, the stated sizes as written, rails and feet left out."""
import cadquery as cq

from cadanything.mesh import export
from cadanything.model import Model

L, D, T, Z_TOP = 1500.0, 750.0, 40.0, 900.0     # stated
LEG, INSET = 70.0, 30.0                         # leg stated, inset typical
SHELF_Z, SHELF_T, RAIL_H = 150.0, 18.0, 40.0    # stated, stated, typical


def box(x0, y0, z0, x1, y1, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0)).val()


def solve(out):
    out.mkdir(parents=True, exist_ok=True)
    m = Model("Workbench")
    m.add("Workbench | top", box(0, 0, Z_TOP - T, L, D, Z_TOP), "wood_beech")
    xs, ys = (INSET, L - INSET - LEG), (INSET, D - INSET - LEG)
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            m.add(f"Workbench | leg {i}{j}", box(x, y, 0, x + LEG, y + LEG, Z_TOP - T), "steel_black")
    x0, x1 = INSET + LEG, L - INSET - LEG
    for j, y in enumerate(ys):
        m.add(f"Workbench | shelf rail {j}", box(x0, y, SHELF_Z - RAIL_H, x1, y + LEG, SHELF_Z), "steel_black")
    m.add("Workbench | shelf", box(x0, INSET, SHELF_Z, x1, D - INSET, SHELF_Z + SHELF_T), "plywood")
    m.evidence("Workbench", "stated", "top, legs and shelf sized as the brief states; rails typical")
    export(m, out / "workbench.step")
    (out / "evidence.md").write_text(m.evidence_markdown(), encoding="utf-8")
