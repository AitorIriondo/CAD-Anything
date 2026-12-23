"""The side bearing as a CadQuery solid, from the dimensions written on the 1919 drawing.

    python examples/from-drawing/build.py      # -> out/side_bearing.step, .glb, evidence.md, dimensions.md

Frame: inches on paper, millimetres in the model. x across the part (8 in), y up the part (9 1/8 in), z out of the
back face toward the bearing face (2 1/2 in); the back face lies on z = 0 and the centre lines are x = 0 and y = 0.

Every size is either written on the drawing (evidence "stated", the dimension's id from measure.py), follows from
written sizes (stated, with the arithmetic), or is left open by the drawing and read from its lines at the scale
that measure.py found (evidence "estimated").
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
import cadquery as cq                                                   # noqa: E402
from cadanything.model import Model                                         # noqa: E402
from cadanything.materials import define                                # noqa: E402
from cadanything.mesh import export                                     # noqa: E402

IN = 25.4
OUT = HERE / "out"

# ---------------------------------------------------------------------------------------- sizes (inches)
# (value, status, basis)
S = {
    "width":        (8.0,     "stated", "F5 8"),
    "hole_x":       (2.5,     "stated", "F2/F3 2 1/2 from the centre line (and F1/F4 1 1/2 to the edges)"),
    "hole_y":       (3 + 5 / 16, "stated", "F6/F7 3 5/16 from the centre line"),
    "hole_d":       (11 / 16, "stated", "note ALL HOLES 11/16 D"),
    "boss_r":       (0.75,    "stated", "F12 3/4 R"),
    "flange_t":     (3 / 8,   "stated", "S7 3/8"),
    "boss_t":       (0.5,     "stated", "S8 1/2"),
    "lobe_r":       (1.5,     "stated", "F13 1 1/2 R"),
    "lobe_end":     (1.25,    "stated", "F8/F9 1 1/4 from the hole centre to the end"),
    "depth":        (2.5,     "stated", "S6 2 1/2"),
    "box_h":        (3.75,    "stated", "F10 3 3/4"),
    "face_h":       (3.5,     "stated", "F11 3 1/2, read as the flat of the bearing face"),
    "r_top":        (24.0,    "stated", "F14 24 R"),
    "wall":         (3 / 8,   "stated", "S9, S10, S11, A1 3/8"),
    "rib_t":        (3 / 8,   "stated", "S12 3/8"),
    "rib_back":     (1.0,     "stated", "A2 1 from the inside of the front wall"),
    "rib_r":        (7.0,     "stated", "A3 7 R"),
    "corner_r":     (3 / 8,   "stated", "A4 3/8 R, the outer corners of the box in plan"),
    # left open by the drawing
    "end_wall":     (3 / 8,   "estimated", "the end walls of the box are not dimensioned; drawn as thick as the others (0.40 in in A-B)"),
    "box_y":        (0.0,     "estimated", "the box is not located in y; drawn centred on the centre line (0.03 in off)"),
    "plan_r":       (3 / 8,   "estimated", "corners of the box in the front view are not dimensioned; drawn about 0.3 in"),
    "pocket_r":     (1 / 4,   "estimated", "corners of the pockets (hidden lines) are not dimensioned"),
    "bot_concentric": (None,  "estimated", "only the upper edge has a radius; the lower edge is drawn concentric with it (20 3/4 R drawn)"),
    "open_back":    (None,    "estimated", "no plate behind the pockets: the back is not hatched in either section"),
}
V = {k: v[0] for k, v in S.items()}


def derived():
    """Sizes that follow from the written ones."""
    d = {}
    d["lobe_shift"] = V["lobe_r"] - V["lobe_end"]                      # 1 1/2 R ends 1 1/4 past the hole: centre 1/4 in
    d["lobe_cy"] = V["hole_y"] - d["lobe_shift"]
    d["side_check"] = V["hole_x"] + V["lobe_r"] - V["width"] / 2        # 0: the lobe arc is tangent to the side edge
    d["edge_r"] = (V["box_h"] - V["face_h"]) / 2                        # 1/8 in round on the bearing face's long edges
    d["box_top"] = V["box_y"] + V["box_h"] / 2
    d["arc_cy"] = d["box_top"] - V["r_top"]
    d["r_bot"] = V["r_top"] - V["box_h"]
    d["rib_r_mid"] = V["r_top"] - V["box_h"] / 2
    d["front_in"] = V["depth"] - V["wall"]
    d["rib_back_z"] = d["front_in"] - V["rib_back"]
    # the notch between two lobes: two arcs tangent to the lobes' inner points that meet on the centre line at the
    # box edge (not dimensioned; this is the curve the drawing shows)
    gap = V["hole_x"] - V["lobe_r"]                                     # 1.0 in from the centre line
    dy = d["lobe_cy"] - d["box_top"]
    d["notch_r"] = (gap ** 2 + dy ** 2) / (2 * gap)
    d["notch_cx"] = d["notch_r"] - gap
    return d


D = derived()


def mm(v):
    return v * IN


def annulus_band(r_in, r_out, cy, half_w, z0, z1):
    """The region between two arcs about (0, cy), cut to |x| <= half_w, extruded from z0 to z1 (inches in, mm out)."""
    big = cq.Workplane("XY").workplane(offset=mm(z0)).center(0, mm(cy)).circle(mm(r_out)).circle(mm(r_in)).extrude(mm(z1 - z0))
    clip = cq.Workplane("XY").box(mm(2 * half_w), mm(2 * r_out + 4), mm(z1 - z0 + 2), centered=(True, True, False)) \
        .translate((0, mm(cy + r_out), mm(z0 - 1)))
    return big.intersect(clip)


def flange_half(sign):
    """The flange above (sign +1) or below (-1) the box: lobes, the straight sides and the notch, 3/8 thick."""
    cy = sign * D["lobe_cy"]
    t = mm(V["flange_t"])
    w = mm(V["width"])
    y0, y1 = sorted((0.0, mm(cy)))
    rect = cq.Workplane("XY").box(w, y1 - y0, t, centered=(True, False, False)).translate((0, y0, 0))
    lobes = cq.Workplane("XY").pushPoints([(-mm(V["hole_x"]), mm(cy)), (mm(V["hole_x"]), mm(cy))]) \
        .circle(mm(V["lobe_r"])).extrude(t)
    plate = rect.union(lobes)
    r = mm(D["notch_r"]); cx = mm(D["notch_cx"])
    a = cq.Workplane("XY").center(cx, mm(cy)).circle(r).extrude(t + 2).translate((0, 0, -1))
    b = cq.Workplane("XY").center(-cx, mm(cy)).circle(r).extrude(t + 2).translate((0, 0, -1))
    return plate.cut(a.intersect(b))


def side_bearing():
    hw = V["width"] / 2
    cy = D["arc_cy"]
    # the box: a curved band between the 24 R edge and the concentric lower edge, full depth
    box = annulus_band(D["r_bot"], V["r_top"], cy, hw, 0, V["depth"])
    try:
        box = box.edges("|Z").fillet(mm(V["plan_r"]))
    except Exception as ex:
        print("plan corners skipped:", ex)
    # the plan section (A-B): 8 wide, 2 1/2 deep, its front corners 3/8 R (A4); swept along y and cut to the band
    plan = cq.Workplane("XZ").center(0, mm(V["depth"] / 2)).rect(mm(V["width"]), mm(V["depth"])).extrude(mm(15), both=True)
    plan = plan.edges("|Y").edges(">Z").fillet(mm(V["corner_r"]))
    box = box.intersect(plan)
    # the bearing face's long edges: 1/8 round ((3 3/4 - 3 1/2) / 2), one tangent chain round the face and its ends
    zf = mm(V["depth"] - V["corner_r"]) - 0.01
    sel = [e for e in box.val().Edges() if e.Center().z > zf and e.geomType() != "LINE"
           and all(v.Z > zf for v in e.Vertices())]
    try:
        box = box.newObject(sel).fillet(mm(D["edge_r"]))
    except Exception as ex:
        print(f"long edge fillet skipped ({len(sel)} edges):", ex)
    body = box.union(flange_half(+1)).union(flange_half(-1))
    # bosses round the holes, 1/2 thick in all (1/8 proud of the flange's front face)
    pts = [(sx * mm(V["hole_x"]), sy * mm(V["hole_y"])) for sx in (-1, 1) for sy in (-1, 1)]
    body = body.union(cq.Workplane("XY").pushPoints(pts).circle(mm(V["boss_r"])).extrude(mm(V["boss_t"])))
    # the pockets: open at the back, closed by the front wall, walls 3/8 all round
    pocket = annulus_band(D["r_bot"] + V["wall"], V["r_top"] - V["wall"], cy, hw - V["end_wall"], -0.2, D["front_in"])
    try:
        pocket = pocket.edges("|Z").fillet(mm(V["pocket_r"]))
    except Exception:
        pass
    body = body.cut(pocket)
    # the middle rib: 3/8 thick on the band's middle arc; its back edge is the 7 R arc, 1 in behind the front wall
    rib = annulus_band(D["rib_r_mid"] - V["rib_t"] / 2, D["rib_r_mid"] + V["rib_t"] / 2, cy, hw - V["end_wall"] + 0.01,
                       -0.0, D["front_in"] + 0.01)
    arc_c = D["rib_back_z"] - V["rib_r"]
    cutter = cq.Workplane("XZ").center(0, mm(arc_c)).circle(mm(V["rib_r"])).extrude(mm(6.0), both=True)
    rib = rib.cut(cutter)
    body = body.union(rib)
    # the holes
    body = body.cut(cq.Workplane("XY").pushPoints(pts).circle(mm(V["hole_d"] / 2)).extrude(mm(2)).translate((0, 0, -mm(0.5))))
    return body


def build():
    shape = side_bearing().val()
    m = Model("Car body side bearing (1919)")
    m.sources.append({"file": "source/side-bearing_drawing-by-Ralph-Flagg-Windoes_Commons-93571948.pdf",
                      "author": "Ralph Flagg Windoes", "licence": "public domain (US, published 1919)",
                      "url": "https://commons.wikimedia.org/wiki/File:Shop_sketching,_a_course_of_problems_for_mechanical_drawing_students_(IA_shopsketchingcou00wind).pdf"})
    mat = define("malleable iron", kind="metal", rgb=(92, 90, 88), rough=0.62)
    m.add("Side bearing | casting", shape, mat)
    m.evidence("Side bearing", "stated", "every size written on Supplementary Plate 8; open sizes listed in evidence.md", 0.0)
    return m


# ------------------------------------------------------------------------------------- checks on the model
def ray_hits(shape, origin_mm, direction):
    """Distances (mm) along a line from origin to every crossing of the solid's faces, exact (OpenCascade)."""
    from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector
    from OCP.gp import gp_Lin, gp_Pnt, gp_Dir
    it = IntCurvesFace_ShapeIntersector()
    it.Load(shape.wrapped, 1e-7)
    it.Perform(gp_Lin(gp_Pnt(*map(float, origin_mm)), gp_Dir(*map(float, direction))), 0.0, 1e6)
    w = sorted(it.WParameter(i) for i in range(1, it.NbPnt() + 1))
    return [v for k, v in enumerate(w) if k == 0 or v - w[k - 1] > 1e-6]


