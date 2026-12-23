"""The body of the 2009 Citroën C4 five-door (phase 2) as closed solids, built on the design lines of c4lines.py.

    from c4solid import body_parts
    parts, info = body_parts()        # [(label, shape, material)], info (sizes, validity, the log)

Method (all in mm, the car's frame: x forward, y left, z up, origin on the ground under the rear axle):

1. Sections. At every station x the body's section is the union of two convex shapes, each a half width w(z):
   the lower body (plan half width, sill and top from the silhouette, the widest point at the shoulder, a slight
   tumblehome, a rounded top at the belt) and the glasshouse (its base on the belt line, the side glass leaning in
   by the tumblehome of the front elevation, the roof with its edge and crown; at the windscreen and the tailgate
   the same shape gets lower and rounder). The section curve is the union's boundary, sampled by angle from a centre
   inside both and smoothed at the belt (a soft maximum of the two radii), then one periodic B-spline per section.
2. One loft (BRepOffsetAPI_ThruSections, smooth, solid) through about 70 such sections from the tail to the nose:
   the outer skin O. Its ends are real sections a few millimetres across, closed by small flat caps that lie under
   the number plates. The same sections drawn 3, 8 and 12 mm inward give O3, O8 and the inner skin I.
3. The shell (O minus I) is cut by flat-sided tools: prisms of outlines taken from the side, front, rear and top
   views of c4lines.py (two views intersected for the lamps). Panels are the shell inside a tool shrunk by 2 mm, the
   body shell is what is left outside the tools grown by 2 mm, so every shut line is a 4 mm gap with the dark inside
   behind it. Glass is O3 minus O8 inside its opening (5 mm thick, 3 mm under the frame), lamps O3 minus I inside
   their pockets. Parts on the paint (plates, handles, mirror feet, arch lips, rubbing strips) are a simple solid
   minus O, so they sit on the surface. Every result is checked (valid, closed, volume) and logged.
"""
from __future__ import annotations

import math

import numpy as np
import cadquery as cq
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.GeomAPI import GeomAPI_Interpolate
from OCP.TColgp import TColgp_HArray1OfPnt
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
from OCP.Approx import Approx_ChordLength

import c4lines as L

LOG = []
N_ANG = 96


