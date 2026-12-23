"""The car's drawing set: four A3 sheets in one PDF (cadanything.gadrawing), every size measured on the model's mesh.

    python examples/parking-lot/c4_drawings.py      # -> out/drawings/PL-002_car.pdf and PL-002_car_1.png ... _4.png

1. GENERAL ARRANGEMENT (1:25): side, front, rear and plan views; overall and feature dimensions laid out without
   overlaps; wheel centres, ground lines, a scale bar; a table of the published sizes against the model's.
2. BODY SECTIONS (1:20): the body cut at the front axle, the B-pillar and the rear axle, marked on a side view.
3. WHEEL AND TYRE (1:5): the front left wheel seen from outside and cut through its axle.
4. PACKAGE AND ASSEMBLIES (1:25): the interior inside the body outline, and the list of assemblies with their parts
   count and evidence.
"""
import math
import sys
from collections import Counter, OrderedDict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import cadquery as cq                                                  # noqa: E402
from cadanything.gadrawing import DrawingSet, mesh_extent, section_polygons, VIEW_DIRS   # noqa: E402

OUT = HERE / "out" / "drawings" / "PL-002_car.pdf"
SOURCES = "CarExpert, Parkers, CarsGuide (2009 C4 5-door)"
WHEEL_WORDS = ("tyre", "rim", "cap", "brake", "calliper", "nut", "hub", "disc", "strut", "spring", "beam", "wheel")
INTERIOR_WORDS = ("seat", "dash", "steering", "console", "door card", "lining", "carpet", "bench", "headrest", "gear",
                  "binnacle", "shelf", "belt", "interior", "instrument", "pedal")


def load():
    import build as B
    parts, info = B.car_parts()
    return parts, info


def group_of(label):
    w = label.split()[0].lower() if label.split() else label
    return w


def compound(parts, pick=None):
    sh = [s for lb, s, m in parts if (pick is None or pick(lb))]
    return cq.Compound.makeCompound(sh)


def is_wheel(lb):
    """Wheel-assembly parts end in their corner ("tyre front left", "brake disc rear right")."""
    import re
    return bool(re.search(r"(front|rear) (left|right)$", lb.lower())) and not is_interior(lb) or \
        any(lb.lower().startswith(w) for w in WHEEL_WORDS)


def is_interior(lb):
    l = lb.lower()
    return l.startswith("interior") or any(w in l for w in INTERIOR_WORDS)


PUBLISHED_ROWS = []


