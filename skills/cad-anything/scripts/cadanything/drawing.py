"""Engineering drawings of a model or one object of it: an A3 sheet, first-angle projection (ISO 128 / 129 / 5457 /
7200 conventions), one standard scale, true line work from OpenCascade hidden-line removal, running dimensions from
a datum, diameter callouts, optional sections and details, a parts list with quantities, finishes and the evidence
of each part (M measured, S stated, E estimated, T typical, G guessed), notes and a title block.

    from cadanything.drawing import draw
    draw(model.subset("Armchair"), "out/armchair.pdf", title="Armchair", number="LR-001",
         cfg={"sections": [("A", "z", 420)], "notes": ["Seat height from three known sizes."]})

cfg (all optional): "sections": [(letter, "z" | "y", position mm)]; "details": [(letter, view or section letter,
(u0, u1, w0, w1) region in that view's paper axes in model mm, scale factor)]; "notes": [...];
"finish": {material: text}; "iso": (x0, y0, size) paper mm; "colours": {material: (r, g, b)} for the isometric.
Write a PDF for the drawing and a PNG to look at; say where the numbers come from.

Reproducible files: the title-block date is SOURCE_DATE_EPOCH when that is set, else the `date` given (an
example passes its DATE constant), else today; a PDF or SVG carries no creation date.
"""
import argparse
import datetime
import math
import os
import re
import sys
from collections import OrderedDict
from pathlib import Path

import numpy as np


SHEET = (420.0, 297.0)                      # A3 landscape, mm
VIEWS = {"front": ((1, 0, 0), (0, 1, 0)), "left": ((0, -1, 0), (1, 0, 0)), "top": ((0, 0, 1), (0, 1, 0))}
SCALES = (1, 2, 5, 10, 20, 50, 100, 200, 500)
TXT = 2.5                                   # dimension text height, mm
PT = 72 / 25.4                              # points per mm


def sheet_date(date=None):
    """The title-block date as YYYY-MM-DD: SOURCE_DATE_EPOCH (UTC) when it is set, else `date`, else today."""
    sde = os.environ.get("SOURCE_DATE_EPOCH")
    if sde:
        return datetime.datetime.fromtimestamp(int(sde), datetime.timezone.utc).date().isoformat()
    return str(date) if date else datetime.date.today().isoformat()


def save_metadata(out):
    """savefig metadata that leaves the creation date out of a PDF or SVG, so a rebuild writes the same bytes."""
    ext = Path(out).suffix.lower()
    return {"CreationDate": None} if ext == ".pdf" else {"Date": None} if ext == ".svg" else None


# ISO 128 line types: two widths in the ratio 1:2 (0.25 and 0.5 mm, with 0.7 mm for the frame), all black.
HIDDEN = (0, (12, 3))                  # dashes in units of the line width: 12d dash, 3d gap
CHAIN = (0, (24, 3, 0.5, 3))           # long dash, dot: centre lines and cutting planes


def iso_line(w, color, ls):
    """Map a requested width and style to ISO 128: thin 0.25, thick 0.5, frame 0.7; hidden dashed and chain lines thin
    and black (grey hidden lines read as pencil work)."""
    if isinstance(ls, tuple):
        n = len(ls[1]) if len(ls) == 2 and isinstance(ls[1], (tuple, list)) else 0
        return 0.25, "black", (CHAIN if n >= 4 else HIDDEN)
    if ls in ("--", "dashed"):
        return 0.25, "black", HIDDEN
    if ls in ("-.", "dashdot"):
        return 0.25, "black", CHAIN
    w = 0.7 if w >= 0.6 else 0.5 if w >= 0.3 else 0.25
    return w, color, ls


def curve_points(cur, chord=0.002, turn_deg=0.3):
    """Points along an edge curve, spaced by turning angle and chord error, so a large arc prints smooth."""
    import math
    from OCP.GCPnts import GCPnts_TangentialDeflection
    pts = GCPnts_TangentialDeflection(cur, cur.FirstParameter(), cur.LastParameter(), math.radians(turn_deg), chord)
    return [(pts.Value(i + 1).X(), pts.Value(i + 1).Y()) for i in range(pts.NbPoints())]


def axes_of(view):
    v, x = np.array(VIEWS[view][0], float), np.array(VIEWS[view][1], float)
    return v, x, np.cross(v, x)


def hlr(shape, view_dir, xdir, hidden=True, tol=0.1):
    """Visible and hidden 2D polylines (model mm) of a shape seen along view_dir (towards the viewer)."""
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.BRepLib import BRepLib
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    import cadquery as cq
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*view_dir), gp_Dir(*xdir))))
    algo.Update(); algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    out = {"visible": [], "hidden": []}
    groups = {"visible": [h.VCompound(), h.Rg1LineVCompound(), h.OutLineVCompound()],
              "hidden": [h.HCompound(), h.OutLineHCompound()] if hidden else []}
    for kind, comps in groups.items():
        for c in comps:
            if c.IsNull():
                continue
            BRepLib.BuildCurves3d_s(c, 1e-6)
            for e in cq.Shape(c).Edges():
                cur = e._geomAdaptor()
                pts = curve_points(cur)
                if len(pts) > 1:
                    out[kind].append(np.array(pts))
    return out