def _sm(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ the section parameters along x
F_TOP, F_BOT, F_PLAN, F_SH = L.f(L.SIDE_TOP), L.f(L.SIDE_BOT), L.f(L.PLAN_MAX), L.f(L.SHOULDER)
F_BELT = L.f(L.BELT + [(-120, 1020), (-200, 1045), (-330, 1060), (-450, 1040), (-540, 1000)])
X_WS = 2625.0              # windscreen base on the centre line (the cowl)
KW = 886.5 / 888.6         # the loft overshoots the widest sections by 2 mm: the plan is drawn that much narrower
X_RG = -545.0              # rear glass base on the centre line
X_AP = 2325.0              # A pillar base (side)


def lower(x):
    """Lower body at x: half width, bottom, widest height, top, tumblehome, exponents (up, down)."""
    hw, zb, top = F_PLAN(x) * KW, F_BOT(x), F_TOP(x)
    belt = F_BELT(x)
    # the top: the bonnet and the tailgate from the silhouette, the belt (and a little) along the cabin
    a = _sm((x - (X_AP - 40)) / (X_WS - X_AP + 40))            # 0 in the cabin, 1 on the bonnet
    b = _sm((X_RG + 60 - x) / 120.0)                            # 1 on the tailgate below the rear glass
    zt_cab = belt + 30 - 45 * float(_sm((-60 - x) / 140.0))   # behind the quarter glass the glasshouse takes the side
    if x < X_WS:                                               # under the windscreen: the cowl, not the glass
        top = float(F_TOP(X_WS)) + 0.05 * (X_WS - x) if b == 0 else top
    zt = zt_cab + (top - zt_cab) * max(a, b)
    # the widest point is the shoulder crease (c4lines.SHOULDER) from behind the headlamp to the tail lamp: below it
    # the side stands nearly upright, above it the side leans in to the belt, which makes the crease
    w_sh = _sm((x + 215) / 200.0) * (1 - _sm((x - 2900) / 157.0))
    zm = 620 + (float(F_SH(x)) - 620) * w_sh
    zm = min(zm, zb + 0.82 * (zt - zb))
    k = 0.04 * (1 - max(a, b)) + 0.06 * max(a, b)
    pu = 24 * (1 - max(a, b)) + 6.0 * max(a, b)
    pl = 7.0 if 300 < x < 2300 else 4.0
    return hw, zb, zm, zt, k, pu, pl


def dome(x):
    """Glasshouse at x: base half width, base height, top, tumblehome, exponent; None outside it."""
    if not (X_RG < x < X_WS):
        return None
    top = F_TOP(x)
    belt = F_BELT(x)
    # base half width: 800 along the cabin, closing towards the cowl and the tailgate base (the glass curves in plan)
    hwb = 800.0
    t = (x - (X_AP - 200.0)) / (X_WS - (X_AP - 200.0))       # smooth from 200 mm behind the A pillar base to the cowl
    if t > 0:
        hwb *= math.sqrt(max(0.0, 1.0 - t * t))
    if x < -60:                    # behind the quarter glass the D pillar runs on from the body side, without a ledge
        wl = float(_w_lower(np.array([belt - 60.0]), lower(x))[0]) - 8.0
        hwb = max(1.0, 800.0 + (wl - 800.0) * _sm((-60 - x) / 140.0))
    zb = belt if x <= X_AP else belt + (F_TOP(X_WS) - belt) * ((x - X_AP) / (X_WS - X_AP)) ** 2
    zb = min(zb, top - 2)
    # exponent: a crisp roof edge over the cabin, rounder over the windscreen and the rear glass
    p = 20.0 - 16.5 * _sm((x - 1500) / 500.0) - 16.5 * _sm((-80 - x) / 260.0)
    k = 0.32
    return hwb, zb, top, k, p


def _w_lower(z, P, d=0.0):
    hw, zb, zm, zt, k, pu, pl = P
    hw, zb, zt = hw - d, zb + d, zt - d
    out = np.zeros_like(z)
    up = z >= zm
    u = np.clip((z - zm) / max(zt - zm, 1e-6), 0, 1)
    out[up] = (hw * (1 - k * u) * np.clip(1 - u ** pu, 0, 1) ** (1 / pu))[up]
    v = np.clip((zm - z) / max(zm - zb, 1e-6), 0, 1)
    out[~up] = (hw * np.clip(1 - v ** pl, 0, 1) ** (1 / pl))[~up]
    out[(z < zb) | (z > zt)] = 0.0
    return out


def _w_dome(z, D, zlo, d=0.0):
    hwb, zb, zt, k, p = D
    hwb, zt = hwb - d, zt - d
    out = np.where(z < zb, hwb, 0.0)
    u = np.clip((z - zb) / max(zt - zb, 1e-6), 0, 1)
    up = (z >= zb) & (z <= zt)
    out = np.where(up, hwb * (1 - k * u) * np.clip(1 - u ** p, 0, 1) ** (1 / p), out)
    out[(z < zlo)] = 0.0
    return np.maximum(out, 0.0)


def section(x, d=0.0, n=N_ANG, q=40.0):
    """Points (y, z) of the section at x, d mm inside the outer skin, n angles from the bottom centre round."""
    P = lower(x)
    D = dome(x)
    hw, zb, zm, zt = P[:4]
    zc = zb + 0.45 * (min(zt, F_BELT(x) if D else zt) - zb)
    th = -math.pi / 2 + 2 * math.pi * np.arange(n) / n        # start at the bottom centre, go round anticlockwise
    dy, dz = np.cos(th), np.sin(th)
    R = 2500.0

    def radius(wfun):
        lo, hi = np.zeros(n), np.full(n, R)
        for _ in range(48):
            t = 0.5 * (lo + hi)
            y, z = t * dy, zc + t * dz
            ins = np.abs(y) <= wfun(z)
            lo, hi = np.where(ins, t, lo), np.where(ins, hi, t)
        return 0.5 * (lo + hi)
    rl = radius(lambda z: _w_lower(z, P, d))
    if D is not None and D[0] - d > 1.0:
        rd = radius(lambda z: _w_dome(z, D, zc - 1.0, d))
        r = (rl ** q + rd ** q) ** (1 / q)
    else:
        r = rl
    return np.c_[r * dy, zc + r * dz]


def stations(x0=L.X_REAR, x1=L.X_FRONT, d=0.0):
    """Station x of the sections: dense at the ends (where the sections shrink fast) and near the cowl."""
    a, b = x0 + 4.4 + d * 1.6, x1 - 0.5 - d * 1.6         # (the loft overshoots the tail cap by 4 mm)
    ends_r = [a + v for v in (0, 2, 6, 13, 24, 40, 62, 90, 125, 170, 225)]
    ends_f = [b - v for v in (0, 2, 6, 13, 24, 40, 62, 90, 125, 170, 225)][::-1]
    mid = list(np.linspace(ends_r[-1], ends_f[0], 2 + int((ends_f[0] - ends_r[-1]) / 70.0)))[1:-1]
    return ends_r + mid + ends_f


N_POLES = 64


def _basis(n_pts, n_poles):
    """Least-squares matrix of a periodic cubic B-spline with uniform knots, sampled at n_pts uniform parameters."""
    from scipy.interpolate import BSpline
    b = BSpline.basis_element(np.arange(5.0), extrapolate=False)
    t = np.arange(n_pts) / n_pts * n_poles
    A = np.zeros((n_pts, n_poles))
    for j in range(n_poles):
        u = (t - j) % n_poles
        v = b(np.where(u < 4, u, 0.0))
        A[:, j] = np.where(u < 4, np.nan_to_num(v), 0.0)
    return A


_A = {}
_SHIFT = [None]


def _curve(x, pts):
    """A periodic cubic B-spline in the plane x through the section points (least squares, N_POLES poles, uniform
    knots): every section gets the same knots, so the loft through them stays light (N_POLES poles round)."""
    from OCP.Geom import Geom_BSplineCurve
    from OCP.TColgp import TColgp_Array1OfPnt
    from OCP.TColStd import TColStd_Array1OfReal, TColStd_Array1OfInteger
    n = N_POLES
    A = _A.setdefault((len(pts), n), _basis(len(pts), n))
    P, *_ = np.linalg.lstsq(A, pts, rcond=None)

    def build(shift):
        poles = TColgp_Array1OfPnt(1, n)
        for i in range(n):
            y, z = P[(i + shift) % n]
            poles.SetValue(i + 1, gp_Pnt(float(x), float(y), float(z)))
        knots, mults = TColStd_Array1OfReal(1, n + 1), TColStd_Array1OfInteger(1, n + 1)
        for i in range(n + 1):
            knots.SetValue(i + 1, i / n)
            mults.SetValue(i + 1, 1)
        return Geom_BSplineCurve(poles, knots, mults, 3, True)
    if _SHIFT[0] is None:                                 # the pole numbering of a periodic curve, found once
        fit = A @ P
        best = None
        for sh in range(-4, 5):
            c = build(sh)
            e = max(abs(c.Value(k / len(pts)).Y() - fit[k, 0]) + abs(c.Value(k / len(pts)).Z() - fit[k, 1])
                    for k in range(0, len(pts), 7))
            if best is None or e < best[0]:
                best = (e, sh)
        _SHIFT[0] = best[1]
    return build(_SHIFT[0])


def _wire(x, pts):
    e = BRepBuilderAPI_MakeEdge(_curve(x, pts)).Edge()
    return BRepBuilderAPI_MakeWire(e).Wire()


def skin(d=0.0, xs=None):
    """The closed solid d mm inside the outer skin (d < 0: outside)."""
    xs = stations(d=max(d, 0.0)) if xs is None else xs
    ts = BRepOffsetAPI_ThruSections(True, False, 1e-6)
    ts.SetParType(Approx_ChordLength)
    ts.SetMaxDegree(5)
    ts.CheckCompatibility(False)
    ts.SetSmoothing(False)
    for x in xs:
        ts.AddWire(_wire(x, section(x, d)))
    ts.Build()
    return cq.Solid(ts.Shape()) if ts.Shape().ShapeType().name == "TopAbs_SOLID" else cq.Shape.cast(ts.Shape())


# ================================================================== parts
# (everything below works on the skins; the skins above are cached on the text of the code above this line)
import hashlib
import pickle
from pathlib import Path

from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Common, BRepAlgoAPI_Fuse
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.TopTools import TopTools_ListOfShape
from OCP.ShapeFix import ShapeFix_Shape
from OCP.BRepBuilderAPI import BRepBuilderAPI_GTransform
from OCP.gp import gp_GTrsf, gp_Mat, gp_XYZ

HERE = Path(__file__).resolve().parent
CACHE = HERE / ".cache"
_SRC = Path(__file__).read_text(encoding="utf-8")
SKIN_KEY = hashlib.sha1((_SRC.split("# " + "=" * 66 + " parts")[0] + (HERE / "c4lines.py").read_text(encoding="utf-8"))
                        .encode()).hexdigest()[:12]


def skin_cached(d):
    f = CACHE / f"c4skin_{SKIN_KEY}_{d:+.1f}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    s = skin(d)
    CACHE.mkdir(exist_ok=True)
    f.write_bytes(pickle.dumps(s))
    return s


def log(msg):
    LOG.append(msg)
    print("[c4solid]", msg, flush=True)


def vol(s, eps=1e-5):
    """Volume to 1e-5 (the default estimate is 1 % off on a thin shell of spline faces)."""
    from OCP.GProp import GProp_GProps
    from OCP.BRepGProp import BRepGProp
    p = GProp_GProps()
    BRepGProp.VolumeProperties_s(s.wrapped, p, eps, False)
    return p.Mass()


def valid(s):
    return BRepCheck_Analyzer(s.wrapped).IsValid()


def _lst(shapes):
    L_ = TopTools_ListOfShape()
    for s in shapes:
        L_.Append(s.wrapped)
    return L_


def bop(a, tools, op, what="", fuzzy=0.0):
    """Boolean a (op) tools, checked: valid result, sensible volume. Returns a cq.Shape (compound of solids)."""
    tools = tools if isinstance(tools, (list, tuple)) else [tools]
    algo = {"cut": BRepAlgoAPI_Cut, "common": BRepAlgoAPI_Common, "fuse": BRepAlgoAPI_Fuse}[op]()
    algo.SetArguments(_lst([a]))
    algo.SetTools(_lst(tools))
    algo.SetRunParallel(True)
    if fuzzy:
        algo.SetFuzzyValue(fuzzy)
    algo.Build()
    if not algo.IsDone():
        log(f"{what}: {op} failed")
        return None
    r = cq.Shape.cast(algo.Shape())
    if not valid(r):
        sf = ShapeFix_Shape(r.wrapped)
        sf.Perform()
        r = cq.Shape.cast(sf.Shape())
        log(f"{what}: {op} result fixed (valid now: {valid(r)})")
    va = vol(a)
    vr = vol(r) if r.Solids() else 0.0
    if op == "cut" and vr > va * 1.0001 + 1.0:
        log(f"{what}: cut grew the volume ({va:.0f} -> {vr:.0f})")
    if op == "common" and vr > min(va, max(vol(t) for t in tools)) * 1.0001 + 1.0:
        log(f"{what}: common larger than its arguments")
    return r


def solids_of(s):
    return [] if s is None else list(s.Solids())


def one(s, what):
    """The solids of s as one shape (a compound if several): parts are sometimes cut in two by a pocket."""
    ss = [x for x in solids_of(s) if x.Volume() > 50.0]
    if not ss:
        log(f"{what}: empty")
        return None
    return ss[0] if len(ss) == 1 else cq.Compound.makeCompound(ss)


# ------------------------------------------------------------------ tools: prisms of view outlines
def prism(poly, plane, a0, a1, d=0.0):
    """Polygon poly in a view plane, offset by d (+ outwards), extruded across: 'xz' (side view, along y),
    'yz' (front view, along x), 'xy' (plan, along z), from a0 to a1."""
    if plane == "xz":
        P = [cq.Vector(u, a0, v) for u, v in poly]; vec = cq.Vector(0, a1 - a0, 0)
    elif plane == "yz":
        P = [cq.Vector(a0, u, v) for u, v in poly]; vec = cq.Vector(a1 - a0, 0, 0)
    else:
        P = [cq.Vector(u, v, a0) for u, v in poly]; vec = cq.Vector(0, 0, a1 - a0)
    w = cq.Wire.makePolygon(P, close=True)
    if d:
        w = w.offset2D(d, "intersection")[0]
    return cq.Solid.extrudeLinear(cq.Face.makeFromWires(w), vec)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))


