"""Read the 1919 drawing of a car body side bearing: views, every dimension, the scale, the features.

    python examples/from-drawing/measure.py        # -> data/plate_S8.png, measurements.json, out/reading.md

The source is "Shop sketching" by Ralph Flagg Windoes (Bruce Publishing, Milwaukee, 1919), public domain in the
US, scanned by the Internet Archive and kept on Wikimedia Commons. The drawing is Supplementary Plate 8 (page 75 of
the PDF). Its dimensions are in inches, written as fractions; they were read by eye from ruler crops of the scan
and are typed in DIMENSIONS below, each with the view it is in and what it measures.

Every line a dimension refers to is then found in the scan: the approximate place read from the crops is refined to
the centre of the nearest dark line (holes and bosses by circle fits), so the drawn length of each dimension comes
from the pixels, not from the eye. The scale is the least-squares ratio of drawn pixels to stated inches over the
length dimensions; the residual of each dimension then says how exactly the draftsman drew it.
"""
from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "source" / "side-bearing_drawing-by-Ralph-Flagg-Windoes_Commons-93571948.pdf"
PAGE = 74                    # 0-based page of the PDF: "Supplementary Plate 8"
DPI = 300                    # the scan's own resolution (the page renders to the stored 2238 x 1542 pixels)
PLATE = HERE / "data" / "plate_S8.png"
IN = 25.4

# ------------------------------------------------------------------------------------------------ the reading
# view, id, text as written, what it measures, kind (length / radius / diameter / note)
DIMENSIONS = [
    ("front", "F1", "1 1/2", "left edge to the left hole centres", "length"),
    ("front", "F2", "2 1/2", "left hole centres to the vertical centre line", "length"),
    ("front", "F3", "2 1/2", "vertical centre line to the right hole centres", "length"),
    ("front", "F4", "1 1/2", "right hole centres to the right edge", "length"),
    ("front", "F5", "8", "overall width", "length"),
    ("front", "F6", "3 5/16", "upper hole centres to the horizontal centre line", "length"),
    ("front", "F7", "3 5/16", "horizontal centre line to the lower hole centres", "length"),
    ("front", "F8", "1 1/4", "upper hole centres to the top of the upper lobes", "length"),
    ("front", "F9", "1 1/4", "lower hole centres to the bottom of the lower lobes", "length"),
    ("front", "F10", "3 3/4", "height of the bearing box", "length"),
    ("front", "F11", "3 1/2", "height of the flat bearing face (the inner of the two edge lines)", "length"),
    ("front", "F12", "3/4", "radius of the bosses round the holes (\"3/4 R\")", "radius"),
    ("front", "F13", "1 1/2", "radius of the outer lobe arcs (\"1 1/2 R\")", "radius"),
    ("front", "F14", "24", "radius of the box's upper edge (\"24 R\")", "radius"),
    ("front", "F15", "11/16", "diameter of all holes (\"ALL HOLES 11/16 D\")", "diameter"),
    ("side", "S1", "9 1/8", "overall height", "length"),
    ("side", "S2", "1 1/4", "top to the upper hole centre line", "length"),
    ("side", "S3", "3 5/16", "upper hole centre line to the centre line", "length"),
    ("side", "S4", "3 5/16", "centre line to the lower hole centre line", "length"),
    ("side", "S5", "1 1/4", "lower hole centre line to the bottom", "length"),
    ("side", "S6", "2 1/2", "overall depth, back face to bearing face", "length"),
    ("side", "S7", "3/8", "thickness of the flange", "length"),
    ("side", "S8", "1/2", "thickness at the bosses", "length"),
    ("side", "S9", "3/8", "upper wall of the box", "length"),
    ("side", "S10", "3/8", "lower wall of the box", "length"),
    ("side", "S11", "3/8", "front wall (the bearing face)", "length"),
    ("side", "S12", "3/8", "middle rib", "length"),
    ("section", "A1", "3/8", "front wall in section A-B", "length"),
    ("section", "A2", "1", "inside of the front wall to the rib's back edge, on the centre line", "length"),
    ("section", "A3", "7", "radius of the rib's back edge (\"7 R\")", "radius"),
    ("section", "A4", "3/8", "outer corners of the box in plan (\"3/8 R\")", "radius"),
    ("section", "A5", "8", "width of the box (not written here: F5 projected)", "length"),
    ("section", "A6", "2 1/2", "depth of the box (not written here: S6 projected)", "length"),
]
NOTES_ON_SHEET = ["CAR BODY SIDE BEARING FOR U.P. REFR. CARS", "MALLEABLE IRON", "4 PER CAR", "ALL HOLES 11/16 D"]