def box2d(bb, view):
    v, x, y = axes_of(view)
    c = np.array([(a, b, d) for a in (bb.xmin, bb.xmax) for b in (bb.ymin, bb.ymax) for d in (bb.zmin, bb.zmax)])
    return (c @ x).min(), (c @ x).max(), (c @ y).min(), (c @ y).max()


class Sheet:
    """Paper in mm: all drawing primitives go through here."""

    def __init__(self, ax):
        self.ax = ax

    def line(self, pts, w=0.25, color="black", ls="-", z=2):
        p = np.asarray(pts, float)
        w, color, ls = iso_line(w, color, ls)
        self.ax.plot(p[:, 0], p[:, 1], color=color, lw=w * PT, ls=ls, solid_capstyle="butt", zorder=z)

    def text(self, x, y, s, h=TXT, rot=0, ha="center", va="center", weight="normal", color="black", z=5):
        self.ax.text(x, y, s, fontsize=h * PT / 0.72, rotation=rot, ha=ha, va=va, weight=weight, color=color,
                     family="DejaVu Sans", zorder=z)

    def arrow(self, tip, direction, length=2.5, width=0.9):
        d = np.asarray(direction, float); d = d / (np.linalg.norm(d) + 1e-12); n = np.array([-d[1], d[0]])
        t = np.asarray(tip, float)
        tri = np.array([t, t - d * length + n * width / 2, t - d * length - n * width / 2])
        self.ax.fill(tri[:, 0], tri[:, 1], color="black", lw=0, zorder=4)

    def circle(self, c, r, w=0.25, fill=False, color="black", ls="-"):
        from matplotlib.patches import Circle
        self.ax.add_patch(Circle(c, r, fill=fill, fc=color if fill else "none", ec=color, lw=w * PT, ls=ls, zorder=4))


def thin(values, scale, min_gap):
    """Keep coordinates (model mm) that are at least min_gap paper mm apart, always the first and the last."""
    vals = sorted(set(round(v, 1) for v in values))
    if len(vals) < 3:
        return vals
    keep = [vals[0]]
    for v in vals[1:-1]:
        if (v - keep[-1]) / scale >= min_gap and (vals[-1] - v) / scale >= min_gap:
            keep.append(v)
    keep.append(vals[-1])
    return keep


def running_dim(S, horizontal, origin, coords, values, line_pos, ext_from, gap=1.0, skip_last_label=True):
    """ISO 129 running dimension: origin circle at the datum, one dimension line, an arrowhead at each feature,
    the value written along the extension line beside its arrowhead."""
    if len(coords) < 2:
        return
    s = 1 if ext_from > line_pos else -1           # +1: the view lies above (or right of) the dimension line
    if horizontal:
        S.line([(origin, line_pos), (coords[-1], line_pos)], 0.18)
        S.circle((origin, line_pos), 0.9, 0.18)
        for k, (c, v) in enumerate(zip(coords, values)):
            S.line([(c, ext_from - gap * s), (c, line_pos - 1.5 * s)], 0.18)
            if abs(c - origin) > 0.5:
                S.arrow((c, line_pos), (1 if c > origin else -1, 0))
                if not (skip_last_label and k == len(coords) - 1):   # the overall size is the bold dimension (ISO 129: no double dimensions)
                    S.text(c - 0.5, line_pos - 1.2 * s, f"{v:g}", rot=90, ha="center", va="top" if s > 0 else "bottom")
    else:
        S.line([(line_pos, origin), (line_pos, coords[-1])], 0.18)
        S.circle((line_pos, origin), 0.9, 0.18)
        for k, (c, v) in enumerate(zip(coords, values)):
            S.line([(ext_from - gap * s, c), (line_pos - 1.5 * s, c)], 0.18)
            if abs(c - origin) > 0.5:
                S.arrow((line_pos, c), (0, 1 if c > origin else -1))
                if not (skip_last_label and k == len(coords) - 1):
                    S.text(line_pos - 1.2 * s, c - 0.5, f"{v:g}", ha="right" if s > 0 else "left", va="center")