def cyl_y(x, z, r, y0, y1):
    return cq.Solid.makeCylinder(r, y1 - y0, cq.Vector(x, y0, z), cq.Vector(0, 1, 0))


def ellipsoid(c, r):
    s = cq.Solid.makeSphere(1.0, angleDegrees1=-90, angleDegrees2=90)
    g = gp_GTrsf()
    g.SetVectorialPart(gp_Mat(r[0], 0, 0, 0, r[1], 0, 0, 0, r[2]))
    g.SetTranslationPart(gp_XYZ(*c))
    return cq.Shape.cast(BRepBuilderAPI_GTransform(s.wrapped, g, True).Shape())


def mirror_y(poly):
    return [(u, -v) for u, v in poly]


F_DLO = L.f(L.DLO_TOP)


def _line(fz, x0, x1, n=24, off=0.0):
    """Points (x, z) of the curve z = fz(x) from x0 to x1, offset by off along its upward normal."""
    xs = np.linspace(x0, x1, n)
    zs = np.array([fz(x) for x in xs])
    s = np.gradient(zs, xs)
    nx, nz = -s / np.sqrt(1 + s * s), 1 / np.sqrt(1 + s * s)
    return [(float(x + off * a), float(z + off * b)) for x, z, a, b in zip(xs, zs, nx, nz)]