# Where each line is, read from the ruler crops (full-scan pixels); refine() moves each to the line's centre.
# ("x", y_rows, x_guess) = a vertical line found on rows y; ("y", x_cols, y_guess) = a horizontal line on columns x.
LINES = {
    # front view
    "front.left": ("x", (390, 400, 410, 420), 471), "front.right": ("x", (390, 400, 410, 420), 1064),
    "front.vcl": ("x", (995, 1000, 1005), 771),
    "front.hcl": ("y", (690, 700, 710), 579.5),
    "front.top_TL": ("y", (581, 583, 585), 240.5), "front.top_TR": ("y", (956, 958, 960), 243),
    "front.bot_BL": ("y", (581, 583, 585), 915.5), "front.bot_BR": ("y", (956, 958, 960), 916.5),
    "front.box_top_out": ("y", (510, 520, 530, 1020, 1030, 1040), 458.5),
    "front.box_top_in": ("y", (510, 520, 530, 1020, 1030, 1040), 467.5),
    "front.box_bot_out": ("y", (510, 520, 530, 1020, 1030, 1040), 739.5),
    "front.box_bot_in": ("y", (510, 520, 530, 1020, 1030, 1040), 730.5),
    # side view (a section on the vertical centre plane: hatched walls)
    "side.top": ("y", (1690, 1700, 1710), 239.5), "side.bot": ("y", (1690, 1700, 1710), 915.5),
    "side.hole_up": ("y", (1650, 1655), 333), "side.cl": ("y", (1695, 1700, 1705), 580.5),
    "side.hole_lo": ("y", (1645, 1650), 824.5),
    "side.back": ("x", (300, 420, 650, 850), 1637.5), "side.flange_front": ("x", (250, 420, 435, 760), 1606.5),
    "side.boss_front": ("x", (280, 300, 350, 770, 880), 1599),
    "side.box_front": ("x", (540, 590, 650), 1453), "side.front_in": ("x", (540, 650), 1480),
    "side.box_top": ("y", (1500, 1560, 1580), 453), "side.top_in": ("y", (1500, 1560, 1580), 481),
    "side.box_bot": ("y", (1500, 1560, 1580), 740), "side.bot_in": ("y", (1500, 1560, 1580), 716),
    "side.rib_up": ("y", (1500,), 566), "side.rib_lo": ("y", (1500,), 593.5),
    # section A-B (a horizontal cut through the lower pocket, seen from below: the front wall at the top)
    "sec.left": ("x", (1170, 1180, 1190), 479), "sec.right": ("x", (1170, 1180, 1190), 1067.5),
    "sec.front": ("y", (600, 773, 950), 1106), "sec.front_in": ("y", (600, 773, 950), 1136.5),
    "sec.back": ("y", (600, 773, 950), 1298), "sec.rib_c": ("y", (765, 773, 781), 1216),
}
HOLES = {"TL": (582, 335), "TR": (956, 335), "BL": (583, 833), "BR": (958, 833)}
# the rib's back edge in section A-B: (column, row guess) on the arc
RIB_ARC = [(514, 1285), (545, 1268), (584, 1250), (640, 1235), (700, 1222), (773, 1216), (850, 1221), (931, 1240),
           (990, 1262), (1033, 1285)]


def render_plate():
    import pypdfium2 as pdfium          # Apache-2.0 / BSD-3, so the example needs no AGPL library
    PLATE.parent.mkdir(exist_ok=True)
    im = pdfium.PdfDocument(str(SOURCE))[PAGE].render(scale=DPI / 72).to_pil().convert("RGB")
    im.save(PLATE)
    return im.width, im.height


def gray():
    import cv2
    return cv2.imread(str(PLATE), 0).astype(float)


def runs(line, off, thr=120):
    d = line < thr
    out, i = [], 0
    while i < len(d):
        if d[i]:
            j = i
            while j < len(d) and d[j]:
                j += 1
            out.append(off + (i + j - 1) / 2)
            i = j
        else:
            i += 1
    return out