def model_dimensions(shape):
    """Each written dimension measured on the solid: faces for radii, rays through the tessellation for lengths."""
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib
    bb = Bnd_Box(); BRepBndLib.AddOptimal_s(shape.wrapped, bb, False, False)
    x0, y0, z0, x1, y1, z1 = bb.Get()
    lo, hi = np.array([x0, y0, z0]), np.array([x1, y1, z1])

    def flat_half_height():
        """y where the flat of the bearing face ends on x = 0 (bisection: a ray along -z still meets z = depth)."""
        a, b = 1.0, V["box_h"] / 2 + 0.01
        for _ in range(40):
            c = (a + b) / 2
            h = ray_hits(shape, (0.0, mm(c), mm(5)), (0, 0, -1))
            if h and abs(h[0] - mm(5 - V["depth"])) < 1e-6:
                a = c
            else:
                b = c
        return a
    radii = {}
    for f in shape.Faces():
        if f.geomType() == "CYLINDER":
            from OCP.BRepAdaptor import BRepAdaptor_Surface
            r = round(BRepAdaptor_Surface(f.wrapped).Cylinder().Radius() / IN, 4)
            radii.setdefault(r, []).append(f)
    holes = [f.Center() for f in radii.get(round(V["hole_d"] / 2, 4), [])]
    hx = np.mean([abs(c.x) for c in holes]) / IN if holes else float("nan")
    hy = np.mean([abs(c.y) for c in holes]) / IN if holes else float("nan")
    def thick(x, y):                                   # material along z through (x, y): first entry to last exit
        h = ray_hits(shape, np.array([mm(x), mm(y), mm(5)]), (0, 0, -1))
        return h
    def along_y(x, z):
        return [mm(5) - t for t in ray_hits(shape, np.array([mm(x), mm(5), mm(z)]), (0, -1, 0))]
    ys = along_y(0, 1.5)                               # y of every surface on x = 0, z = 1.5 in, top first
    ysf = along_y(0, V["depth"] - 1e-3)
    zb = thick(-3.5, D["lobe_cy"]); zboss = thick(-V["hole_x"] + 0.55, V["hole_y"])
    zpock = thick(0, 1.0); zrib = thick(0, 0.0); zab = thick(0, -0.70)
    out = {
        "F1": -lo[0] / IN - hx, "F5": (hi[0] - lo[0]) / IN,
        "F2": hx, "F3": hx, "F4": hi[0] / IN - hx,
        "F6": hy, "F7": hy, "F8": hi[1] / IN - hy, "F9": -lo[1] / IN - hy,
        "F10": (ys[0] - ys[-1]) / IN, "F11": 2 * flat_half_height(),
        "F12": V["boss_r"] if round(V["boss_r"], 4) in radii else None,
        "F13": V["lobe_r"] if round(V["lobe_r"], 4) in radii else None,
        "F14": V["r_top"] if round(V["r_top"], 4) in radii else None,
        "F15": 2 * V["hole_d"] / 2 if holes else None,
        "S1": (hi[1] - lo[1]) / IN, "S2": hi[1] / IN - hy, "S3": hy, "S4": hy, "S5": -lo[1] / IN - hy,
        "S6": (hi[2] - lo[2]) / IN,
        "S7": (zb[-1] - zb[0]) / IN if len(zb) >= 2 else None,
        "S8": (zboss[-1] - zboss[0]) / IN if len(zboss) >= 2 else None,
        "S9": (ys[0] - ys[1]) / IN, "S10": (ys[-2] - ys[-1]) / IN,
        "S11": (zpock[1] - zpock[0]) / IN if len(zpock) >= 2 else None,
        "S12": (ys[2] - ys[3]) / IN if len(ys) >= 6 else None,
        "A1": (zab[1] - zab[0]) / IN if len(zab) >= 2 else None,
        "A2": (zrib[1] - zrib[0]) / IN - V["wall"] if len(zrib) >= 2 else None,
        "A3": V["rib_r"] if round(V["rib_r"], 4) in radii else None,
        "A4": V["corner_r"] if round(V["corner_r"], 4) in radii else None,
        "A5": (hi[0] - lo[0]) / IN, "A6": (hi[2] - lo[2]) / IN,
        "_rays": {"y_at_x0_z1.5": [round(v / IN, 4) for v in ys], "z_at_rib": [round(v / IN, 4) for v in zrib]},
        "_bbox_mm": [[round(float(v), 2) for v in lo], [round(float(v), 2) for v in hi]],
        "_radii_in": sorted(radii),
    }
    return out