def f_belt_glass(x):
    if x >= -55:
        return F_BELT(x)
    return 1000 + (1047 - 1000) * (-55 - x) / (203 - 55)


def glass_polys():
    """Side glass outlines (x, z) of one side: the front quarter light, the door glasses, the rear quarter glass."""
    q0 = L.POST_QUARTER + 12
    out = {}
    out["quarter light"] = _line(F_BELT, q0, 2325, 10) + _line(F_DLO, 2325, q0, 16)
    out["front door glass"] = _line(F_BELT, 1161, L.POST_QUARTER - 12, 16) + _line(F_DLO, L.POST_QUARTER - 12, 1161, 20)
    out["rear door glass"] = _line(F_BELT, 234, 964, 16) + _line(F_DLO, 964, 234, 24)
    out["rear quarter glass"] = _line(f_belt_glass, -203, 180, 12) + _line(F_DLO, 180, -199, 14)
    return out


def black_polys():
    return {"quarter post": _line(F_BELT, L.POST_QUARTER - 12, L.POST_QUARTER + 12, 3) + _line(F_DLO, L.POST_QUARTER + 12, L.POST_QUARTER - 12, 3),
            "B pillar front": _line(F_BELT, 1117, 1161, 3) + _line(F_DLO, 1161, 1117, 3),
            "B pillar rear": _line(F_BELT, 964, 1109, 4) + _line(F_DLO, 1109, 964, 4),
            "C post": _line(F_BELT, 188, 234, 3) + _line(F_DLO, 234, 188, 3)}


FRAME = 22.0
_split = L.f([(z, x) for x, z in L.DOOR_SPLIT])          # x of the door split at height z


def door_polys():
    x_top = float(_split(982) - (L.f(L.DLO_TOP)(1100) + FRAME - 982) * 60 / 687)
    front = ([(2128, 295), (2199, 445), (2217, 713), (2217, 952), (2348, 952)] + _line(F_DLO, 2325, x_top, 40, FRAME)[1:]
             + [(x_top, 982 + 0), (1113, 982), (1143, 653), (1173, 295)])
    front = [p for p in front if p[0] >= x_top - 0.1]
    rear_top = _line(F_DLO, x_top, 184, 36, FRAME)
    rear = ([(1173, 295), (1143, 653), (1113, 982), (x_top, 982)] + rear_top + [(184, 994), (200, 982)]
            + [p for p in L.REAR_DOOR_REAR[::-1] if p[1] < 982] + [(480, 295)])
    return {"front": front, "rear": rear}


def headlamp_tool(side, d=0.0):
    fr = [(752, 894), (900, 905), (900, 675), (389, 675), (389, 764), (518, 835)]
    fr = [(side * y, z) for y, z in fr]
    a = prism(L.HEADLAMP_SIDE, "xz", 300 * side, 1100 * side, d) if side > 0 else prism(L.HEADLAMP_SIDE, "xz", -1100, -300, d)
    b = prism(fr, "yz", 2800, 3700, d)
    return bop(a, b, "common", "headlamp tool")