def sheet_ga(ds, parts, info, car):
    sh = ds.sheet("GENERAL ARRANGEMENT")
    lo, hi = mesh_extent(car)
    wb, R = info["wheelbase"], info["tyre_d"] / 2
    side = sh.view("SIDE VIEW (LEFT)", car, "left_side", at=(40, 190))
    front = sh.view("FRONT VIEW", car, "front", at=(268, 190))
    top = sh.view("PLAN VIEW", car, "top", at=(40, 52))
    rear = sh.view("REAR VIEW", car, "rear", at=(268, 78))
    body = compound(parts, lambda lb: not is_wheel(lb) and "mirror" not in lb.lower())
    blo, bhi = mesh_extent(body)
    # side view
    side.ground(0)
    for x in (0.0, wb):
        side.cross((x, 0, R), R)
    side.dim((lo[0], 0, 0), (0, 0, 0), "below", "{v:.0f}", tier=0)
    side.dim((0, 0, 0), (wb, 0, 0), "below", "WHEELBASE {v:.0f}", tier=0)
    side.dim((wb, 0, 0), (hi[0], 0, 0), "below", "{v:.0f}", tier=0)
    side.tiers["below"] = 1
    side.dim((lo[0], 0, 0), (hi[0], 0, 0), "below", "OVERALL LENGTH {v:.0f}")
    side.dim((hi[0], 0, 0), (hi[0], 0, hi[2]), "left", "HEIGHT {v:.0f}")
    clear = blo[2]
    # front and rear views
    front.ground(0); rear.ground(0)
    tf, tr = info["track_front"], info["track_rear"]
    front.dim((wb, -tf / 2, 0), (wb, tf / 2, 0), "below", "FRONT TRACK {v:.0f}")
    front.dim((0, blo[1], 0), (0, bhi[1], 0), "below", "WIDTH {v:.0f}")
    front.dim((0, lo[1], hi[2]), (0, hi[1], hi[2]), "above", "OVER MIRRORS {v:.0f}")
    rear.dim((0, -tr / 2, 0), (0, tr / 2, 0), "above", "REAR TRACK {v:.0f}")
    top.dim((0, blo[1], 0), (0, bhi[1], 0), "right", "WIDTH {v:.0f}")
    sh.scale_bar((40, 24), ds.scale, 2000, 500)
    # published against model
    meas = {"Length": hi[0] - lo[0], "Width (no mirrors)": bhi[1] - blo[1], "Height": hi[2] - lo[2], "Wheelbase": wb,
            "Front track": tf, "Rear track": tr, "Tyre diameter (205/55 R16)": info["tyre_d"],
            "Ground clearance (body)": clear, "Width over mirrors": hi[1] - lo[1]}
    pub = {"Length": "4275", "Width (no mirrors)": "1773", "Height": "1456", "Wheelbase": "2608", "Front track": "1497-1505",
           "Rear track": "1501-1510", "Tyre diameter (205/55 R16)": "631.9", "Ground clearance (body)": "120-160", "Width over mirrors": "-"}
    rows = [(k, pub[k], f"{v:.0f}" if k != "Tyre diameter (205/55 R16)" else f"{v:.1f}") for k, v in meas.items()]
    PUBLISHED_ROWS[:] = rows
    sh.notes(["Dimensions in mm, measured on the CAD model's mesh.",
              f"Published sizes: {SOURCES}; see examples/parking-lot/README.md for the links.",
              "No badges, emblems or lettering are modelled. First-angle projection.",
              "Published sizes against the model's: sheet 4."], at=(140, 50), width_chars=62)
    sh.scale_txt = f"1:{ds.scale}"
    return meas