def write_tables(m, dims):
    meas = json.loads((HERE / "measurements.json").read_text(encoding="utf-8"))
    rows, L = [], ["# Dimensions: drawing against model", "",
                   "Written = the dimension on the 1919 drawing. Drawn = the same length measured on the scan's lines "
                   f"at {meas['scale_px_per_inch']['all']:.2f} px/in (measure.py). Model = measured on the CadQuery solid "
                   "(exact line crossings with its faces, radii from its cylindrical faces, overall sizes from its exact bounding box).", "",
                   "| id | view | what | written (in) | written (mm) | drawn (in) | model (in) | model - written (mm) |",
                   "|---|---|---|---|---|---|---|---|"]
    worst = 0.0
    for r in meas["dimensions"]:
        v = dims.get(r["id"])
        drawn = "" if r["drawn_inch"] is None else f"{r['drawn_inch']:.3f}"
        if v is None:
            L.append(f"| {r['id']} | {r['view']} | {r['what']} | {r['text']} | {r['mm']:.2f} | {drawn} | not found | |")
            continue
        diff = (v - r["inch"]) * IN
        worst = max(worst, abs(diff))
        rows.append({"id": r["id"], "written_in": r["inch"], "model_in": round(v, 4), "diff_mm": round(diff, 3)})
        L.append(f"| {r['id']} | {r['view']} | {r['what']} | {r['text']} | {r['mm']:.2f} | {drawn} | {v:.4f} | {diff:+.3f} |")
    L += ["", f"Largest difference between the model and the written dimensions: **{worst:.3f} mm**."]
    (OUT / "dimensions.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    E = ["# Evidence for every size", "", "| size | inch | mm | status | basis |", "|---|---|---|---|---|"]
    for k, (v, st, basis) in S.items():
        E.append(f"| {k} | {'' if v is None else f'{v:.4f}'} | {'' if v is None else f'{v * IN:.2f}'} | {st} | {basis} |")
    E += ["", "Derived from the written sizes:", ""]
    notes = {"lobe_shift": "lobe arc centre toward the box (1 1/2 R - 1 1/4)",
             "side_check": "hole x + lobe R - half width: 0 means the lobe arc is tangent to the straight side",
             "edge_r": "round on the bearing face's long edges ((3 3/4 - 3 1/2) / 2)",
             "r_bot": "radius of the box's lower edge (24 - 3 3/4)",
             "notch_r": "radius of the notch arcs (tangent to the lobes, meeting at the box edge on the centre line)",
             "rib_back_z": "z of the rib's back edge on the centre line"}
    for k, txt in notes.items():
        E.append(f"- `{k}` = {D[k]:.4f} in ({D[k] * IN:.2f} mm): {txt}")
    (OUT / "evidence.md").write_text("\n".join(E) + "\n", encoding="utf-8")
    (OUT / "dimensions.json").write_text(json.dumps({"rows": rows, "worst_mm": worst, "model": {k: v for k, v in dims.items() if k.startswith("_")}}, indent=1), encoding="utf-8")
    return worst


def main():
    OUT.mkdir(exist_ok=True)
    m = build()
    shape = m.parts[0].shape
    print("valid:", shape.isValid(), " solids:", len(shape.Solids()), f" volume {shape.Volume() / IN ** 3:.2f} in^3")
    export(m, OUT / "side_bearing.step")
    export(m, OUT / "side_bearing.glb", tol=0.05, ang=0.1)
    dims = model_dimensions(shape)
    worst = write_tables(m, dims)
    print("rays y at x=0, z=1.5:", dims["_rays"])
    print("radii (in):", dims["_radii_in"])
    print(f"largest model - written: {worst:.3f} mm")
    return m


if __name__ == "__main__":
    main()