def taillamp_tool(side, d=0.0):
    rr = [(600, 824), (950, 824), (950, 1060), (700, 1300), (585, 1300), (590, 1040), (600, 919)]
    rr = [(side * y, z) for y, z in rr]
    a = prism(TAIL_TOOL_SIDE, "xz", 300, 1100, d) if side > 0 else prism(TAIL_TOOL_SIDE, "xz", -1100, -300, d)
    b = prism(rr, "yz", -800, -100, d)
    return bop(a, b, "common", "tail lamp tool")


def sym(poly_half):
    """A (y, z) outline given for y >= 0 (from the centre out and back), mirrored to a closed outline."""
    return [(-y, z) for y, z in poly_half[::-1]] + [(y, z) for y, z in poly_half]


GRILLE = [(0, 716), (395, 690), (395, 770), (0, 812)]       # the band between bonnet and bumper (V up, phase 2): its
# top is the bonnet's leading edge, its ends meet the headlamps' inner corners
CHEV = {"lower": [(0, 722), (395, 697), (395, 716), (0, 743)], "upper": [(0, 775), (395, 742), (395, 762), (0, 800)]}
TAIL_TOOL_SIDE = [(-151, 1298), (-800, 1298), (-800, 815)] + L.TAIL_LAMP_SIDE[6:]   # the lamp's front edge; behind it
#                                                     the rear view's outline decides, so the lamp wraps onto the back


def vband(half):
    """Closed (y, z) polygon of a V band given as [centre bottom, side bottom, side top, centre top]."""
    (y0, zb0), (y1, zb1), (_, zt1), (_, zt0) = half
    return [(-y1, zb1), (0, zb0), (y1, zb1), (y1, zt1), (0, zt0), (-y1, zt1)]