def sheet_sections(ds, parts, info, car):
    sh = ds.sheet("BODY SECTIONS")
    sh.scale_txt = "1:40, 1:20"
    wb = info["wheelbase"]
    body = compound(parts, lambda lb: not is_wheel(lb) and not is_interior(lb) and "mirror" not in lb.lower())
    side = sh.view("", car, "left_side", at=(40, 205), scale=40)          # its title goes on after the section letters
    side.ground(0)
    lo, hi = mesh_extent(car)
    stations = OrderedDict([("A", wb), ("B", wb * 0.42), ("C", 0.0)])
    xs = {}
    for k, (letter, x) in enumerate(stations.items()):
        p_top, p_bot = side.P((x, 0, hi[2] + 60)), side.P((x, 0, -60))
        sh.line([p_bot, p_top], 0.35, ls=(0, (10, 2, 1.5, 2)))
        for pp, d in ((p_top, 1), (p_bot, -1)):
            sh.line([pp, (pp[0], pp[1] + 2.5 * d)], 0.7)
            sh.label(pp[0] + 2.8, pp[1] + 2.2 * d, letter, h=3.2,
                     tries=((0, 0), (0, 2 * d), (-5.6, 0), (2, 3 * d), (-5.6, 2 * d), (0, 5 * d), (-5.6, 5 * d), (4, 0)))
        xs[letter] = x
    sb = side.box
    sh.label_above((sb[0] + sb[2]) / 2, sb[3] + 6, "SIDE VIEW (LEFT) 1:40")
    sc = 20
    x0 = 32.0
    for letter, x in stations.items():
        polys = section_polygons(body, "x", x, VIEW_DIRS["front"][1], (0, 0, 1))
        if not polys:
            continue
        allp = np.concatenate(polys)
        u0, u1, w0, w1 = allp[:, 0].min(), allp[:, 0].max(), allp[:, 1].min(), allp[:, 1].max()
        ox, oy = x0, 82.0
        Pp = lambda u, w: (ox + (u - u0) / sc, oy + (w - 0) / sc)
        for pg in polys:
            sh.poly([Pp(u, w) for u, w in pg], fc="black", ec="black", w=0.25)      # thin cut sections drawn solid (ISO 128-50)
        bx = (ox, oy + w0 / sc, ox + (u1 - u0) / sc, oy + w1 / sc)
        sh.layout.add((bx[0] - 1, bx[1] - 1, bx[2] + 1, bx[3] + 1))
        sh.line([(bx[0] - 6, oy), (bx[2] + 6, oy)], 0.5)                 # ground
        sh.label_above((bx[0] + bx[2]) / 2, bx[3], f"SECTION {letter}-{letter}  (x = {x:.0f})", h=3.0)
        # width at its widest, height at the top
        k = np.argmax(allp[:, 0]); k2 = np.argmin(allp[:, 0])
        wa, wb_ = Pp(allp[k2, 0], allp[k2, 1]), Pp(allp[k, 0], allp[k, 1])
        y_dim = oy - 9
        sh.line([(wa[0], wa[1] - 1.5), (wa[0], y_dim - 1.5)], 0.18); sh.line([(wb_[0], wb_[1] - 1.5), (wb_[0], y_dim - 1.5)], 0.18)
        sh.line([(wa[0], y_dim), (wb_[0], y_dim)], 0.18); sh.arrow((wa[0], y_dim), (-1, 0)); sh.arrow((wb_[0], y_dim), (1, 0))
        sh.text((wa[0] + wb_[0]) / 2, y_dim + 0.6, f"{u1 - u0:.0f}", va="bottom")
        sh.layout.add(((wa[0] + wb_[0]) / 2 - 6, y_dim, (wa[0] + wb_[0]) / 2 + 6, y_dim + 3.5))
        xr = bx[2] + 7
        sh.line([(bx[2] + 1.5, oy + w1 / sc), (xr + 1.5, oy + w1 / sc)], 0.18); sh.line([(xr - 2, oy), (xr + 1.5, oy)], 0.18)
        sh.line([(xr, oy), (xr, oy + w1 / sc)], 0.18); sh.arrow((xr, oy), (0, -1)); sh.arrow((xr, oy + w1 / sc), (0, 1))
        sh.text(xr + 0.8, oy + w1 / sc / 2, f"{w1:.0f}", rot=90, ha="left")
        x0 = bx[2] + 34
    sh.notes(["Sections of the body panels (closed solids about 12 mm thick, drawn solid black as thin sections); glass, "
              "lamps, trims and the interior are left out.",
              "Widths at the widest point of each section; heights from the ground (z = 0)."], at=(32, 52), width_chars=80)
    return stations