def linear_dim(S, horizontal, a, b, line_pos, ext_from, text, gap=1.0, wide=False):
    """A plain dimension between paper coordinates a and b, extension lines and two arrowheads."""
    s = 1 if ext_from > line_pos else -1
    if horizontal:
        for c in (a, b):
            S.line([(c, ext_from - gap * s), (c, line_pos - 1.5 * s)], 0.18)
        S.line([(a, line_pos), (b, line_pos)], 0.18)
        S.arrow((a, line_pos), (-1, 0)); S.arrow((b, line_pos), (1, 0))
        S.text((a + b) / 2, line_pos + 0.8, text, va="bottom", weight="bold" if wide else "normal")
    else:
        for c in (a, b):
            S.line([(ext_from - gap * s, c), (line_pos - 1.5 * s, c)], 0.18)
        S.line([(line_pos, a), (line_pos, b)], 0.18)
        S.arrow((line_pos, a), (0, -1)); S.arrow((line_pos, b), (0, 1))
        S.text(line_pos - 0.8, (a + b) / 2, text, rot=90, ha="right", weight="bold" if wide else "normal")


def stem(label):
    label = label.split(" | ", 1)[1] if " | " in label else label
    return re.sub(r"(\s+([\d.\-]+|[lrab]))+$", "", label).strip()       # "door 0.1.0", "leg -1 1", "side l" -> stem


def section_faces(shape, axis, pos, v, xax, yax):
    """Outlines (paper axes, model mm) of the faces of `shape` lying in the cutting plane."""
    polys = []
    for f in shape.Faces():
        ctr = np.array(f.Center().toTuple())
        if (abs(ctr[2] - pos) > 0.01) if axis == "z" else (abs(ctr[1] - pos) > 0.01):
            continue
        try:
            nn = np.array(f.normalAt().toTuple())
        except Exception:
            continue
        if abs(abs(nn @ v) - 1) > 1e-3:
            continue
        try:                                      # the wire as one ordered curve (its edges are not consistently oriented)
            pts = np.array([p_.toTuple() for p_ in f.outerWire().positions(np.linspace(0, 1, 240))])
        except Exception:
            continue
        if len(pts) >= 3:
            polys.append(np.c_[pts @ xax, pts @ yax])
    return polys


EVID = {"measured": "M", "stated": "S", "estimated": "E", "typical": "T", "guessed": "G"}


def draw(model, out, title=None, number=None, cfg=None, hidden=True, date=None):
    """Draw a cadanything Model (or one object of it) to `out` (.pdf, .png or .svg). Returns (bbox, parts, scale).
    Library objects face -y; cfg["front"] = "-y" (default) turns them so their front is the FRONT VIEW (the drawing's
    front view looks along -x); use "+x" for models built facing +x. date: the title-block date (see sheet_date)."""
    cfg = dict(cfg or {})
    if cfg.get("front", "-y") == "-y":
        from .model import Model, Part
        m2 = Model(model.name, sources=model.sources, scale=model.scale, object_evidence=dict(model.object_evidence))
        for p in model.parts:
            m2.parts.append(Part(p.label, p.shape.rotate((0, 0, 0), (0, 0, 1), 90), p.material, p.evidence))
        model = m2
    return cad_drawing(model, out, title, number, cfg, hidden, date)