def body_parts(paint="car_paint", glass="glass_tint"):
    """All body parts as closed solids: [(label, shape, material)], info."""
    import time
    t0 = time.time()
    LOG.clear()
    O, O3, O8, I = (skin_cached(d) for d in (0, 3, 8, 12))
    Oout = skin_cached(-6)
    info = {"skins_valid": [valid(s) for s in (O, O3, O8, I, Oout)], "volume_O_m3": O.Volume() / 1e9}
    log(f"skins ready in {time.time() - t0:.0f} s")
    parts = []
    shell = bop(O, I, "cut", "shell")
    # --- wheel arches: through the shell's sides (an inner liner closes them)
    arches = []
    for A in (L.ARCH_FRONT, L.ARCH_REAR):
        for s in (1, -1):
            y0, y1 = (560, 1100) if s > 0 else (-1100, -560)
            arches.append(cyl_y(A["x"], A["z"], A["r_open"], y0, y1))
    shell = bop(shell, arches, "cut", "arches")
    # --- pockets: every opening or inlay is cut from the shell first; its part is made from the skins
    pockets = []                                                 # (label, tool, material, kind)
    for s, sn in ((1, "left"), (-1, "right")):
        ya, yb = (300, 1100) if s > 0 else (-1100, -300)
        for nm, poly in glass_polys().items():
            pockets.append((f"glass {nm} {sn}", prism(poly, "xz", ya, yb), glass, "glass"))
        for nm, poly in black_polys().items():
            pockets.append((f"trim {nm} {sn}", prism(poly, "xz", ya, yb), "trim_black_gloss", "flush"))
        pockets.append((f"lamp headlamp {sn}", headlamp_tool(s), "lens_headlamp", "lamp"))
        pockets.append((f"lamp tail lamp {sn}", taillamp_tool(s), "lamp_red", "lamp"))
        pod = [(s * y, z) for y, z in L.FOG_POD_OUTLINE]
        fog = cq.Solid.makeCylinder(L.FOG_LAMP["r"], 400, cq.Vector(3300, s * L.FOG_LAMP["hw"], L.FOG_LAMP["z"]), cq.Vector(1, 0, 0))
        pockets.append((f"trim fog lamp pod {sn}", bop(prism(pod, "yz", 3300, 3700), fog, "cut", "pod"), "trim_dark", "inlay"))
        pockets.append((f"lamp fog lamp {sn}", fog, "lens_clear", "lamp"))
        ins = [(s * y, z) for y, z in L.CORNER_BLADE]
        pockets.append((f"trim corner insert {sn}", prism(ins, "yz", 3330, 3700), "trim_dark", "inlay"))
    # windscreen: front view trapezoid, behind the cowl line in plan
    ws = [(-740, 930), (740, 930), (585, 1388), (-585, 1388)]
    def x_base(y):                     # the windscreen's lower edge in plan: 25 mm inside the glasshouse's footprint
        from scipy.optimize import brentq
        g = lambda x: dome(x)[0] - (abs(y) + 25.0)
        if g(X_WS - 1.0) > 0:
            return X_WS - 1.0
        return brentq(g, X_AP - 199.0, X_WS - 1.0) if g(X_AP - 199.0) > 0 else X_AP - 199.0
    yb = np.linspace(-760, 760, 33)
    base = [(float(x_base(y)), float(y)) for y in yb]
    plan_ws = [(1500.0, 760.0), (1500.0, -760.0)] + base
    ws_tool = bop(prism(ws, "yz", 1500, 2700), prism(plan_ws, "xy", 800, 1500), "common", "ws tool")
    # keep an A pillar between the windscreen and the side glass: the side glass outlines grown by 35 mm come off it
    gp = glass_polys()
    side_keep = [prism(gp[k], "xz", ya, yb, 35.0) for k in ("quarter light", "front door glass") for ya, yb in ((200, 1100), (-1100, -200))]
    ws_tool = bop(ws_tool, side_keep, "cut", "ws tool")
    pockets.append(("glass windscreen", ws_tool, glass, "glass"))
    rg = L.REAR_GLASS
    rgp = [(-rg["bottom_hw"], rg["bottom_z"]), (rg["bottom_hw"], rg["bottom_z"]), (rg["top_hw"], rg["top_z"] - 10), (-rg["top_hw"], rg["top_z"] - 10)]
    pockets.append(("glass rear window", prism(rgp, "yz", -720, -180), glass, "glass"))
    pockets.append(("trim grille", prism(vband(GRILLE), "yz", 3380, 3700), "grille_mesh", "inlay"))
    (it, zt_i), (ib, zb_i) = L.INTAKE[0], L.INTAKE[1]
    intake = prism([(-ib, zb_i), (ib, zb_i), (it, zt_i), (-it, zt_i)], "yz", 3250, 3700)
    pockets.append(("trim lower intake", intake, "grille_mesh", "deep"))
    # cowl: between the windscreen base and the bonnet's rear edge
    cowl = [(x, y) for x, y in base[::-1] if abs(y) <= 640.0] + [(2600.0, -640.0), (2640.0, 0.0), (2600.0, 640.0)]
    pockets.append(("trim cowl", prism([(x, y) for x, y in cowl], "xy", 850, 1150), "trim_dark", "inlay"))
    # flush inlays (black pillars and posts) go 8 mm deep, so the door frames behind them stay in one piece
    pockets = [(lb, bop(t, O8, "cut", lb) if k == "flush" else t, m, k, t) for lb, t, m, k in pockets]
    for lb, t, *_ in pockets:                                    # one at a time: a cut with many tools lost some
        if t is None:
            continue
        v0 = vol(shell)
        r = bop(shell, t, "cut", lb)
        v1 = vol(r) if r is not None else v0
        if r is None or not valid(r) or v1 > v0 - 1000.0:          # every pocket removes at least 1 cm3
            r2 = bop(shell, t, "cut", lb, 1e-3)
            v2 = vol(r2) if r2 is not None else v0
            log(f"{lb}: pocket cut removed {(v0 - v1) / 1e3:.1f} cm3, retried with fuzzy: {(v0 - v2) / 1e3:.1f} cm3")
            if r2 is not None and valid(r2) and v2 < v1:
                r, v1 = r2, v2
        shell = r
    log(f"pockets cut in {time.time() - t0:.0f} s")
    for lb, _, mat, kind, tool in pockets:
        if tool is None:
            continue
        if kind == "glass":
            p = bop(bop(O3, tool, "common", lb), O8, "cut", lb)
        elif kind == "lamp" and "headlamp" in lb:
            p = bop(bop(O3, tool, "common", lb), O8, "cut", lb)
            r = one(bop(bop(O8, tool, "common", lb), I, "cut", lb), lb + " reflector")
            if r is not None:
                parts.append((lb.replace("headlamp", "headlamp reflector"), r, "lamp_inner"))
        elif kind == "lamp":
            p = bop(bop(O3, tool, "common", lb), I, "cut", lb)
        elif kind == "deep":                                     # an opening: 8 mm under the paint, slats across it
            p = bop(bop(O8, tool, "common", lb), I, "cut", lb)
            for k, zs in enumerate((330, 380, 560, 605)):
                slat = bop(bop(skin_cached(1), tool, "common", "slat"), prism([(-900, zs), (900, zs), (900, zs + 14), (-900, zs + 14)], "yz", 3200, 3700), "common", "slat")
                slat = one(bop(slat, O8, "cut", "slat"), "slat") if slat is not None else None
                if slat is not None:
                    parts.append((f"trim intake slat {k + 1}", slat, "trim_black_gloss"))
        else:                                                    # flush or inlay (dark, 1 or 3 mm under the paint)
            p = bop(bop(O3 if kind == "inlay" else skin_cached(1), tool, "common", lb), I if kind == "inlay" else O8, "cut", lb)
        p = one(p, lb)
        if p is not None:
            parts.append((lb, p, mat))
    # chrome chevron bars in the grille, standing on it
    for nm, half in CHEV.items():
        bar = bop(bop(skin_cached(1), prism(vband(half), "yz", 3380, 3700), "common", nm), O3, "cut", nm)
        if bar is not None:
            parts.append((f"trim chevron {nm}", one(bar, nm), "chrome"))
    log(f"inlays made in {time.time() - t0:.0f} s")
    # --- panels: the shell inside each tool shrunk by 2 mm; what is left outside the grown tools stays the body shell
    G = 2.0
    def side_tool(poly, s, d, y_in=300):
        return prism(poly, "xz", y_in, 1100, d) if s > 0 else prism(poly, "xz", -1100, -y_in, d)
    dp = door_polys()
    left = [(2600.0, 700.0)] + [(x, y) for x, y in L.BONNET_PLAN[1:-1]] + [(L.BONNET_PLAN[-1][0] + 40, L.BONNET_PLAN[-1][1])]
    front = [(x + 40, y) for y, x in L.BONNET_FRONT[::-1]][1:] + [(x + 40, -y) for y, x in L.BONNET_FRONT[1:]]
    bonnet_plan = left + front + [(x, -y) for x, y in left[::-1]] + [(2640.0, 0.0)]
    bump_f_side = [(3020, 100), (3020, 500), (3085, 590), (3150, 690), (3300, 690), (3330, 730), (3700, 730), (3700, 100)]
    bump_f_front = [(-1000, 0), (1000, 0), (1000, 675), (395, 675), (395, 702), (0, 722), (-395, 702), (-395, 675), (-1000, 675)]
    bump_r_side = [(-800, 100), (-440, 100), (-440, 295), (-402, 445), (-415, 564), (-440, 645), (-800, 645)]
    tg = L.TAILGATE["hw"]
    tg_rear = [(-w, z) for z, w in tg[::-1]] + [(w, z) for z, w in tg]
    tg_rear = [(y, max(z, 652.0)) for y, z in tg_rear]
    tg_rear = [(y, 1315.0 if z > 1315 else z) for y, z in tg_rear]
    wing_side = [(2219, 140), (2219, 952), (2348, 952), (2600, 1060), (3700, 1060), (3700, 140)]
    panels = [("body front bumper", lambda d: bop(prism(bump_f_side, "xz", -1100, 1100, d), prism(bump_f_front, "yz", 2900, 3700, d), "common", "bumper tool")),
              ("body bonnet", lambda d: prism(bonnet_plan, "xy", 700, 1300, d)),
              ("body rear bumper", lambda d: prism(bump_r_side, "xz", -1100, 1100, d)),
              ("body tailgate", lambda d: prism(tg_rear, "yz", -800, -120, d))]
    for s, sn in ((1, "left"), (-1, "right")):
        panels += [(f"body front door {sn}", lambda d, s=s: side_tool(dp["front"], s, d)),
                   (f"body rear door {sn}", lambda d, s=s: side_tool(dp["rear"], s, d)),
                   (f"body front wing {sn}", lambda d, s=s: side_tool(wing_side, s, d, 200))]
    rem = shell
    for lb, tf in panels:
        p = one(bop(rem, tf(-G), "common", lb), lb)
        for d_, fz in ((-2.2, 0.0), (-2.0, 1e-3), (-2.4, 1e-2)):        # an empty or broken result: try again
            if p is not None and vol(p) > 1000.0 and valid(p):
                break
            log(f"{lb}: retried (offset {d_}, fuzzy {fz})")
            p = one(bop(rem, tf(d_), "common", lb, fz), lb)
        if p is not None:
            parts.append((lb, p, paint))
        rem = bop(rem, tf(G), "cut", lb + " gap")
        log(f"{lb}: {time.time() - t0:.0f} s")
    rest = [x for x in solids_of(rem) if x.Volume() > 1000.0]
    rest.sort(key=lambda x: -x.Volume())
    parts.insert(0, ("body shell", rest[0], paint))
    for k, x in enumerate(rest[1:]):
        log(f"left-over shell piece {k}: {x.Volume() / 1e3:.0f} cm3 at {x.Center().toTuple()}")
        parts.append((f"body shell piece {k + 1}", x, paint))
    parts += details(O, Oout, I, paint, skin_cached(-2.0))
    log(f"details made in {time.time() - t0:.0f} s")
    info["log"] = LOG
    info["time_s"] = time.time() - t0
    return parts, info


