"""Check the model against the 1919 drawing it was built from, and draw it again.

    python examples/from-drawing/verify.py     # after measure.py and build.py

1. Overlay: the model's outlines (hidden-line removal of the solid, for the side view and section A-B of the solid
   cut where the drawing cuts it) are projected onto the scan, at the one scale measure.py found and placed by one
   datum per view: the hole pattern's centre (front), the back face and the hole centre lines (side), the back face
   and the end walls' middle (section A-B). Nothing is fitted to the lines that are then scored.
2. Deviation per feature: for every 1 px step along the model's outlines, the distance to the middle of the nearest
   drawn line of the scan; median and 90th percentile per feature, in inches and mm. A line the drawing does not show (or shows
   dashed) scores its distance to the next line, so the numbers are an upper bound.
3. Redraw: an A3 sheet at 1:2 in the original's views and arrangement (third angle: front, right side view cut on
   the centre plane, section A-B below), dimensioned once each (the original repeats the hole spacing in the side view).
4. Side by side: each original view next to the same view of the redraw, at the same size.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATE = "2026-12-23"                      # title-block date of the drawings (SOURCE_DATE_EPOCH wins when set)
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import cadquery as cq                                                   # noqa: E402
from cadanything import gadrawing as GD                                 # noqa: E402
from cadanything.gadrawing import DrawingSet, project_lines, section_polygons    # noqa: E402

IN = 25.4
OUT = HERE / "out"
AB = -0.70          # section A-B, inches from the centre line (the scan's cutting line, measured in measure.py)

# our views, in the gadrawing convention (direction toward the viewer, paper-right direction); paper up = dir x right
GD.VIEW_DIRS.update({
    "bearing_front": ((0, 0, 1), (1, 0, 0)),       # looking at the bearing face: x right, y up
    "bearing_right": ((1, 0, 0), (0, 0, -1)),      # right side view: the bearing face to the left, y up
    "bearing_below": ((0, -1, 0), (1, 0, 0)),      # seen from below: x right, the bearing face (z) up
})


def fine_project_lines(shape, view_dir, xdir, hidden=False, exact=False, deflection=0.6):
    """gadrawing.project_lines with the curves sampled every 0.3 degrees of turn and 0.002 mm of chord error, so a
    large arc (the 24 in box edge) prints as a smooth curve, not as visible straight pieces."""
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.GCPnts import GCPnts_TangentialDeflection
    from OCP.BRepLib import BRepLib
    from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
    proj = HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*view_dir), gp_Dir(*xdir)))
    algo = HLRBRep_Algo(); algo.Add(shape.wrapped); algo.Projector(proj); algo.Update(); algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    groups = {"visible": [h.VCompound(), h.Rg1LineVCompound()], "outline": [h.OutLineVCompound()],
              "hidden": ([h.HCompound(), h.OutLineHCompound()] if hidden else [])}
    out = {k: [] for k in groups}
    for kind, comps in groups.items():
        for c in comps:
            if c is None or c.IsNull():
                continue
            BRepLib.BuildCurves3d_s(c, 1e-6)
            for e in cq.Shape(c).Edges():
                try:
                    cur = e._geomAdaptor()
                    pts = GCPnts_TangentialDeflection(cur, cur.FirstParameter(), cur.LastParameter(), np.radians(0.3), 0.002)
                    if pts.NbPoints() > 1:
                        out[kind].append(np.array([(pts.Value(i + 1).X(), pts.Value(i + 1).Y()) for i in range(pts.NbPoints())]))
                except Exception:
                    continue
    return out


GD.project_lines = fine_project_lines                  # the views of the redraw use it too
project_lines = fine_project_lines


def iso128(sheet):
    """Line types and widths of ISO 128 on everything drawn so far: 0.5 mm continuous for visible edges, 0.25 mm
    dashed (12d dash, 3d gap) for hidden edges, 0.25 mm long-dash dot chains for centre lines, 0.25 mm for
    dimension, extension and leader lines; all black."""
    PT = GD.PT
    for ln in sheet.ax.lines:
        w = ln.get_linewidth() / PT
        dashed = ln.get_linestyle() not in ("-", "solid")
        col = matplotlib_colors_hex(ln.get_color())
        if dashed and col == "#666666":                          # hidden edges
            ln.set_color("black"); ln.set_linewidth(0.25 * PT); ln.set_dashes([12, 3])
        elif dashed:                                             # centre lines
            ln.set_linewidth(0.25 * PT); ln.set_dashes([24, 3, 0.5, 3])
        elif abs(w - 0.375) < 0.02 or abs(w - 0.5) < 0.02:       # visible edges and outlines: one thick width
            ln.set_linewidth(0.5 * PT)
        elif w < 0.3:                                            # dimension, extension and leader lines
            ln.set_linewidth(0.25 * PT)


def matplotlib_colors_hex(c):
    from matplotlib.colors import to_hex
    return to_hex(c)


def load():
    import build as B
    m = B.build()
    return B, m.parts[0].shape


def half(shape, axis, keep_above, at_mm):
    big = 2000.0
    lo = [-big, -big, -big]; size = [2 * big] * 3
    k = "xyz".index(axis)
    if keep_above:
        lo[k] = at_mm
    size[k] = big
    if not keep_above:
        lo[k] = at_mm - big
    return shape.intersect(cq.Solid.makeBox(*size, cq.Vector(*lo)))


def views(shape):
    """Per view: (shape to project, toward-viewer dir, paper-right dir, hidden?) and the cut polygons."""
    side_half = half(shape, "x", False, 0.0)               # the part with x <= 0, seen from +x
    ab_half = half(shape, "y", True, AB * IN)              # the part above the cut, seen from below
    return {
        "front": (shape, (0, 0, 1), (1, 0, 0), True, []),
        "side": (side_half, (1, 0, 0), (0, 0, -1), False,
                 section_polygons(shape, "x", 0.0, (0, 0, -1), (0, 1, 0))),
        "section": (ab_half, (0, -1, 0), (1, 0, 0), False,
                    section_polygons(shape, "y", AB * IN, (1, 0, 0), (0, 0, 1))),
    }


# ------------------------------------------------------------------------------------------------ overlay
def thin(mask):
    """Zhang-Suen thinning of a 0/1 mask: the one-pixel middle of every drawn line."""
    img = np.pad(mask.astype(np.uint8), 1)
    while True:
        changed = False
        for step in (0, 1):
            P = [np.roll(np.roll(img, -dy, 0), -dx, 1) for dy, dx in
                 ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))]
            B = sum(P)
            A = sum(((P[k] == 0) & (P[(k + 1) % 8] == 1)).astype(np.uint8) for k in range(8))
            if step == 0:
                c = (P[0] * P[2] * P[4] == 0) & (P[2] * P[4] * P[6] == 0)
            else:
                c = (P[0] * P[2] * P[6] == 0) & (P[0] * P[4] * P[6] == 0)
            rm = (img == 1) & (B >= 2) & (B <= 6) & (A == 1) & c
            if rm.any():
                img[rm] = 0; changed = True
        if not changed:
            return img[1:-1, 1:-1]


def mapping(meas):
    s = meas["scale_px_per_inch"]["all"]
    L = {k: v[0] for k, v in meas["lines_px"].items()}
    cx, cy = meas["hole_pattern_centre_px"]
    side_y0 = (L["side.hole_up"] + L["side.hole_lo"]) / 2
    sec_x0 = (L["sec.left"] + L["sec.right"]) / 2
    return s, {   # model paper coords (u, w) in mm -> scan px
        "front": lambda u, w: (cx + u / IN * s, cy - w / IN * s),
        "side": lambda u, w: (L["side.back"] + u / IN * s, side_y0 - w / IN * s),
        "section": lambda u, w: (sec_x0 + u / IN * s, L["sec.back"] - w / IN * s),
    }


def resample(pl, step):
    pl = np.asarray(pl, float)
    seg = np.linalg.norm(np.diff(pl, axis=0), axis=1)
    t = np.r_[0, np.cumsum(seg)]
    if t[-1] < 1e-9:
        return pl[:1]
    n = max(2, int(t[-1] / step) + 1)
    tt = np.linspace(0, t[-1], n)
    return np.c_[np.interp(tt, t, pl[:, 0]), np.interp(tt, t, pl[:, 1])]


def feature_front(u, w, hidden):
    x, y = u / IN, w / IN
    if hidden:
        return "pockets and rib (hidden lines)"
    for hx in (-2.5, 2.5):
        for hy in (-3.3125, 3.3125):
            r = np.hypot(x - hx, y - hy)
            if r < 0.5:
                return "holes (11/16 D)"
            if r < 1.0:
                return "bosses (3/4 R)"
    if abs(y) > 2.0 and abs(x) < 1.15:
        return "notches between the lobes"
    if abs(x) > 3.85 and abs(y) < 3.2:
        return "straight sides (8 wide)"
    if abs(y) > 2.6:
        return "lobe arcs (1 1/2 R)"
    return "box edges (24 R) and bearing face"


def feature_side(u, w):
    z, y = -u / IN, w / IN
    if z < 0.06:
        return "back face"
    if z > 2.42:
        return "bearing face"
    if abs(y) > 2.05:
        return "flange and bosses"
    return "box walls and rib (cut)"


def feature_section(u, w):
    x, z = u / IN, w / IN
    if z > 2.42 or abs(x) > 3.9:
        return "outer walls (8 x 2 1/2)"
    if abs(x) < 3.7 and 0.2 < z < 2.05:
        return "rib's back edge (7 R)"
    if z > 2.0 or abs(x) > 3.5:
        return "inside of the walls"
    return "flange beyond the cut"


def overlay(shape, meas):
    import cv2
    s, M = mapping(meas)
    plate = cv2.imread(str(HERE / "data" / meas["image"]))
    G = cv2.cvtColor(plate, cv2.COLOR_BGR2GRAY)
    dark = (G < 120).astype(np.uint8)
    centre = thin(dark)                                         # score against the middle of each drawn line
    dist = cv2.distanceTransform(1 - centre, cv2.DIST_L2, 5)
    V = views(shape)
    vis = (plate * 0.55 + 255 * 0.45).astype(np.uint8)
    stats, all_d = {}, []
    lines_cache = {}
    for name, (shp, d, xd, hid, cuts) in V.items():
        L = project_lines(shp, d, xd, hidden=hid, exact=True)
        lines_cache[name] = L
        for kind in ("visible", "outline", "hidden"):
            for pl in L.get(kind, []):
                P = np.array([M[name](u, w) for u, w in resample(pl, 0.25)])
                col = (40, 40, 220) if kind != "hidden" else (30, 140, 240)
                cv2.polylines(vis, [np.round(P).astype(np.int32).reshape(-1, 1, 2)], False, col, 2 if kind != "hidden" else 1, cv2.LINE_AA)
                Q = np.array([M[name](u, w) for u, w in resample(pl, IN / s)])          # one sample per scan pixel
                for (u, w), (px, py) in zip(resample(pl, IN / s), Q):
                    if not (0 <= px < G.shape[1] - 1 and 0 <= py < G.shape[0] - 1):
                        continue
                    f = {"front": lambda: feature_front(u, w, kind == "hidden"), "side": lambda: feature_side(u, w),
                         "section": lambda: feature_section(u, w)}[name]()
                    dd = float(dist[int(round(py)), int(round(px))])
                    stats.setdefault((name, f), []).append(dd)
                    if kind != "hidden":
                        all_d.append(dd)
        for poly in cuts:
            P = np.array([M[name](u, w) for u, w in poly])
            cv2.polylines(vis, [np.round(P).astype(np.int32).reshape(-1, 1, 2)], True, (40, 160, 40), 1, cv2.LINE_AA)
    crop = vis[190:1360, 380:1820]
    cv2.putText(crop, "red: model outlines   orange: model hidden lines   green: model cut faces   grey: the 1919 drawing",
                (20, crop.shape[0] - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (30, 30, 30), 2, cv2.LINE_AA)
    cv2.imwrite(str(OUT / "overlay.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 90])
    rows = []
    for (v, f), ds in stats.items():
        a = np.array(ds)
        rows.append({"view": v, "feature": f, "samples": len(a), "median_px": float(np.median(a)),
                     "p90_px": float(np.percentile(a, 90)), "median_mm": float(np.median(a)) / s * IN,
                     "p90_mm": float(np.percentile(a, 90)) / s * IN, "within_1mm": float(np.mean(a / s * IN <= 1.0))})
    a = np.array(all_d)
    summary = {"scale_px_per_inch": s, "samples": len(a), "median_px": float(np.median(a)),
               "median_mm": float(np.median(a)) / s * IN, "p90_mm": float(np.percentile(a, 90)) / s * IN,
               "within_1mm": float(np.mean(a / s * IN <= 1.0)), "within_2mm": float(np.mean(a / s * IN <= 2.0)),
               "px_per_mm": s / IN}
    order = {"front": 0, "side": 1, "section": 2}
    rows.sort(key=lambda r: (order[r["view"]], -r["median_mm"]))
    T = ["# Model outlines against the drawing", "",
         f"Scale {s:.2f} px/in ({s / IN:.2f} px/mm on the scan). One datum per view, nothing fitted to the scored lines. "
         "Distance from each 1 px step of the model's outlines to the middle of the nearest drawn line (the scan's "
         "dark pixels thinned to one pixel).", "",
         f"All visible outlines: **median {summary['median_mm']:.2f} mm**, 90 % within {summary['p90_mm']:.2f} mm, "
         f"{100 * summary['within_1mm']:.0f} % within 1 mm, {100 * summary['within_2mm']:.0f} % within 2 mm "
         f"({summary['samples']} samples).", "",
         "| view | feature | samples | median (mm) | 90 % (mm) | within 1 mm |", "|---|---|---|---|---|---|"]
    for r in rows:
        T.append(f"| {r['view']} | {r['feature']} | {r['samples']} | {r['median_mm']:.2f} | {r['p90_mm']:.2f} | "
                 f"{100 * r['within_1mm']:.0f} % |")
    (OUT / "deviation.md").write_text("\n".join(T) + "\n", encoding="utf-8")
    (OUT / "deviation.json").write_text(json.dumps({"summary": summary, "features": rows}, indent=1), encoding="utf-8")
    print("\n".join(T))
    return lines_cache


# ------------------------------------------------------------------------------------------------ redraw
def third_angle(sheet):
    """Replace the title block's first-angle symbol by the third-angle one (ISO 5456-2)."""
    W = sheet.size[0]
    sx, sy = W - 129.0 + 85, 14.5
    sheet.poly([(sx - 2.5, sy - 5.3), (sx + 26.5, sy - 5.3), (sx + 26.5, sy + 5.3), (sx - 2.5, sy + 5.3)], fc="white", ec="white", w=0.1, z=5.5)
    sheet.ax.plot([W - 129.0, W - 10.0], [10.0, 10.0], color="black", lw=0.7 * GD.PT, zorder=8)   # the border under it
    L = lambda pts, w=0.25, ls="-": sheet.ax.plot(*np.array(pts).T, color="black", lw=w * GD.PT, ls=ls, zorder=8)
    from matplotlib.patches import Circle
    for r in (3.6, 1.9):
        sheet.ax.add_patch(Circle((sx + 4, sy), r, fill=False, ec="black", lw=0.25 * GD.PT, zorder=8))
    L([(sx - 1, sy), (sx + 9, sy)], 0.13, (0, (6, 1, 1, 1))); L([(sx + 4, sy - 4.1), (sx + 4, sy + 3.8)], 0.13, (0, (6, 1, 1, 1)))
    tx = sx + 13
    L([(tx, sy - 1.9), (tx + 8, sy - 3.6), (tx + 8, sy + 3.6), (tx, sy + 1.9), (tx, sy - 1.9)])
    L([(tx - 1.5, sy), (tx + 9.5, sy)], 0.13, (0, (6, 1, 1, 1)))