def cad_drawing(model, out, title=None, number=None, cfg=None, hidden=True, date=None):
    import cadquery as cq
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["hatch.linewidth"] = 0.25 * PT          # ISO 128 thin line for hatching
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon, Rectangle
    from .render_fast import view as fast_view
    cfg = cfg or {}
    parts = model.triples()
    func = model.name
    ev_of = {p.label: model.evidence_of(p) for p in model.parts}
    shapes = [(lb, s.val() if hasattr(s, "val") else s, key) for lb, s, key in parts]
    comp = cq.Compound.makeCompound([s for _, s, _ in shapes])
    bb = comp.BoundingBox(tolerance=1e-3)
    title = title or func
    number = number or "CA-" + "".join(c for c in func.upper() if c.isalnum())[:14]
    secs = cfg.get("sections", [])
    dets = cfg.get("details", [])

    # ---------------- scale and layout (paper mm)
    ext = {n: box2d(bb, n) for n in VIEWS}
    W = {n: ext[n][1] - ext[n][0] for n in VIEWS}; H = {n: ext[n][3] - ext[n][2] for n in VIEWS}
    margin = 34.0                                                   # room for the dimensions round a view
    n_sec = len(secs)
    area_w = 255.0
    ratio = next(r for r in SCALES if (W["front"] + W["left"]) / r + 3 * margin + 22 <= area_w
                 and (H["front"] + H["top"]) / r + 3 * margin + 26 <= 262
                 and (W["top"] * (1 + n_sec)) / r + (2 + n_sec) * margin <= area_w)
    fx0 = 20 + margin
    fy0 = 10 + margin + H["top"] / ratio + margin + 22
    org = {"front": (fx0, fy0), "left": (fx0 + W["front"] / ratio + margin + 22, fy0), "top": (fx0, fy0 - margin - 18 - H["top"] / ratio)}

    fig = plt.figure(figsize=(SHEET[0] / 25.4, SHEET[1] / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, SHEET[0]); ax.set_ylim(0, SHEET[1]); ax.set_aspect("equal"); ax.axis("off")
    S = Sheet(ax)
    # ---------------- frame and zones (ISO 5457: 20 mm filing margin left, 10 mm elsewhere)
    S.line([(20, 10), (410, 10), (410, 287), (20, 287), (20, 10)], 0.7)
    for i in range(8):
        x = 20 + i * 390 / 8
        if i:
            S.line([(x, 287), (x, 292)], 0.25); S.line([(x, 10), (x, 5)], 0.25)
        S.text(x + 390 / 16, 289.5, str(i + 1), h=2.5); S.text(x + 390 / 16, 7.5, str(i + 1), h=2.5)
    for j in range(6):
        y = 287 - j * 277 / 6
        if j:
            S.line([(15, y), (20, y)], 0.25); S.line([(410, y), (415, y)], 0.25)
        S.text(17.5, y - 277 / 12, "ABCDEF"[j], h=2.5); S.text(412.5, y - 277 / 12, "ABCDEF"[j], h=2.5)

    def P(view, u, w):
        ox, oy = org[view]
        return ox + (u - ext[view][0]) / ratio, oy + (w - ext[view][2]) / ratio

    # ---------------- views
    lines = {n: hlr(comp, *VIEWS[n], hidden=hidden) for n in VIEWS}
    names = {"front": "FRONT VIEW", "left": "LEFT VIEW", "top": "TOP VIEW"}
    for n in VIEWS:
        for pl in lines[n]["hidden"]:
            S.line([P(n, u, w) for u, w in pl], 0.18, color="#555", ls=(0, (3.5, 1.5)))
        for pl in lines[n]["visible"]:
            S.line([P(n, u, w) for u, w in pl], 0.45)
        x0, y0 = P(n, ext[n][0], ext[n][2]); x1, y1 = P(n, ext[n][1], ext[n][3])
        S.text((x0 + x1) / 2, y1 + 12, names[n], h=3.5, weight="bold")

    # ---------------- dimensions: running from the datum (bottom-left corner) + overall
    part_boxes = [(lb, s.BoundingBox(tolerance=1e-3), key) for lb, s, key in shapes]
    for n in VIEWS:
        us, ws = [], []
        for lb, b, key in part_boxes:
            u0, u1, w0, w1 = box2d(b, n); us += [u0, u1]; ws += [w0, w1]
        u_keep = thin(us, ratio, 4.6); w_keep = thin(ws, ratio, 4.6)          # labels 2.5 mm high need more than 4 mm
        x0, y0 = P(n, ext[n][0], ext[n][2]); x1, y1 = P(n, ext[n][1], ext[n][3])
        running_dim(S, True, x0, [P(n, u, 0)[0] for u in u_keep], [round(u - u_keep[0], 1) for u in u_keep], y0 - 7, y0)
        running_dim(S, False, y0, [P(n, 0, w)[1] for w in w_keep], [round(w - w_keep[0], 1) for w in w_keep], x0 - 7, x0)
        linear_dim(S, True, x0, x1, y0 - 25, y0, f"{round(W[n], 1):g}", wide=True)
        linear_dim(S, False, y0, y1, x0 - 25, x0, f"{round(H[n], 1):g}", wide=True)

    # ---------------- circles seen face on: centre lines and diameter callouts
    for n in VIEWS:
        v, xax, yax = axes_of(n)
        seen = {}
        for lb, s, key in shapes:
            for e in s.Edges():
                try:
                    if e.geomType() != "CIRCLE" or not e.IsClosed():
                        continue
                    nrm = np.array(e.normal().toTuple())
                except Exception:
                    continue
                if abs(nrm @ v) < 0.9998:                    # tilted circles are ellipses here
                    continue
                c = np.array(e.Center().toTuple()); r = e.radius()
                k2 = (round(float(c @ xax), 0), round(float(c @ yax), 0))
                if seen.get(k2, 0) < r:
                    seen[k2] = r
        merged = {}                                             # (nearly) concentric circles: only the largest
        for k2, r in sorted(seen.items(), key=lambda kv: -kv[1]):
            if all(math.hypot(k2[0] - c_[0], k2[1] - c_[1]) / ratio > 1.0 for c_ in merged):
                merged[k2] = r
        seen, called = merged, []
        count = {}
        for k2, r in seen.items():
            count[round(2 * r, 1)] = count.get(round(2 * r, 1), 0) + 1
        done = set()
        for (cu, cw), r in list(seen.items())[:16]:
            px, py = P(n, cu, cw); rp = r / ratio
            if rp < 0.35:
                continue
            for d in ((1, 0), (0, 1)):
                S.line([(px - d[0] * (rp + 1.5), py - d[1] * (rp + 1.5)), (px + d[0] * (rp + 1.5), py + d[1] * (rp + 1.5))], 0.13,
                       ls=(0, (8, 1.5, 1, 1.5)))
            dia = round(2 * r, 1)
            if dia in done:
                continue
            done.add(dia)
            # the callout text goes OUTSIDE the view, in a column right of it, on the first free row (ISO 129: no
            # annotation over the drawing's lines or over another annotation)
            label_ = (f"{count[dia]}x " if count[dia] > 1 else "") + f"Ø{dia:g}"
            vx0, vy0 = P(n, ext[n][0], ext[n][2]); vx1, vy1 = P(n, ext[n][1], ext[n][3])
            col_x = vx1 + 6.0
            tip = (px + rp * 0.7071, py + rp * 0.7071)
            ty = min(max(tip[1] + 4.0, vy0 + 2), vy1 + 8)
            wlab = 0.62 * TXT * len(label_) + 1.0
            for _ in range(40):
                box_ = (col_x, ty, col_x + wlab, ty + 3.2)
                if all(box_[2] <= a_[0] or a_[2] <= box_[0] or box_[3] <= a_[1] or a_[3] <= box_[1] for a_ in called):
                    break
                ty += 3.6
            called.append(box_)
            S.line([tip, (col_x - 1.0, ty + 1.2), (col_x + wlab, ty + 1.2)], 0.18, color="#222"); S.arrow(tip, (tip[0] - col_x, tip[1] - ty - 1.2), 2.0, 0.8)
            S.text(col_x, ty + 1.6, label_, ha="left", va="bottom")

    # ---------------- sections: cut, hatch the cut faces, label, mark the cutting plane on the front view
    free_x = org["top"][0] + W["top"] / ratio + margin
    sec_views = {}
    for letter, axis, pos in secs:
        view = "top" if axis == "z" else "left"
        if axis == "z":
            keep = bx_(bb.xmin - 10, bb.xmax + 10, bb.ymin - 10, bb.ymax + 10, bb.zmin - 10, pos)
        else:
            keep = bx_(bb.xmin - 10, bb.xmax + 10, pos, bb.ymax + 10, bb.zmin - 10, bb.zmax + 10)
        cut_parts = []
        for lb, s, key in shapes:
            try:
                c = s.intersect(keep)
                if c.Volume() > 1e-6:
                    cut_parts.append((lb, c, key))
            except Exception:
                pass
        if not cut_parts:
            continue
        ccomp = cq.Compound.makeCompound([c for _, c, _ in cut_parts])
        sl = hlr(ccomp, *VIEWS[view], hidden=False)
        e2 = box2d(bb, view)
        ox = free_x
        oy = org["top"][1] if axis == "z" else org["left"][1]
        if axis == "y":
            ox = org["left"][0] + W["left"] / ratio + margin
        v, xax, yax = axes_of(view)

        def Q(u, w, ox=ox, oy=oy, e2=e2):
            return ox + (u - e2[0]) / ratio, oy + (w - e2[2]) / ratio
        polys = section_faces(ccomp, axis, pos, v, xax, yax)
        for poly in polys:
            thick = min(np.ptp(poly[:, 0]), np.ptp(poly[:, 1])) / ratio
            if thick < 1.5:                                  # thin sections are filled solid (ISO 128-50)
                ax.add_patch(Polygon([Q(u, w) for u, w in poly], closed=True, fill=True, fc="black", lw=0, zorder=1))
            else:
                ax.add_patch(Polygon([Q(u, w) for u, w in poly], closed=True, fill=False, hatch="//////", lw=0, ec="black", zorder=1))
        for pl in sl["visible"]:
            S.line([Q(u, w) for u, w in pl], 0.45)
        sx1, sy1 = Q(e2[1], e2[3])
        S.text((ox + sx1) / 2, sy1 + 5, f"SECTION {letter}-{letter}", h=3.5, weight="bold")
        sec_views[letter] = (view, Q, sl, polys)
        if axis == "z":
            y = P("front", 0, pos)[1]; xa, xb = P("front", ext["front"][0], 0)[0] - 5, P("front", ext["front"][1], 0)[0] + 5
            S.line([(xa, y), (xb, y)], 0.13, ls=(0, (10, 2, 1, 2)))
            for xe, d in ((xa, 1), (xb, -1)):
                S.line([(xe, y), (xe + 4 * d, y)], 0.7)
                S.line([(xe, y), (xe, y - 6)], 0.25); S.arrow((xe, y - 6), (0, -1)); S.text(xe - 4 * d, y - 9, letter, h=3.5, weight="bold")
        else:
            x = P("front", pos, 0)[0]; ya, yb = P("front", 0, ext["front"][2])[1] - 5, P("front", 0, ext["front"][3])[1] + 5
            S.line([(x, ya), (x, yb)], 0.13, ls=(0, (10, 2, 1, 2)))
            for ye, d in ((ya, 1), (yb, -1)):
                S.line([(x, ye), (x, ye + 4 * d)], 0.7)
                S.line([(x, ye), (x - 6, ye)], 0.25); S.arrow((x - 6, ye), (-1, 0)); S.text(x - 4.5, ye + 3 * d, letter, h=3.5, weight="bold")
        free_x = sx1 + margin

    # ---------------- parts list (grouped, with quantities) and balloons on the front view
    groups = OrderedDict()
    for lb, s, key in shapes:
        b = s.BoundingBox(tolerance=1e-3)
        g = (stem(lb), f"{b.xlen:.0f} x {b.ylen:.0f} x {b.zlen:.0f}", key)
        groups.setdefault(g, []).append((lb, b))
    finish = cfg.get("finish", {})
    bx0, by1 = 291.0, 280.0
    S.text(bx0, by1, "PARTS LIST", h=3.5, ha="left", weight="bold")
    cols = (bx0, bx0 + 8, bx0 + 15, bx0 + 50, bx0 + 80, bx0 + 108)
    y = by1 - 5.5
    for c, h_ in zip(cols, ("ITEM", "QTY", "DESCRIPTION", "SIZE x y z", "FINISH", "EV.")):
        S.text(c, y, h_, h=1.9, ha="left", weight="bold")
    S.line([(bx0, y - 1.8), (408, y - 1.8)], 0.25)
    rows_h = min(3.4, 95 / max(len(groups), 1))
    used = []
    for i, ((st, size, key), members) in enumerate(groups.items(), start=1):
        y -= rows_h
        evs = {EVID.get(getattr(ev_of.get(m_[0]), "status", None), "-") for m_ in members}
        for c, val in zip(cols, (str(i), str(len(members)), st[:22], size, str(finish.get(key, key))[:16], "/".join(sorted(evs)))):
            S.text(c, y, val, h=min(1.9, rows_h * 0.58), ha="left")
        lb, b = members[0]
        u0, u1, w0, w1 = box2d(b, "front")
        used.append((i, (u0 + u1) / 2, (w0 + w1) / 2))
    S.line([(bx0, y - 1.8), (408, y - 1.8)], 0.25)
    plist_bottom = y - 4
    fxa, fya = P("front", ext["front"][1], ext["front"][2]); fyb = P("front", 0, ext["front"][3])[1]
    for j, (i, cu, cw) in enumerate(sorted(used, key=lambda t: t[2])):
        yb = fya + (fyb - fya) * (j + 0.5) / len(used)
        xb = fxa + 13 + (j % 2) * 5.5
        tip = P("front", cu, cw)
        S.line([tip, (xb - 2.2, yb)], 0.13, color="#555")
        S.circle(tip, 0.45, 0.13, fill=True)
        S.circle((xb, yb), 2.2, 0.25)
        S.text(xb, yb, str(i), h=2.2)

    # ---------------- details: region circled on its parent, magnified copy with its own dimensions
    det_top = plist_bottom - 4
    det_x1 = 404.0
    for letter, src, (u0, u1, w0, w1), k in dets:
        if src in sec_views:
            view, Q, sl, polys = sec_views[src]
        else:
            view, sl, polys = src, lines[src], []
            Q = (lambda v_: (lambda u, w: P(v_, u, w)))(src)
        a, b = Q(u0, w0), Q(u1, w1)
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; rr = math.hypot(b[0] - a[0], b[1] - a[1]) / 2 + 1.0
        S.circle((cx, cy), rr, 0.25, ls=(0, (8, 1.5, 1, 1.5))); S.text(cx + rr * 0.8 + 2, cy + rr * 0.8 + 2, letter, h=3.5, weight="bold")
        dw, dh = (u1 - u0) * k, (w1 - w0) * k
        dx0, dy0 = det_x1 - dw, det_top - 10 - dh
        Rp = lambda u, w: (dx0 + (u - u0) * k, dy0 + (w - w0) * k)
        clip = Rectangle(Rp(u0, w0), dw, dh, transform=ax.transData)
        for poly in polys:
            pg = Polygon([Rp(u, w) for u, w in poly], closed=True, fill=False, hatch="////", lw=0, ec="black", zorder=1)
            ax.add_patch(pg); pg.set_clip_path(clip)
        for pl in sl["visible"]:
            m = (pl[:, 0] >= u0 - 2) & (pl[:, 0] <= u1 + 2) & (pl[:, 1] >= w0 - 2) & (pl[:, 1] <= w1 + 2)
            if m.any():
                art = ax.plot(*zip(*[Rp(u, w) for u, w in pl]), color="black", lw=0.5 * PT, zorder=2)[0]
                art.set_clip_path(clip)
        pts = np.concatenate(sl["visible"]) if sl["visible"] else np.zeros((0, 2))
        inside = pts[(pts[:, 0] >= u0) & (pts[:, 0] <= u1) & (pts[:, 1] >= w0) & (pts[:, 1] <= w1)]
        if len(inside):
            uk = thin(inside[:, 0], 1 / k, 3.2); wk = thin(inside[:, 1], 1 / k, 3.2)
            yb_ = dy0 - 3; xl_ = dx0 - 3
            running_dim(S, True, Rp(uk[0], 0)[0], [Rp(u, 0)[0] for u in uk], [round(u - uk[0], 1) for u in uk], yb_ - 4, dy0)
            running_dim(S, False, Rp(0, wk[0])[1], [Rp(0, w)[1] for w in wk], [round(w - wk[0], 1) for w in wk], xl_ - 4, dx0)
        S.text(dx0 + dw / 2, dy0 + dh + 4, f"DETAIL {letter} (" + (f"{k:g}:1" if k >= 1 else f"1:{1 / k:g}") + ")", h=3.5, weight="bold")
        det_top = dy0 - 26

    # ---------------- notes (general + the object's own)
    notes = ["Dimensions in mm. Running dimensions start at the datum edge (origin circle).",
             "General tolerances ISO 2768-mK unless stated.",
             "Break sharp edges 0.3-0.5 x 45°; fillets as modelled.",
             ("Hidden edges dashed. " if hidden else "Hidden edges not shown. ") + "First-angle projection.",
             "Model-derived drawing (CAD-Anything): CadQuery model, OpenCascade hidden-line removal.",
             "EV.: M measured, S stated, E estimated, T typical size, G guessed (see the evidence table)."] + \
            ([f"Scale from known sizes: {model.scale.scale:.4g} mm/unit +/- {100 * model.scale.rel_sigma:.1f} % "
              f"({len(model.scale.used)} refs, {len(model.scale.checks)} hold-out checks "
              f"{'passed' if model.scale.passed else 'NOT passed'})."] if getattr(model, "scale", None) else []) + \
            list(cfg.get("notes", []))
    ny = min(det_top + 8, 112.0)
    S.text(bx0, ny, "NOTES", h=3.5, ha="left", weight="bold")
    for k_, nt in enumerate(notes, start=1):
        words, line_, out_lines = nt.split(), "", []
        for wd in words:
            if len(line_) + len(wd) + 1 > 60:
                out_lines.append(line_); line_ = wd
            else:
                line_ = (line_ + " " + wd).strip()
        out_lines.append(line_)
        for j, ln in enumerate(out_lines):
            ny -= 3.2
            S.text(bx0, ny, (f"{k_}. " if j == 0 else "    ") + ln, h=2.0, ha="left")

    # ---------------- shaded iso view in the free space right of the left view
    from .materials import MATERIALS
    saved = {}
    for key, rgbv in cfg.get("colours", {}).items():
        saved[key] = MATERIALS.get(key)
        MATERIALS[key] = dict(MATERIALS.get(key, {"kind": "plain"}), rgb=tuple(rgbv))
    img, zb, _ids, _span = fast_view(model, -50, 25, 480, return_buffers=True)
    for key, old in saved.items():
        if old is None:
            MATERIALS.pop(key, None)
        else:
            MATERIALS[key] = old
    zb = np.where(np.isfinite(zb), zb, -1e9)
    alpha = (zb > -1e8).astype(float)
    iso_x0 = org["left"][0] + W["left"] / ratio + 14
    if cfg.get("iso"):                          # explicit place (x0, y0, size) in paper mm, e.g. beside a vertical section
        ix, iy, isz = cfg["iso"]
        ax.imshow(np.dstack([img, alpha]), extent=(ix, ix + isz, iy, iy + isz), zorder=1)
        rows = np.where(alpha.max(axis=1) > 0)[0]
        top = iy + isz * (1 - rows.min() / alpha.shape[0]) if len(rows) else iy + isz
        S.text(ix + isz / 2, top + 3, "ISOMETRIC (shaded)", h=2.5, weight="bold")
    elif not any(a_ == "y" for _, a_, _ in secs) and iso_x0 + 50 < 285:
        ax.imshow(np.dstack([img, alpha]), extent=(iso_x0, iso_x0 + 50, fy0 + 10, fy0 + 60), zorder=1)
        S.text(iso_x0 + 25, fy0 + 62, "ISOMETRIC (shaded)", h=2.5, weight="bold")

    # ---------------- title block (ISO 7200 fields) with the first-angle symbol
    tx0, ty0, tx1, ty1 = 291.0, 10.0, 410.0, 52.0
    S.line([(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1), (tx0, ty0)], 0.7)
    for yy in (21, 31, 42):
        S.line([(tx0, yy), (tx1, yy)], 0.25)
    for xx, y0_, y1_ in ((331, ty0, 31), (371, ty0, 42), (351, 31, 42)):
        S.line([(xx, y0_), (xx, y1_)], 0.25)
    lab = lambda x, y, t: S.text(x, y, t, h=1.7, ha="left", color="#555")
    lab(tx0 + 1.5, 50, "TITLE"); S.text(tx0 + 1.5, 46, title, h=3.5, ha="left", weight="bold")
    lab(tx0 + 1.5, 40, "DRAWING NUMBER"); S.text(tx0 + 1.5, 35, number, h=2.8, ha="left")
    lab(352, 40, "SCALE"); S.text(361, 35, f"1:{ratio}", h=3.0)
    lab(372, 40, "SHEET / SIZE"); S.text(390, 35, "1/1   A3", h=2.8)
    lab(tx0 + 1.5, 29, "DRAWN"); S.text(tx0 + 1.5, 24.5, "CAD-Anything", h=2.1, ha="left")
    lab(332, 29, "DATE"); S.text(332, 24.5, sheet_date(date), h=2.1, ha="left")
    lab(372, 29, "UNITS / TOLERANCES"); S.text(372, 24.5, "mm / ISO 2768-mK", h=2.1, ha="left")
    lab(tx0 + 1.5, 19, "SOURCE")
    src_txt = ", ".join(s_.get("file", "") for s_ in (model.sources or [])) or func
    S.text(tx0 + 1.5, 14.5, src_txt if len(src_txt) <= 34 else src_txt[:33] + "…",
           h=min(1.8, 48.0 / max(min(len(src_txt), 34), 1)), ha="left")
    lab(332, 19, "OVERALL  x  y  z"); S.text(332, 14.5, f"{bb.xlen:.0f} x {bb.ylen:.0f} x {bb.zlen:.0f}", h=2.1, ha="left")
    lab(372, 19, "PROJECTION")
    sx, sy = 376, 14.5
    S.line([(sx, sy - 2.0), (sx + 8, sy - 3.8), (sx + 8, sy + 3.8), (sx, sy + 2.0), (sx, sy - 2.0)], 0.25)
    S.line([(sx - 1.5, sy), (sx + 9.5, sy)], 0.13, ls=(0, (6, 1, 1, 1)))
    S.circle((sx + 19, sy), 3.8, 0.25); S.circle((sx + 19, sy), 2.0, 0.25)
    S.line([(sx + 14, sy), (sx + 24, sy)], 0.13, ls=(0, (6, 1, 1, 1))); S.line([(sx + 19, sy - 5), (sx + 19, sy + 5)], 0.13, ls=(0, (6, 1, 1, 1)))
    fig.savefig(out, dpi=200, metadata=save_metadata(out))
    plt.close(fig)
    return bb, len(shapes), ratio


def bx_(x0, x1, y0, y1, z0, z1):
    import cadquery as cq
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def photo_drawing(image, out, crop=None, dims=(), notes=(), title=""):
    from PIL import Image
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["hatch.linewidth"] = 0.25 * PT          # ISO 128 thin line for hatching
    import matplotlib.pyplot as plt
    im = Image.open(image)
    if crop:
        im = im.crop(crop)
    w, h = im.size
    fig = plt.figure(figsize=(10, 10 * h / w + 0.6))
    ax = fig.add_axes([0, 0, 1, h / (h + 0.06 * w)]); ax.imshow(im); ax.axis("off")
    for d in dims:
        x1, y1, x2, y2, text = d
        ax.annotate("", (x1, y1), (x2, y2), arrowprops=dict(arrowstyle="<|-|>", lw=1.6, color="#ffdd00", shrinkA=0, shrinkB=0))
        ax.annotate("", (x1, y1), (x2, y2), arrowprops=dict(arrowstyle="<|-|>", lw=0.8, color="#d00000", shrinkA=0, shrinkB=0))
        ang = math.degrees(math.atan2(-(y2 - y1), x2 - x1))
        ang = ang - 180 if ang > 90 else ang + 180 if ang < -90 else ang
        ax.text((x1 + x2) / 2, (y1 + y2) / 2, text, rotation=ang, ha="center", va="center", fontsize=9, color="#a00000",
                bbox=dict(fc="white", ec="#a00000", lw=0.5, pad=1.5, alpha=0.9))
    for x, y, text in notes:
        ax.plot([x], [y], "o", ms=4, color="#d00000")
        ax.text(x + 8, y - 8, text, fontsize=8, color="#111", bbox=dict(fc="white", ec="#666", lw=0.4, pad=1.5, alpha=0.9))
    fig.text(0.01, 0.995, title or Path(image).name, va="top", fontsize=10)
    fig.savefig(out, dpi=150, metadata=save_metadata(out))
    plt.close(fig)