def refine(G, spec, win=9):
    """Centre of the dark line nearest the guess on each scan; median over the scans, and their spread."""
    axis, scans, guess = spec
    got = []
    for s in scans:
        lo = int(guess - win)
        line = G[s, lo:lo + 2 * win + 1] if axis == "x" else G[lo:lo + 2 * win + 1, s]
        r = runs(line, lo)
        if r:
            got.append(min(r, key=lambda v: abs(v - guess)))
    if not got:
        raise RuntimeError(f"no line near {spec}")
    return float(np.median(got)), float(np.ptp(got)) if len(got) > 1 else 0.0


def fit_circle(pts):
    from scipy.optimize import least_squares
    p = np.asarray(pts, float)
    A = np.c_[2 * p, np.ones(len(p))]
    b = (p ** 2).sum(1)
    cx, cy, c = np.linalg.lstsq(A, b, rcond=None)[0]
    r0 = np.sqrt(c + cx ** 2 + cy ** 2)
    res = least_squares(lambda q: np.hypot(p[:, 0] - q[0], p[:, 1] - q[1]) - q[2], (cx, cy, r0), loss="soft_l1", f_scale=1.5)
    cx, cy, r = res.x
    err = np.hypot(p[:, 0] - cx, p[:, 1] - cy) - r
    return float(cx), float(cy), float(r), float(np.sqrt(np.mean(err ** 2)))


def ring_points(G, c, r_lo, r_hi, angles, thr=120):
    """First dark pixel along each ray from c between radii r_lo and r_hi."""
    pts = []
    for a in angles:
        for r in np.arange(r_lo, r_hi, 0.5):
            x, y = c[0] + r * np.cos(a), c[1] - r * np.sin(a)
            if G[int(round(y)), int(round(x))] < thr:
                pts.append((x, y))
                break
    return pts


def circles(G):
    """Hole, boss and lobe circles of the front view. Rays near the axes are skipped: centre lines run there."""
    ang = np.radians([a for a in np.arange(0, 360, 4) if min(a % 90, 90 - a % 90) > 8])
    out = {}
    for k, c in HOLES.items():
        hole = fit_circle(ring_points(G, c, 12, 40, ang))
        boss = fit_circle(ring_points(G, hole[:2], 45, 82, ang))
        # the lobe's outer arc: the quarter that faces away from the box and the other lobe (on the upper right,
        # the "1 1/2 R" text sits on the arc between 20 and 65 degrees, so those rays are left out)
        q = {"TL": [(100, 170)], "TR": [(8, 20), (66, 84)], "BL": [(190, 260)], "BR": [(280, 350)]}[k]
        la = np.radians([a for lo, hi in q for a in np.arange(lo, hi, 2) if min(a % 90, 90 - a % 90) > 6])
        lobe = fit_circle(ring_points(G, hole[:2], 78, 130, la))
        out[k] = {"hole": hole, "boss": boss, "lobe": lobe}
    return out


def arc_radius(G, cols, guess_fn, win=9):
    pts = []
    for x in cols:
        try:
            y, _ = refine(G, ("y", (x,), guess_fn(x)), win)
        except RuntimeError:                        # a gap in the line (the scan dropped it): skip the column
            continue
        pts.append((x, y))
    return fit_circle(pts), pts


def frac(s):
    return float(sum(Fraction(t) for t in s.split()))