def redraw(B, shape, meas, dims):
    import matplotlib
    matplotlib.rcParams["hatch.linewidth"] = 0.25 * GD.PT        # hatching is a thin line too (ISO 128)
    V = views(shape)
    sc = 2.0                                                    # 1:2
    ds = DrawingSet("CAR BODY SIDE BEARING", "FD-001", scale=sc, date=DATE)
    sh = ds.sheet("REDRAWN FROM SHOP SKETCHING, PLATE S8 (1919)")
    sh.scale_txt = "1:2"
    p = lambda x, y, z: (x * IN, y * IN, z * IN)
    X0, Y0 = 58.0, 128.0                                        # paper place of the front view's lower left
    front = sh.view("FRONT VIEW", V["front"][0], "bearing_front", at=(X0, Y0), scale=sc, hidden=True, exact=True)
    side = sh.view("SECTION ON CL", V["side"][0], "bearing_right", at=(X0 + 101.6 + 52, Y0), scale=sc, exact=True)
    below = sh.view("SECTION A-A", V["section"][0], "bearing_below", at=(X0, Y0 - 36 - 31.75), scale=sc, exact=True)
    for v, cuts in ((side, V["side"][4]), (below, V["section"][4])):
        for poly in cuts:
            sh.poly([v.Puw(u, w) for u, w in poly], fc="none", ec="black", w=0.5, hatch="//////", z=1)
    # centre lines
    for hx in (-2.5, 2.5):
        for hy in (-3.3125, 3.3125):
            front.cross(p(hx, hy, 2.5), 0.75 * IN)
    front.centreline(p(0, 0, 0), "v"); front.centreline(p(0, 0, 0), "h")
    side.centreline(p(0, 0, 0), "h")
    for hy in (-3.3125, 3.3125):
        side.centreline(p(0, hy, 0), "h", ext=2.0)
    below.centreline(p(0, AB, 0), "v")
    # the cutting plane A-A on the front view
    a, b = front.P(p(-4.0, AB, 0)), front.P(p(4.0, AB, 0))
    sh.line([(a[0] - 7, a[1]), (b[0] + 7, b[1])], 0.13, ls=(0, (9, 1.5, 1.5, 1.5)), z=3)
    for e, lab in ((a[0] - 7, "A"), (b[0] + 7, "A")):
        sh.line([(e - 2.2, a[1]), (e + 2.2, a[1])], 0.6, z=3)
        sh.arrow((e, a[1] + 5.5), (0, 1), 2.5, 1.0); sh.line([(e, a[1]), (e, a[1] + 3.2)], 0.25)   # seen from below
        sh.text(e + (3.0 if lab and e > a[0] else -3.0), a[1] + 4.5, lab, h=3.0, weight="bold")
    mmf = lambda v: f"{v + 1e-9:.2f}".rstrip("0").rstrip(".")
    # FRONT: hole pattern, width, lobes, box
    front.dim(p(-4, -3.0625, 0), p(-2.5, -3.3125, 0), "below", label=mmf(1.5 * IN))
    front.dim(p(-2.5, -3.3125, 0), p(0, -3, 0), "below", label=mmf(2.5 * IN), tier=0)
    front.dim(p(0, -3, 0), p(2.5, -3.3125, 0), "below", label=mmf(2.5 * IN), tier=0)
    front.dim(p(2.5, -3.3125, 0), p(4, -3.0625, 0), "below", label=mmf(1.5 * IN), tier=0)
    front.dim(p(-4, -3.0625, 0), p(4, -3.0625, 0), "below", label=mmf(8 * IN))
    front.dim(p(2.5, 3.3125, 0), p(2.5, 0, 0), "right", label=mmf((3 + 5 / 16) * IN))
    front.dim(p(2.5, 0, 0), p(2.5, -3.3125, 0), "right", label=mmf((3 + 5 / 16) * IN), tier=0)
    front.dim(p(2.5, 3.3125, 0), p(2.5, 4.5625, 0), "right", label=mmf(1.25 * IN), tier=0)
    front.dim(p(2.5, -3.3125, 0), p(2.5, -4.5625, 0), "right", label=mmf(1.25 * IN), tier=0)
    ang = np.radians
    front.callout(p(-2.5 + 1.5 * np.cos(ang(150)), 3.0625 + 1.5 * np.sin(ang(150)), 0), "R" + mmf(1.5 * IN) + " (4x)", toward=(-1, 0.3))
    front.callout(p(-2.5 + 0.75 * np.cos(ang(150)), -3.3125 + 0.75 * np.sin(ang(150)), 0), "R" + mmf(0.75 * IN) + " (4x)", toward=(-1, 0.4))
    front.callout(p(-2.5 + 0.34375 * np.cos(ang(120)), 3.3125 + 0.34375 * np.sin(ang(120)), 0), "4 HOLES Ø" + mmf(11 / 16 * IN), toward=(-0.45, 1))
    # SIDE: depths (the hole spacing is on the front view and is not repeated)
    side.dim(p(0, -4, 2.5), p(0, -4, 0), "below", label=mmf(2.5 * IN))
    side.dim(p(0, -4.3, 0.5), p(0, -4.3, 0), "below", label=mmf(0.5 * IN))
    side.dim(p(0, -4.3, 0.375), p(0, -4.3, 0), "below", label=mmf(0.375 * IN))
    side.dim(p(0, 1.875, 2.5), p(0, 1.5, 2.5), "left", label=mmf(0.375 * IN))
    side.dim(p(0, 1.875, 2.5), p(0, -1.875, 2.5), "left", label=mmf(3.75 * IN))
    below.dim(p(-3.0, AB, 2.5), p(-3.0, AB, 2.125), "left", label=mmf(0.375 * IN))
    # SECTION A-A: rib and corners
    below.dim(p(0, AB, 2.125), p(0, AB, 1.125), "right", label=mmf(1.0 * IN))
    below.callout(p(2.2, AB, 1.125 - 7 + np.sqrt(49 - 2.2 ** 2) - 0.0), "R" + mmf(7 * IN), toward=(1, -1.0))
    below.callout(p(4 - 0.375 + 0.375 * 0.707, AB, 2.5 - 0.375 + 0.375 * 0.707), "R" + mmf(0.375 * IN), toward=(1, 0.6))
    sh.notes([
        "Malleable iron, 4 per car (as on the 1919 drawing).",
        "Walls, front wall and middle rib 9.53 (3/8 in) unless shown.",
        "Long edges of the bearing face R3.18; its flat is 88.9 high (3 1/2 in).",
        "The box edges are arcs about one centre 562 below the centre line: the upper R609.6 (24 in on the original), the lower R514.35.",
        "Pockets open at the back; pocket corners R6.35 (not given on the original).",
        "Dimensions in mm, converted from the inch dimensions of the original (1 in = 25.4 mm).",
        "Redrawn from the CAD model: every line is a projection of the solid.",
    ], at=(268, 270), width_chars=52, h=2.0)
    meas_rows = {r["id"]: r for r in meas["dimensions"]}
    trows = []
    for i in ("F5", "F6", "F8", "F10", "F11", "F12", "F13", "F14", "F15", "S6", "S7", "S8", "A2", "A3"):
        r = meas_rows[i]
        trows.append((i, r["text"], f"{r['mm']:.2f}", f"{r['drawn_inch'] * IN:.2f}" if r["drawn_inch"] is not None else "-",
                      f"{dims[i] * IN:.2f}"))
    sh.table((268, 196), ["ID", "INCH (1919)", "MM", "DRAWN MM", "MODEL MM"], trows, (12, 26, 22, 24, 24),
             title="WRITTEN, DRAWN AND MODELLED SIZES")
    iso128(sh)
    orig = sh.title_block
    def tb(*a, **k):
        orig(*a, **k); third_angle(sh)
    sh.title_block = tb
    out = OUT / "drawings" / "FD-001_side_bearing.pdf"
    ds.save(out, source="Windoes 1919, plate S8", overall="203.2 x 231.8 x 63.5")
    boxes = {"front": front.box, "side": side.box, "section": below.box}
    (OUT / "drawings" / "FD-001_views.json").write_text(json.dumps(
        {"paper_mm": [420, 297], "scale": 2.0, "boxes_paper_mm": {k: list(map(float, v)) for k, v in boxes.items()},
         "origin_paper_mm": {"front": list(map(float, front.P((0, 0, 0)))), "side": list(map(float, side.P((0, 0, 0)))),
                             "section": list(map(float, below.P((0, 0, 0))))}}, indent=1), encoding="utf-8")
    return out, boxes


