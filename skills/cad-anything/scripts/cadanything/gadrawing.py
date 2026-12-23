"""General-arrangement drawings of large, curved assemblies (a car, a machine, a room): A3 sheets with ISO 5457
frames and ISO 7200 title blocks, first-angle or labelled views, silhouettes of curved surfaces, named feature
dimensions laid out so that no text, arrow or line of one annotation runs over another, centre lines, ground lines,
sections and detail views, notes and a parts table. A drawing set is several sheets in one PDF.
Place every view of a sheet first, then annotate: an annotation only avoids what is already on the sheet.

    from cadanything.gadrawing import DrawingSet, VIEW_DIRS
    ds = DrawingSet("Hatchback", "PL-002", scale=25)
    sh = ds.sheet("GENERAL ARRANGEMENT")
    side = sh.view("SIDE VIEW (LEFT)", shape, "left_side", at=(40, 170))
    side.dim((x_rear_axle, 0, 0), (x_front_axle, 0, 0), side="below", label="WHEELBASE {v:.0f}")
    ...
    ds.save("out/drawings/PL-002_car.pdf")      # also PL-002_car_1.png, _2.png ... to look at

Views are defined in the model's own frame by `VIEW_DIRS` (name -> (toward-viewer direction, paper-right
direction)); add your own. Silhouettes come from hidden-line removal on the tessellated shape (OpenCascade
HLRBRep_PolyAlgo), which keeps the outline of smooth lofts that exact HLR can lose; `exact=True` uses the exact
algorithm (sharper arcs on prismatic parts). Sizes printed by the drawing are measured on the shape's mesh, never on
loose B-spline bounding boxes.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from .drawing import sheet_date

A3 = (420.0, 297.0)
TXT = 2.5
PT = 72 / 25.4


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
VIEW_DIRS = {
    # name: (direction toward the viewer, paper-right direction), model frame x forward, y left, z up
    "left_side": ((0, 1, 0), (-1, 0, 0)),       # the left side, front pointing left on the paper
    "right_side": ((0, -1, 0), (1, 0, 0)),
    "front": ((1, 0, 0), (0, 1, 0)),            # looking at the front: the car's left on the paper's right
    "rear": ((-1, 0, 0), (0, -1, 0)),
    "top": ((0, 0, 1), (-1, 0, 0)),             # plan, front pointing left (paper up = the car's right)
    "bottom": ((0, 0, -1), (-1, 0, 0)),
}


# ------------------------------------------------------------------------------------------------ geometry
def mesh_extent(shape, tol=0.5):
    """True (min, max) xyz of a shape, from its tessellation (B-spline bounding boxes can be loose)."""
    from .mesh import triangles
    V, F = triangles(shape, tol, 0.3)
    return V.min(0), V.max(0)


def project_lines(shape, view_dir, xdir, hidden=False, exact=False, deflection=0.6):
    """2D polylines (model mm, paper axes) of what a viewer sees along -view_dir: {"visible": [...], "hidden": [...],
    "outline": [...]} (outline = silhouettes of smooth surfaces)."""
    from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.GCPnts import GCPnts_QuasiUniformDeflection
    from OCP.BRepLib import BRepLib
    import cadquery as cq
    proj = HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*view_dir), gp_Dir(*xdir)))
    if exact:
        from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
        algo = HLRBRep_Algo(); algo.Add(shape.wrapped); algo.Projector(proj); algo.Update(); algo.Hide()
        h = HLRBRep_HLRToShape(algo)
    else:
        from OCP.BRepMesh import BRepMesh_IncrementalMesh
        from OCP.HLRBRep import HLRBRep_PolyAlgo, HLRBRep_PolyHLRToShape
        BRepMesh_IncrementalMesh(shape.wrapped, deflection, False, 0.35, True)
        algo = HLRBRep_PolyAlgo(); algo.Load(shape.wrapped); algo.Projector(proj); algo.Update()
        h = HLRBRep_PolyHLRToShape(); h.Update(algo)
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
                    pts = curve_points(cur)
                    if len(pts) > 1:
                        out[kind].append(np.array(pts))
                except Exception:
                    continue
    return out


def section_outline(shape, origin, normal, xdir):
    """Polygons (paper axes, model mm) where the plane (origin, normal) cuts the shape (one per closed loop)."""
    import cadquery as cq
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
    from OCP.gp import gp_Pln, gp_Pnt, gp_Dir
    n = np.asarray(normal, float); n /= np.linalg.norm(n)
    x = np.asarray(xdir, float); y = np.cross(n, x)
    sec = BRepAlgoAPI_Section(shape.wrapped, gp_Pln(gp_Pnt(*origin), gp_Dir(*n)), True)
    sec.Build()
    edges = cq.Shape(sec.Shape()).Edges()
    pts_all = []
    for e in edges:
        try:
            ps = np.array([p.toTuple() for p in e.positions(np.linspace(0, 1, 24))])
            pts_all.append(np.c_[ps @ x, ps @ y])
        except Exception:
            pass
    return pts_all


def section_polygons(shape, axis, pos, xdir, ydir, slab=0.4):
    """Closed outlines (paper axes, model mm) of the shape cut by the plane `axis` = pos ("x", "y" or "z"): the faces
    of the shape's common with a thin slab that lie in the plane."""
    import cadquery as cq
    big = 1e5
    lo = {"x": (pos - slab / 2, -big, -big), "y": (-big, pos - slab / 2, -big), "z": (-big, -big, pos - slab / 2)}[axis]
    size = {"x": (slab, 2 * big, 2 * big), "y": (2 * big, slab, 2 * big), "z": (2 * big, 2 * big, slab)}[axis]
    k = "xyz".index(axis)
    out = []
    solids = shape.Solids() if hasattr(shape, "Solids") else [shape]
    box = cq.Solid.makeBox(*size, cq.Vector(*lo))
    for so in solids:
        try:
            c = so.intersect(box)
        except Exception:
            continue
        for f in c.Faces():
            ctr = np.array(f.Center().toTuple())
            if abs(ctr[k] - (pos - slab / 2)) > 1e-3 and abs(ctr[k] - (pos + slab / 2)) > 1e-3:
                continue
            if abs(ctr[k] - (pos - slab / 2)) > 1e-3:
                continue                                # one of the two slab faces is enough
            try:
                pts = np.array([q.toTuple() for q in f.outerWire().positions(np.linspace(0, 1, 300))])
            except Exception:
                continue
            out.append(np.c_[pts @ np.asarray(xdir, float), pts @ np.asarray(ydir, float)])
    return out