def y_side(x, z):
    """Half width of the outer skin at (x, z) (from the section)."""
    p = section(x, n=192)
    r = p[p[:, 0] > 0]
    i = np.argsort(np.abs(r[:, 1] - z))[:2]
    return float(r[i, 0].max())


def details(O, Oout, I, paint, Olip=None):
    """Parts that stand on the paint or close the body: each a simple solid minus the outer skin (so it sits on the
    surface), or a ring between two skins."""
    out = []
    for s, sn in ((1, "left"), (-1, "right")):
        # mirrors on the front door, at the foot of the quarter light's post
        hc = (1885.0, s * 952.0, 1045.0)
        housing = ellipsoid(hc, (98.0, 82.0, 60.0))
        glass_m = bop(housing, box(1700, 1800, -1200, 1200, 900, 1200), "common", "mirror glass")
        housing = bop(housing, box(1700, 1802, -1200, 1200, 900, 1200), "cut", "mirror housing")
        yb = y_side(1900, 955)
        arm = box(1855, 1935, min(s * (yb - 60), s * 925), max(s * (yb - 60), s * 925), 930, 1000)
        arm = bop(bop(arm, O, "cut", "mirror arm"), housing, "cut", "mirror arm")
        out += [(f"body mirror housing {sn}", one(housing, "mirror"), paint),
                (f"trim mirror glass {sn}", one(glass_m, "mirror glass"), "chrome"),
                (f"trim mirror arm {sn}", one(arm, "mirror arm"), "trim_black_gloss")]
        # door handles (body colour pulls) on the shoulder, below the crease
        for nm, (x0, x1) in (("front", (1215.0, 1385.0)), ("rear", (290.0, 455.0))):
            yh = y_side(0.5 * (x0 + x1), 846)
            hb = box(x0, x1, min(0, s * (yh + 15)), max(0, s * (yh + 15)), 832, 862)
            out.append((f"body door handle {nm} {sn}", one(bop(hb, O, "cut", "handle"), "handle"), paint))
        # arch lips: a 20 mm band round each opening, 2 mm proud of the paint (the width stays the published one)
        for A, an in ((L.ARCH_FRONT, "front"), (L.ARCH_REAR, "rear")):
            y0, y1 = (650, 1000) if s > 0 else (-1000, -650)
            ring = bop(cyl_y(A["x"], A["z"], A["r_open"] + 20, y0, y1), cyl_y(A["x"], A["z"], A["r_open"], y0 - 1, y1 + 1), "cut", "lip ring")
            lip = bop(bop(Olip if Olip is not None else Oout, ring, "common", "lip"), O, "cut", "lip")
            out.append((f"body arch lip {an} {sn}", one(lip, "arch lip"), paint))
            # inner wheelhouse liner: a 6 mm drum and a wall, inside the opening
            ya, yb_ = (559, 1000) if s > 0 else (-1000, -559)
            yw = (565, 1000) if s > 0 else (-1000, -565)
            drum = bop(cyl_y(A["x"], A["z"], A["r_open"] - 0.5, ya, yb_), cyl_y(A["x"], A["z"], A["r_open"] - 6.5, *yw), "cut", "liner")
            liner = bop(drum, O, "common", "liner")
            out.append((f"underbody wheel arch liner {an} {sn}", one(liner, "liner"), "underbody"))
        # black rubbing strips low on the doors, 6 mm proud
        for nm, (x0, x1) in (("front", (1185.0, 2165.0)), ("rear", (505.0, 1100.0))):
            band = prism([(x0, 335), (x1, 335), (x1, 380), (x0, 380)], "xz", 300 if s > 0 else -1100, 1100 if s > 0 else -300)
            st = bop(bop(Oout, band, "common", "strip"), O, "cut", "strip")
            out.append((f"trim rubbing strip {nm} door {sn}", one(st, "strip"), "trim_dark"))
    # number plates, blank, on the intake and on the rear bumper
    pf, pr = L.PLATE_FRONT, L.PLATE_REAR
    out.append(("trim front plate", one(bop(box(3440, 3559, -pf["hw"], pf["hw"], *pf["z"]), O, "cut", "plate"), "plate"), "plate_white"))
    out.append(("trim rear plate", one(bop(box(-718.5, -688, -pr["hw"], pr["hw"], *pr["z"]), O, "cut", "plate"), "plate"), "plate_white"))
    # exhaust tail pipe under the rear bumper (left of centre seen from behind = right side of the car)
    pipe = cq.Solid.makeCylinder(30, 180, cq.Vector(-712, -420, 262), cq.Vector(1, 0, 0))
    pipe = bop(pipe, cq.Solid.makeCylinder(24, 182, cq.Vector(-713, -420, 262), cq.Vector(1, 0, 0)), "cut", "pipe")
    out.append(("underbody exhaust pipe", one(bop(pipe, O, "cut", "pipe"), "pipe"), "chrome"))
    # headliner: the inner side of the roof, 10 mm of fabric under the inner skin
    hl = bop(bop(I, prism([(-150, -600), (1640, -600), (1640, 600), (-150, 600)], "xy", 1395, 1600), "common", "headliner"),
             skin_cached(22), "cut", "headliner")
    out.append(("interior headliner", one(hl, "headliner"), "headlining"))
    return [(lb, p, m) for lb, p, m in out if p is not None]