def side_by_side(meas, boxes):
    """Each original view (scan) next to the same view of the redraw, both cut to the part's box plus the same
    margin and shown at the same size of the part (PX_IN pixels per inch)."""
    import cv2
    PX_IN, M = 62.0, 1.8                                       # display scale; margin round the part, inches
    plate = cv2.imread(str(HERE / "data" / meas["image"]))
    red = cv2.imread(str(OUT / "drawings" / "FD-001_side_bearing_1.png"))
    k = red.shape[1] / 420.0                                   # png px per paper mm
    s, Mp = mapping(meas)
    ext = {"front": ((-4, -4.5625), (4, 4.5625)), "side": ((-2.5, -4.5625), (0, 4.5625)), "section": ((-4, 0), (4, 2.5))}
    paper_in = IN / 2.0                                        # paper mm per inch of the part at 1:2
    rows = []
    for name in ("front", "side", "section"):
        (u0, w0), (u1, w1) = ext[name]
        # scan crop
        xa, ya = Mp[name]((u0 - M) * IN, (w1 + M) * IN); xb, yb = Mp[name]((u1 + M) * IN, (w0 - M) * IN)
        A = plate[int(ya):int(yb), int(xa):int(xb)]
        A = cv2.resize(A, (int(A.shape[1] * PX_IN / s), int(A.shape[0] * PX_IN / s)), interpolation=cv2.INTER_AREA)
        # redraw crop: the view box is the part's extent on paper
        bx0, by0, bx1, by1 = boxes[name]
        px0, px1 = (bx0 - M * paper_in) * k, (bx1 + M * paper_in) * k
        py0, py1 = (297 - by1 - M * paper_in) * k, (297 - by0 + M * paper_in) * k
        Bimg = red[int(py0):int(py1), int(px0):int(px1)]
        f = PX_IN / (paper_in * k)
        Bimg = cv2.resize(Bimg, (int(Bimg.shape[1] * f), int(Bimg.shape[0] * f)), interpolation=cv2.INTER_AREA)
        h = max(A.shape[0], Bimg.shape[0])
        pad = lambda X: np.vstack([X, np.full((h - X.shape[0], X.shape[1], 3), 255, np.uint8)])
        rows.append(np.hstack([pad(A), np.full((h, 30, 3), 255, np.uint8), pad(Bimg)]))
    W = max(r.shape[1] for r in rows)
    rows = [np.hstack([r, np.full((r.shape[0], W - r.shape[1], 3), 255, np.uint8)]) for r in rows]
    sep = np.full((20, W, 3), 255, np.uint8)
    head = np.full((46, W, 3), 255, np.uint8)
    cv2.putText(head, "left: the 1919 drawing (scan)    right: the same view redrawn from the CAD model, same size",
                (12, 31), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (20, 20, 20), 2, cv2.LINE_AA)
    cv2.imwrite(str(OUT / "compare.jpg"), np.vstack([head, rows[0], sep, rows[1], sep, rows[2]]), [cv2.IMWRITE_JPEG_QUALITY, 90])


def main():
    meas = json.loads((HERE / "measurements.json").read_text(encoding="utf-8"))
    B, shape = load()
    dims = B.model_dimensions(shape)
    overlay(shape, meas)
    out, boxes = redraw(B, shape, meas, dims)
    side_by_side(meas, boxes)
    print("wrote", out)


if __name__ == "__main__":
    main()