# ------------------------------------------------------------------------------------------------ layout
class Layout:
    """Occupied rectangles (paper mm). Every annotation asks for its space first; none may overlap another."""

    def __init__(self):
        self.rects = []

    @staticmethod
    def _hit(a, b, pad):
        return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])

    def free(self, r, pad=0.6):
        return all(not self._hit(r, q, pad) for q in self.rects)

    def add(self, r):
        self.rects.append(tuple(map(float, r)))


def text_box(x, y, s, h, ha="center", va="center", rot=0):
    w = 0.62 * h * max(1, len(s)) + 0.4
    hh = h * 1.15
    if rot % 180 == 90:
        w, hh = hh, w
    x0 = {"left": x, "center": x - w / 2, "right": x - w}[ha]
    y0 = {"bottom": y, "center": y - hh / 2, "top": y - hh}[va]
    return (x0, y0, x0 + w, y0 + hh)


# ------------------------------------------------------------------------------------------------ sheets and views
class View:
    def __init__(self, sheet, title, shape, name, at, scale, hidden=False, exact=False, line_w=0.5):
        self.sheet, self.title, self.name = sheet, title, name
        self.dir, self.xdir = (np.array(v, float) for v in VIEW_DIRS[name])
        self.ydir = np.cross(self.dir, self.xdir)
        self.scale = scale
        lo, hi = mesh_extent(shape)
        corners = np.array([(a, b, c) for a in (lo[0], hi[0]) for b in (lo[1], hi[1]) for c in (lo[2], hi[2])])
        self.u0, self.u1 = (corners @ self.xdir).min(), (corners @ self.xdir).max()
        self.w0, self.w1 = (corners @ self.ydir).min(), (corners @ self.ydir).max()
        self.at = at                                  # paper position of (u0, w0)
        self.lines = project_lines(shape, self.dir, self.xdir, hidden=hidden, exact=exact)
        self.tiers = {"below": 0, "above": 0, "left": 0, "right": 0}
        self.own = []                                 # this view's own annotations (its extension lines may cross them)
        self.lw = line_w

    def P(self, p):
        p = np.asarray(p, float)
        return (self.at[0] + (p @ self.xdir - self.u0) / self.scale, self.at[1] + (p @ self.ydir - self.w0) / self.scale)

    def Puw(self, u, w):
        return (self.at[0] + (u - self.u0) / self.scale, self.at[1] + (w - self.w0) / self.scale)

    @property
    def box(self):
        a = self.Puw(self.u0, self.w0); b = self.Puw(self.u1, self.w1)
        return (a[0], a[1], b[0], b[1])

    def draw(self):
        S = self.sheet
        for pl in self.lines["hidden"]:
            S.line([self.Puw(u, w) for u, w in pl], 0.18, color="#666", ls=(0, (3.5, 1.5)), z=1)
        for kind in ("visible", "outline"):
            for pl in self.lines[kind]:
                S.line([self.Puw(u, w) for u, w in pl], self.lw if kind == "outline" else self.lw * 0.75, z=2)
        x0, y0, x1, y1 = self.box
        r = (x0 - 1, y0 - 1, x1 + 1, y1 + 1)
        S.layout.add(r); self.own.append(r)
        S.label_above((x0 + x1) / 2, y1, self.title)

    # -------------------------------------------------------------- annotations
    def dim(self, p1, p2, side="below", label="{v:.0f}", value=None, tier=None, gap=1.5):
        """A linear dimension between two model points, measured along the paper axis of `side` (below/above:
        horizontal; left/right: vertical), on the first tier outside the view where its text and line are free."""
        S = self.sheet
        a, b = self.P(p1), self.P(p2)
        horiz = side in ("below", "above")
        v = value if value is not None else abs((np.asarray(p2) - np.asarray(p1)) @ (self.xdir if horiz else self.ydir))
        txt = label.format(v=v)
        x0, y0, x1, y1 = self.box
        sgn = -1 if side in ("below", "left") else 1
        base = (y0 if side == "below" else y1) if horiz else (x0 if side == "left" else x1)
        k = self.tiers[side] if tier is None else tier
        for _ in range(12):
            pos = base + sgn * (8 + 7 * k)
            if horiz:
                ca, cb = sorted((a[0], b[0]))
                inside = (cb - ca) > 0.62 * TXT * len(txt) + 6
                tx = (ca + cb) / 2 if inside else cb + 2.5 + 0.31 * TXT * len(txt)
                tb = text_box(tx, pos + 0.6, txt, TXT, "center", "bottom")
                line_r = (ca - 0.5, pos - 0.5, cb + 0.5, pos + 0.5)
            else:
                ca, cb = sorted((a[1], b[1]))
                inside = (cb - ca) > 0.62 * TXT * len(txt) + 6
                ty = (ca + cb) / 2 if inside else cb + 2.5 + 0.31 * TXT * len(txt)
                tb = text_box(pos - 0.6, ty, txt, TXT, "right", "center", rot=90)
                line_r = (pos - 0.5, ca - 0.5, pos + 0.5, cb + 0.5)
            # the extension lines' runs outside this view must be free too
            exts = []
            for c in (a, b):
                if horiz:
                    e0 = y0 if sgn < 0 else y1
                    exts.append((c[0] - 0.2, min(e0, pos), c[0] + 0.2, max(e0, pos)))
                else:
                    e0 = x0 if sgn < 0 else x1
                    exts.append((min(e0, pos), c[1] - 0.2, max(e0, pos), c[1] + 0.2))
            mine = [q for q in S.layout.rects if q in self.own]
            others = Layout(); others.rects = [q for q in S.layout.rects if q not in mine]
            inside_frame = all(21 <= r_[0] and r_[2] <= S.size[0] - 11 and 11 <= r_[1] and r_[3] <= S.size[1] - 11 for r_ in (tb, line_r))
            if not inside_frame:
                print(f"[gadrawing] {txt}: no free place on the {side} of {self.title}; placed on tier {k - 1}")
                k -= 1
                pos = base + sgn * (8 + 7 * k)
                break
            if S.layout.free(tb) and S.layout.free(line_r, pad=0.2) and all(others.free(e, pad=0.1) for e in exts):
                break
            k += 1
        if tier is None:
            self.tiers[side] = max(self.tiers[side], k + 1)
        # extension lines from the feature, a short gap, past the dimension line by 1.5 mm
        if horiz:
            for c in (a, b):
                start = c[1] + sgn * gap
                S.line([(c[0], start), (c[0], pos + sgn * 1.5)], 0.18)
            S.line([(ca, pos), (cb, pos)], 0.18)
            if inside:
                S.arrow((ca, pos), (-1, 0)); S.arrow((cb, pos), (1, 0))
            else:
                S.line([(ca - 4, pos), (ca, pos)], 0.18); S.line([(cb, pos), (cb + 4, pos)], 0.18)
                S.arrow((ca, pos), (1, 0)); S.arrow((cb, pos), (-1, 0))
            S.text(tx, pos + 0.6, txt, va="bottom")
        else:
            for c in (a, b):
                S.line([(c[0] + sgn * gap, c[1]), (pos + sgn * 1.5, c[1])], 0.18)
            S.line([(pos, ca), (pos, cb)], 0.18)
            if inside:
                S.arrow((pos, ca), (0, -1)); S.arrow((pos, cb), (0, 1))
            else:
                S.line([(pos, ca - 4), (pos, ca)], 0.18); S.line([(pos, cb), (pos, cb + 4)], 0.18)
                S.arrow((pos, ca), (0, 1)); S.arrow((pos, cb), (0, -1))
            S.text(pos - 0.6, ty, txt, rot=90, ha="right")
        S.layout.add(tb); S.layout.add(line_r)
        self.own += [tb, line_r]
        return v

    def centreline(self, p, axis="v", length_mm=None, ext=4.0):
        """A chain line through a model point: vertical ("v") or horizontal ("h") on the paper, across the view."""
        x0, y0, x1, y1 = self.box
        c = self.P(p)
        if axis == "v":
            self.sheet.line([(c[0], y0 - ext), (c[0], y1 + ext)], 0.13, ls=(0, (9, 1.5, 1.5, 1.5)), z=3)
        else:
            self.sheet.line([(x0 - ext, c[1]), (x1 + ext, c[1])], 0.13, ls=(0, (9, 1.5, 1.5, 1.5)), z=3)

    def cross(self, p, r_mm):
        c = self.P(p); r = r_mm / self.scale + 1.5
        for d in ((1, 0), (0, 1)):
            self.sheet.line([(c[0] - d[0] * r, c[1] - d[1] * r), (c[0] + d[0] * r, c[1] + d[1] * r)], 0.13, ls=(0, (6, 1.2, 1.2, 1.2)), z=3)

    def ground(self, z=0.0, over=8.0):
        x0, y0, x1, y1 = self.box
        y = self.Puw(0, z)[1] if abs(self.ydir[2]) > 0.5 else y0
        self.sheet.line([(x0 - over, y), (x1 + over, y)], 0.5, z=3)
        for k in range(int((x1 - x0 + 2 * over) / 3)):          # ground hatching under the line
            xx = x0 - over + 1.5 + 3 * k
            self.sheet.line([(xx, y), (xx - 1.6, y - 1.6)], 0.13, z=3)
        r = (x0 - over, y - 2, x1 + over, y)
        self.sheet.layout.add(r); self.own.append(r)

    def callout(self, p, text, toward=(1, 1)):
        """A leader from a model point to a free spot, with the text at its end."""
        S = self.sheet
        tip = np.array(self.P(p)); d = np.array(toward, float); d /= np.linalg.norm(d)
        for L in np.arange(8, 60, 3):
            knee = tip + d * L
            tb = text_box(knee[0] + (1 if d[0] >= 0 else -1), knee[1] + 0.5, text, TXT * 0.9,
                          "left" if d[0] >= 0 else "right", "bottom")
            if S.layout.free(tb):
                break
        end = knee + np.array([(1 if d[0] >= 0 else -1) * (0.62 * TXT * 0.9 * len(text) + 1), 0])
        S.line([tip, knee, end], 0.18); S.circle(tip, 0.45, 0.13, fill=True)
        S.text(knee[0] + (1 if d[0] >= 0 else -1), knee[1] + 0.5, text, h=TXT * 0.9, ha="left" if d[0] >= 0 else "right", va="bottom")
        S.layout.add(tb)