def main():
    w, h = render_plate()
    G = gray()
    L = {k: refine(G, v) for k, v in LINES.items()}
    P = {k: v[0] for k, v in L.items()}
    C = circles(G)
    hx = {k: C[k]["hole"][0] for k in C}; hy = {k: C[k]["hole"][1] for k in C}
    GOOD_LOBES = [k for k in C if C[k]["lobe"][3] < 2.0]        # rms of the fit in px; a lobe crossed by text fails
    lobe_shift = float(np.mean([abs(C[k]["lobe"][1] - hy[k]) for k in GOOD_LOBES]))
    xl, xr = (hx["TL"] + hx["BL"]) / 2, (hx["TR"] + hx["BR"]) / 2
    yu, yd = (hy["TL"] + hy["TR"]) / 2, (hy["BL"] + hy["BR"]) / 2
    # the box's upper edge: an arc; sampled every 20 px across the view, starting from the three refined columns
    top_c = np.polyfit([520, 773, 1030], [P["front.box_top_out"], 442.5, P["front.box_top_out"]], 2)
    (tcx, tcy, tR, trms), top_pts = arc_radius(G, range(520, 1040, 20), lambda x: np.polyval(top_c, x), win=6)
    bot_c = np.polyfit([520, 773, 1030], [P["front.box_bot_out"], 718.5, P["front.box_bot_out"]], 2)
    (bcx, bcy, bR, brms), bot_pts = arc_radius(G, range(520, 1040, 20), lambda x: np.polyval(bot_c, x), win=6)
    rib = [(x, refine(G, ("y", (x,), y), 7)[0]) for x, y in RIB_ARC]
    rcx, rcy, rR, rrms = fit_circle(rib)
    box_h_centre = refine(G, ("y", (773,), 718.5), 5)[0] - refine(G, ("y", (773,), 442.5), 5)[0]

    drawn = {   # pixel length of what each dimension measures
        "F1": xl - P["front.left"], "F2": P["front.vcl"] - xl, "F3": xr - P["front.vcl"],
        "F4": P["front.right"] - xr, "F5": P["front.right"] - P["front.left"],
        "F6": P["front.hcl"] - yu, "F7": yd - P["front.hcl"],
        "F8": ((hy["TL"] - P["front.top_TL"]) + (hy["TR"] - P["front.top_TR"])) / 2,
        "F9": ((P["front.bot_BL"] - hy["BL"]) + (P["front.bot_BR"] - hy["BR"])) / 2,
        "F10": P["front.box_bot_out"] - P["front.box_top_out"], "F11": P["front.box_bot_in"] - P["front.box_top_in"],
        "F12": float(np.mean([C[k]["boss"][2] for k in C])), "F13": float(np.mean([C[k]["lobe"][2] for k in GOOD_LOBES])),
        "F14": tR, "F15": 2 * float(np.mean([C[k]["hole"][2] for k in C])),
        "S1": P["side.bot"] - P["side.top"], "S2": P["side.hole_up"] - P["side.top"],
        "S3": P["side.cl"] - P["side.hole_up"], "S4": P["side.hole_lo"] - P["side.cl"],
        "S5": P["side.bot"] - P["side.hole_lo"], "S6": P["side.back"] - P["side.box_front"],
        "S7": P["side.back"] - P["side.flange_front"], "S8": P["side.back"] - P["side.boss_front"],
        "S9": P["side.top_in"] - P["side.box_top"], "S10": P["side.box_bot"] - P["side.bot_in"],
        "S11": P["side.front_in"] - P["side.box_front"], "S12": P["side.rib_lo"] - P["side.rib_up"],
        "A1": P["sec.front_in"] - P["sec.front"], "A2": P["sec.rib_c"] - P["sec.front_in"], "A3": rR,
        "A4": None, "A5": P["sec.right"] - P["sec.left"], "A6": P["sec.back"] - P["sec.front"],
    }
    rows = []
    for view, i, txt, what, kind in DIMENSIONS:
        rows.append({"view": view, "id": i, "text": txt, "inch": frac(txt), "mm": round(frac(txt) * IN, 3),
                     "what": what, "kind": kind, "drawn_px": None if drawn[i] is None else round(drawn[i], 2)})
    # scale: least squares over the length dimensions of at least 1 inch (short ones are dominated by line width)
    def lsq(sel):
        v = np.array([r["inch"] for r in sel]); p = np.array([r["drawn_px"] for r in sel])
        return float((v @ p) / (v @ v))
    long_ = [r for r in rows if r["kind"] == "length" and r["inch"] >= 1]
    s_all = lsq(long_)
    s_view = {v: lsq([r for r in long_ if r["view"] == v]) for v in ("front", "side", "section")}
    s_front_h = lsq([r for r in long_ if r["id"] in ("F1", "F2", "F3", "F4", "F5")])
    s_front_v = lsq([r for r in long_ if r["id"] in ("F6", "F7", "F8", "F9", "F10", "F11")])
    out_shift = lobe_shift / s_all
    for r in rows:
        if r["drawn_px"] is None:
            r["drawn_inch"] = None; r["drawn_minus_stated_inch"] = None
            continue
        r["drawn_inch"] = round(r["drawn_px"] / s_all, 3)
        r["drawn_minus_stated_inch"] = round(r["drawn_inch"] - r["inch"], 3)
    out = {
        "source": SOURCE.name, "page": PAGE + 1, "plate": "Supplementary Plate 8", "image": PLATE.name, "size_px": [w, h],
        "projection": "third angle: front view, right side view to its right, section A-B below the front view",
        "views": {
            "front": "the bearing face, looking at the box; hidden lines show the two pockets and the rib",
            "side": "right side view, cut on the vertical centre plane (hatched): the box is open at the back",
            "section": "section A-B: a horizontal cut through the lower pocket, seen from below, the front wall at the top",
        },
        "notes_on_sheet": NOTES_ON_SHEET,
        "scale_px_per_inch": {"all": round(s_all, 3), **{k: round(v, 3) for k, v in s_view.items()},
                              "front_horizontal": round(s_front_h, 3), "front_vertical": round(s_front_v, 3)},
        "printed_scale": f"1:{DPI / s_all:.2f} (one inch of the part is {s_all / DPI:.3f} in on the printed page)",
        "lines_px": {k: [round(v[0], 2), round(v[1], 2)] for k, v in L.items()},
        "holes_px": {k: {kk: [round(t, 2) for t in vv] for kk, vv in C[k].items()} for k in C},
        "hole_pattern_centre_px": [round((xl + xr) / 2, 2), round((yu + yd) / 2, 2)],
        "lobes_fitted": GOOD_LOBES,
        "lobe_centre_toward_box_inch": None,
        "box_top_arc_px": [round(tcx, 1), round(tcy, 1), round(tR, 1), round(trms, 2)],
        "box_bottom_arc_px": [round(bcx, 1), round(bcy, 1), round(bR, 1), round(brms, 2)],
        "box_height_on_centre_line_px": round(box_h_centre, 2),
        "rib_arc_px": [round(rcx, 1), round(rcy, 1), round(rR, 1), round(rrms, 2)],
        "dimensions": rows,
    }
    out["lobe_centre_toward_box_inch"] = round(out_shift, 3)
    (HERE / "measurements.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    write_reading(out)
    print(f"scale {s_all:.2f} px/in (front {s_view['front']:.2f}: horizontal {s_front_h:.2f}, vertical {s_front_v:.2f};"
          f" side {s_view['side']:.2f}; section {s_view['section']:.2f})")
    print(f"box top arc R {tR / s_all:.2f} in, bottom arc R {bR / s_all:.2f} in, centre {tcx:.0f},{tcy:.0f} / {bcx:.0f},{bcy:.0f}")
    print(f"lobe arcs fitted on {GOOD_LOBES}: centre {out_shift:.3f} in from the hole toward the box")
    print(f"rib arc R {rR / s_all:.2f} in (rms {rrms:.1f} px)")
    for r in rows:
        print(f"{r['id']:4s} {r['text']:>7s}  drawn {r['drawn_inch']}  diff {r['drawn_minus_stated_inch']}  {r['what']}")


def write_reading(m):
    s = m["scale_px_per_inch"]
    L = ["# Reading of the drawing", "",
         f"Source: `source/{m['source']}`, page {m['page']} ({m['plate']}), rendered at {DPI} dpi to "
         f"`data/{m['image']}` ({m['size_px'][0]} x {m['size_px'][1]} px).", "",
         f"Projection: {m['projection']}.", ""]
    for k, v in m["views"].items():
        L.append(f"- **{k}**: {v}")
    L += ["", f"Scale of the scan: **{s['all']:.2f} px per inch** over all length dimensions of 1 inch or more "
          f"(front {s['front']:.2f}, of which horizontal {s['front_horizontal']:.2f} and vertical "
          f"{s['front_vertical']:.2f}; side {s['side']:.2f}; section {s['section']:.2f}). No scale is written on the "
          "sheet.", "",
          "| id | view | written | inch | mm | what it measures | drawn (inch, from the pixels) | drawn - written |",
          "|---|---|---|---|---|---|---|---|"]
    for r in m["dimensions"]:
        d = "not measured" if r["drawn_inch"] is None else f"{r['drawn_inch']:.3f}"
        e = "" if r["drawn_minus_stated_inch"] is None else f"{r['drawn_minus_stated_inch']:+.3f}"
        L.append(f"| {r['id']} | {r['view']} | {r['text']} | {r['inch']:.4f} | {r['mm']:.2f} | {r['what']} | {d} | {e} |")
    (HERE / "out").mkdir(exist_ok=True)
    (HERE / "out" / "reading.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