def fit_interior(parts):
    """Keep the interior inside the inner skin: a part with a vertex outside it is trimmed to it (a common with I).
    Returns the parts and the labels that were trimmed."""
    import sys as _s
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.TopAbs import TopAbs_OUT
    _s.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
    from cadanything.mesh import triangles
    I = skin_cached(12)
    cl = BRepClass3d_SolidClassifier(I.wrapped)
    out, trimmed = [], []
    # door cards end under the window line (the interior draws them 20 to 60 mm higher, behind the glass)
    below_belt = prism([(-800.0, 0.0)] + [(x, z - 12.0) for x, z in _line(F_BELT, -60, 2325, 40)] + [(3600.0, 940.0), (3600.0, 0.0)],
                       "xz", -1100, 1100)
    for lb, s, m in parts:
        if "door card" in lb:
            c = one(bop(s, below_belt, "common", lb), lb)
            if c is not None and vol(c) < vol(s) - 1.0:
                s = c
                trimmed.append(lb + " (to the window line)")
        V, _ = triangles(s, 1.0, 0.4)
        bad = 0
        for p in V[:: max(1, len(V) // 400)]:
            cl.Perform(gp_Pnt(*map(float, p)), 0.5)
            bad += cl.State() == TopAbs_OUT
        if bad:
            c = one(bop(s, I, "common", lb), lb)
            if c is None:
                continue
            trimmed.append(lb)
            s = c
        out.append((lb, s, m))
    return out, trimmed