def sheet_wheel(ds, parts, info):
    sh = ds.sheet("WHEEL AND TYRE")
    sh.scale_txt = "1:5"
    rolling = ("tyre", "rim", "hub", "cap", "wheel nut", "nut", "brake disc", "disc", "brake hat", "calliper")
    wl = [(lb, s, m) for lb, s, m in parts if lb.lower().endswith("front left") and lb.lower().startswith(rolling)]
    if not wl:
        return
    wheel = compound(wl)
    lo, hi = mesh_extent(wheel)
    c = (lo + hi) / 2
    D = info["tyre_d"]
    face = sh.view("FRONT LEFT WHEEL, OUTSIDE", wheel, "left_side", at=(45, 120), scale=5, exact=False)
    cut_view = sh.view("SECTION D-D (THROUGH THE AXLE)", wheel, "front", at=(215, 120), scale=5)
    face.cross(c, D / 2)
    face.dim((c[0] - D / 2, c[1], c[2]), (c[0] + D / 2, c[1], c[2]), "below", "Ø{v:.1f}")
    rim = info.get("rim_d", 406.4)
    face.dim((c[0], c[1], c[2] - rim / 2), (c[0], c[1], c[2] + rim / 2), "left", "RIM Ø{v:.1f} (16 in)", value=rim)
    # the section: hatch the tyre and rim profile in the plane x = c[0]
    polys = section_polygons(wheel, "x", float(c[0]), VIEW_DIRS["front"][1], (0, 0, 1))
    for pg in polys:
        sh.poly([cut_view.Puw(u, w) for u, w in pg], fc="white", ec="black", w=0.35, hatch="////", z=3)
    cut_view.dim((c[0], c[1] - info.get("tyre_w", 205) / 2, c[2] - D / 2), (c[0], c[1] + info.get("tyre_w", 205) / 2, c[2] - D / 2),
                 "below", "{v:.0f}", value=info.get("tyre_w", 205))
    cut_view.dim((c[0], c[1], c[2] - D / 2), (c[0], c[1], c[2] + D / 2), "right", "Ø{v:.1f}", value=D)
    sh.notes([f"Tyre {info.get('tyre', '205/55 R16')}: section width 205 mm, aspect 55 %, rim 16 in (406.4 mm): outside "
              f"diameter 406.4 + 2 x 0.55 x 205 = {D:.1f} mm.", "Wheel nuts, disc and calliper as modelled; no logo on the hub cap."],
             at=(45, 40), width_chars=90)


def sheet_package(ds, parts, info, car):
    sh = ds.sheet("PACKAGE AND ASSEMBLIES")
    sh.scale_txt = f"1:{ds.scale}"
    inner = [(lb, s, m) for lb, s, m in parts if is_interior(lb)]
    body = compound(parts, lambda lb: not is_wheel(lb) and not is_interior(lb))
    v = sh.view("SIDE VIEW, BODY OUTLINE AND INTERIOR", body, "left_side", at=(40, 175), line_w=0.25)
    if inner:
        iv_shape = compound(inner)
        from cadanything.gadrawing import project_lines
        L = project_lines(iv_shape, v.dir, v.xdir)
        for kind in ("visible", "outline"):
            for pl in L[kind]:
                sh.line([v.Puw(u, w) for u, w in pl], 0.45, color="#1a4f8a", z=3)
    v.ground(0)
    # the list of assemblies
    groups = Counter(group_of(lb) for lb, s, m in parts)
    rows = [(g, n) for g, n in sorted(groups.items(), key=lambda kv: -kv[1])]
    half = (len(rows) + 1) // 2
    sh.table((40, 98), ("ASSEMBLY", "PARTS"), rows[:half], (44, 14), title="ASSEMBLIES (first word of each part's label)")
    sh.table((110, 98), ("ASSEMBLY", "PARTS"), rows[half:], (44, 14))
    if PUBLISHED_ROWS:
        sh.table((190, 140), ("SIZE (mm)", "PUBLISHED", "MODEL"), PUBLISHED_ROWS, (52, 32, 22),
                 title="PUBLISHED SIZES AGAINST THE MODEL")
    sh.notes([f"{len(parts)} parts in all; the interior is drawn in blue inside the body outline.",
              "Evidence of every size: examples/parking-lot/out/evidence.md and out/brief.md."], at=(190, 98), width_chars=60)


def main():
    parts, info = load()
    car = compound(parts)
    ds = DrawingSet("Compact hatchback (2009 C4 five-door sizes)", "PL-002", scale=25)
    meas = sheet_ga(ds, parts, info, car)
    sheet_sections(ds, parts, info, car)
    sheet_wheel(ds, parts, info)
    sheet_package(ds, parts, info, car)
    lo, hi = mesh_extent(car)
    ds.save(OUT, source="Text brief, parking lot", overall=f"{hi[0] - lo[0]:.0f} x {hi[1] - lo[1]:.0f} x {hi[2] - lo[2]:.0f}")
    print("drawings:", OUT, {k: round(v, 1) for k, v in meas.items()})


if __name__ == "__main__":
    main()