class Sheet:
    def __init__(self, ds, title, size=A3):
        import matplotlib
        matplotlib.use("Agg")
        matplotlib.rcParams["hatch.linewidth"] = 0.25 * PT          # ISO 128 thin line for hatching
        import matplotlib.pyplot as plt
        self.ds, self.title, self.size = ds, title, size
        self.fig = plt.figure(figsize=(size[0] / 25.4, size[1] / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, size[0]); self.ax.set_ylim(0, size[1]); self.ax.set_aspect("equal"); self.ax.axis("off")
        self.layout = Layout()
        self.views = []
        self._frame()
        self.layout.add((size[0] - 129.0 - 1, 10.0, size[0] - 10.0, 53.0))    # the title block's place, from the start

    # primitives
    def line(self, pts, w=0.25, color="black", ls="-", z=2):
        p = np.asarray(pts, float)
        w, color, ls = iso_line(w, color, ls)
        self.ax.plot(p[:, 0], p[:, 1], color=color, lw=w * PT, ls=ls, solid_capstyle="butt", zorder=z)

    def text(self, x, y, s, h=TXT, rot=0, ha="center", va="center", weight="normal", color="black", z=6):
        self.ax.text(x, y, s, fontsize=h * PT / 0.72, rotation=rot, ha=ha, va=va, weight=weight, color=color,
                     family="DejaVu Sans", zorder=z)

    def arrow(self, tip, direction, length=2.5, width=0.9):
        d = np.asarray(direction, float); d = d / (np.linalg.norm(d) + 1e-12); n = np.array([-d[1], d[0]])
        t = np.asarray(tip, float)
        tri = np.array([t, t - d * length + n * width / 2, t - d * length - n * width / 2])
        self.ax.fill(tri[:, 0], tri[:, 1], color="black", lw=0, zorder=5)

    def circle(self, c, r, w=0.25, fill=False, color="black", ls="-"):
        from matplotlib.patches import Circle
        self.ax.add_patch(Circle(c, r, fill=fill, fc=color if fill else "none", ec=color, lw=w * PT, ls=ls, zorder=5))

    def poly(self, pts, fc="#d9d9d9", ec="black", w=0.35, hatch=None, z=1):
        from matplotlib.patches import Polygon
        self.ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=ec, lw=w * PT, hatch=hatch, zorder=z))

    def label(self, x, y, text, h=3.5, weight="bold", tries=((0, 0), (4, 0), (-4, 0), (0, 4), (0, -4), (8, 0), (-8, 0))):
        """A short text near (x, y), moved to the first free spot of `tries` (paper mm offsets)."""
        for dx, dy in tries:
            tb = text_box(x + dx, y + dy, text, h)
            if self.layout.free(tb):
                self.text(x + dx, y + dy, text, h=h, weight=weight); self.layout.add(tb)
                return True
        print(f"[gadrawing] no free place for '{text}' on '{self.title}'")
        return False

    def label_above(self, xc, y_top, text, h=3.5):
        for dy in np.arange(5, 40, 2.0):
            tb = text_box(xc, y_top + dy, text, h, "center", "bottom")
            if self.layout.free(tb):
                self.text(xc, y_top + dy, text, h=h, va="bottom", weight="bold")
                self.layout.add(tb)
                return

    # content
    def view(self, title, shape, name, at, scale=None, **kw):
        v = View(self, title, shape, name, at, scale or self.ds.scale, **kw)
        v.draw()
        self.views.append(v)
        return v

    def notes(self, lines, at=(291, 112), width_chars=62, h=2.0):
        x, y = at
        n_rows = sum(1 + len(nt) // width_chars for nt in lines)
        want = (x, y - n_rows * h * 1.55 - 1, x + 0.62 * h * width_chars, y + 3)
        if not self.layout.free(want):
            print(f"[gadrawing] notes at {at} overlap something on '{self.title}': move them")
        self.text(x, y, "NOTES", h=3.0, ha="left", weight="bold"); top = y + 3
        for k, nt in enumerate(lines, start=1):
            words, ln, rows = nt.split(), "", []
            for wd in words:
                if len(ln) + len(wd) + 1 > width_chars:
                    rows.append(ln); ln = wd
                else:
                    ln = (ln + " " + wd).strip()
            rows.append(ln)
            for j, r in enumerate(rows):
                y -= h * 1.55
                self.text(x, y, (f"{k}. " if j == 0 else "    ") + r, h=h, ha="left")
        self.layout.add((x, y - 1, x + 0.62 * h * width_chars, top))
        return y

    def table(self, at, headers, rows, widths, h=1.9, title=None):
        x, y = at
        want = (x, y - 3.5 - h * 1.65 * len(rows) - 2, x + sum(widths), y + (4 if title else 0))
        if not self.layout.free(want):
            print(f"[gadrawing] table at {at} overlaps something on '{self.title}': move it")
        top = y + (4 if title else 0)
        if title:
            self.text(x, y + 1.5, title, h=3.0, ha="left", weight="bold")
        cx = [x]
        for w_ in widths:
            cx.append(cx[-1] + w_)
        y -= 3.5
        for c, hd in zip(cx, headers):
            self.text(c + 0.8, y, hd, h=h, ha="left", weight="bold")
        self.line([(x, y - 1.6), (cx[-1], y - 1.6)], 0.25)
        for r in rows:
            y -= h * 1.65
            for c, val in zip(cx, r):
                self.text(c + 0.8, y, str(val), h=h, ha="left")
        self.line([(x, y - 1.6), (cx[-1], y - 1.6)], 0.25)
        self.layout.add((x, y - 2, cx[-1], top))
        return y

    def image(self, img, extent, title=None):
        x0, x1, y0, y1 = extent
        self.ax.imshow(img, extent=extent, zorder=1)
        if title:
            self.label_above((x0 + x1) / 2, y1, title, h=2.6)
        self.layout.add((x0, y0, x1, y1))

    def _frame(self):
        W, H = self.size
        self.line([(20, 10), (W - 10, 10), (W - 10, H - 10), (20, H - 10), (20, 10)], 0.7)
        nx, ny = 8, 6
        for i in range(nx):
            x = 20 + i * (W - 30) / nx
            if i:
                self.line([(x, H - 10), (x, H - 5)], 0.25); self.line([(x, 10), (x, 5)], 0.25)
            self.text(x + (W - 30) / nx / 2, H - 7.5, str(i + 1), h=2.5); self.text(x + (W - 30) / nx / 2, 7.5, str(i + 1), h=2.5)
        for j in range(ny):
            y = H - 10 - j * (H - 20) / ny
            if j:
                self.line([(15, y), (20, y)], 0.25); self.line([(W - 10, y), (W - 5, y)], 0.25)
            self.text(17.5, y - (H - 20) / ny / 2, "ABCDEF"[j], h=2.5); self.text(W - 7.5, y - (H - 20) / ny / 2, "ABCDEF"[j], h=2.5)
        # centring marks
        for x_, y_ in ((W / 2 + 5, 10), (W / 2 + 5, H - 10)):
            self.line([(x_, y_ - 5 if y_ == 10 else y_), (x_, y_ if y_ == 10 else y_ + 5)], 0.7)
        self.layout.add((0, 0, W, 10.5)); self.layout.add((0, H - 10.5, W, H))
        self.layout.add((0, 0, 20.5, H)); self.layout.add((W - 10.5, 0, W, H))

    def title_block(self, number, sheet_no, sheets, scale_txt, source="", overall="", revision="A"):
        W = self.size[0]
        tx0, ty0, tx1, ty1 = W - 129.0, 10.0, W - 10.0, 52.0
        L = self.line
        L([(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1), (tx0, ty0)], 0.7)
        for yy in (21, 31, 42):
            L([(tx0, yy), (tx1, yy)], 0.25)
        for xx, a_, b_ in ((tx0 + 40, ty0, 31), (tx0 + 80, ty0, 42), (tx0 + 60, 31, 42), (tx0 + 100, 31, 42)):
            L([(xx, a_), (xx, b_)], 0.25)
        lab = lambda x, y, t: self.text(x, y, t, h=1.7, ha="left", color="#555")
        fit = lambda s, hmax: min(hmax, 115.0 / (0.70 * max(len(s), 1)))     # bold text, about 0.7 h per character
        lab(tx0 + 1.5, 50.3, "TITLE")
        self.text(tx0 + 1.5, 47.7, self.ds.title, h=fit(self.ds.title, 2.3), ha="left", weight="bold")
        self.text(tx0 + 1.5, 44.6, self.title, h=fit(self.title, 2.3), ha="left", weight="bold")
        lab(tx0 + 1.5, 40, "DRAWING NUMBER"); self.text(tx0 + 1.5, 35, number, h=2.8, ha="left")
        lab(tx0 + 61, 40, "SCALE"); self.text(tx0 + 70, 35, scale_txt, h=min(2.8, 18.0 / (0.62 * len(scale_txt))))
        lab(tx0 + 81, 40, "SHEET"); self.text(tx0 + 90, 35, f"{sheet_no}/{sheets}", h=2.8)
        lab(tx0 + 101, 40, "REV"); self.text(tx0 + 109, 35, revision, h=2.8)
        lab(tx0 + 1.5, 29, "DRAWN"); self.text(tx0 + 1.5, 24.5, "CAD-Anything", h=2.1, ha="left")
        lab(tx0 + 41, 29, "DATE"); self.text(tx0 + 41, 24.5, sheet_date(self.ds.date), h=2.1, ha="left")
        lab(tx0 + 81, 29, "UNITS / SIZE"); self.text(tx0 + 81, 24.5, "mm / A3", h=2.1, ha="left")
        lab(tx0 + 1.5, 19, "SOURCE"); self.text(tx0 + 1.5, 14.5, source, h=min(1.8, 37.0 / (0.6 * max(len(source), 1))), ha="left")
        lab(tx0 + 41, 19, "OVERALL L x W x H"); self.text(tx0 + 41, 14.5, overall, h=2.0, ha="left")
        lab(tx0 + 81, 19, "PROJECTION")
        sx, sy = tx0 + 85, 14.5                           # first-angle symbol (ISO 5456-2)
        L([(sx, sy - 2.0), (sx + 8, sy - 3.8), (sx + 8, sy + 3.8), (sx, sy + 2.0), (sx, sy - 2.0)], 0.25)
        L([(sx - 1.5, sy), (sx + 9.5, sy)], 0.13, ls=(0, (6, 1, 1, 1)))
        self.circle((sx + 19, sy), 3.8, 0.25); self.circle((sx + 19, sy), 2.0, 0.25)
        L([(sx + 14, sy), (sx + 24, sy)], 0.13, ls=(0, (6, 1, 1, 1))); L([(sx + 19, sy - 5), (sx + 19, sy + 5)], 0.13, ls=(0, (6, 1, 1, 1)))
        self.layout.add((tx0, ty0, tx1, ty1))

    def scale_bar(self, at, scale, length_mm=1000, step_mm=250):
        x, y = at
        n = int(length_mm / step_mm)
        for k in range(n):
            x0 = x + k * step_mm / scale
            self.poly([(x0, y), (x0 + step_mm / scale, y), (x0 + step_mm / scale, y + 1.6), (x0, y + 1.6)],
                      fc="black" if k % 2 == 0 else "white", w=0.18)
        self.text(x, y + 3, "0", h=2.0); self.text(x + length_mm / scale, y + 3, f"{length_mm / 1000:g} m", h=2.0)
        self.layout.add((x - 2, y - 0.5, x + length_mm / scale + 6, y + 5))


class DrawingSet:
    def __init__(self, title, number, scale=25, date=None):
        """date: the title-block date, YYYY-MM-DD (SOURCE_DATE_EPOCH wins when set; None = today)."""
        self.title, self.number, self.scale, self.date = title, number, scale, date
        self.sheets = []

    def sheet(self, title, size=A3):
        s = Sheet(self, title, size)
        self.sheets.append(s)
        return s

    def save(self, out, source="", overall="", revision="A", dpi=200):
        from matplotlib.backends.backend_pdf import PdfPages
        import matplotlib.pyplot as plt
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        n = len(self.sheets)
        with PdfPages(out, metadata={"CreationDate": None}) as pdf:
            for i, s in enumerate(self.sheets, start=1):
                s.title_block(f"{self.number}-{i}", i, n, getattr(s, "scale_txt", f"1:{self.scale}"), source, overall, revision)
                pdf.savefig(s.fig)
                s.fig.savefig(out.with_name(f"{out.stem}_{i}.png"), dpi=dpi)
                plt.close(s.fig)
        return out
