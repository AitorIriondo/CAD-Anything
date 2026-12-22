"""A generic compact five-door hatchback (C-segment) as CadQuery solids, from a handful of parameters.

    from car import hatchback, tyre_diameter
    parts, info = hatchback(length=4260, width=1800, height=1460, wheelbase=2650, front_overhang=880, track=1560,
                            tyre="205/55 R16")      # [(label, shape, material)], local frame; info: sizes, measured

Local frame: x forward, y to the left, z up; the origin is on the ground, centred under the rear axle.

The body is lofted through eleven sections with a flank, a shoulder crease and a tumbled-in top; the glasshouse
through nine. Both are corrected once so that the model's measured width (without mirrors) and height equal the
parameters (a lofted spline swells past its sections). Then the shell is cut into its parts: black lower trim and
arch lips, a grille and intake, inset lamps (a clear or red lens over a chrome housing), plate recesses with blank
plates, shut lines of the doors, bonnet and tailgate as thin dark gaps, black pillars, a painted roof, and inset
tinted glass (windscreen, four side windows, rear screen) in front of a dark cabin. Wheels: tyres with a rounded
section, five-spoke rims with hub and cap, brake discs and callipers. Not a copy of any make.
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

import numpy as np
import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "cad-anything" / "scripts"))
from cadanything import shapes as S           # noqa: E402


def tyre_diameter(code):
    """Outside diameter (mm) from an ISO metric tyre code: width/aspect R rim, e.g. '205/55 R16' -> 631.9."""
    m = re.match(r"\s*(\d+)\s*/\s*(\d+)\s*Z?R\s*(\d+(?:\.\d+)?)", code.upper())
    if not m:
        raise ValueError(f"not a tyre code: {code!r}")
    w, a, rim = float(m.group(1)), float(m.group(2)), float(m.group(3))
    return rim * 25.4 + 2 * w * a / 100.0, w, rim * 25.4



LOG = []


def _sol(w):
    v = w.val() if hasattr(w, "val") else w
    return v


def bop(a, b, op, what=""):
    """A boolean that is checked: valid, and a volume that makes sense (a cut is not bigger than what it cuts, an
    intersection not bigger than either). On failure the shape is fixed and tried again, then the step is skipped
    (cut: a is returned unchanged; intersect: None) and the failure is logged."""
    va = _sol(a); vb = _sol(b)
    for attempt in range(4):
        if attempt == 2:                                    # a coincident face is the usual culprit: nudge the tool
            vb = vb.translate(cq.Vector(0.37, 0.23, 0.11))
        if attempt == 3:
            vb = vb.translate(cq.Vector(-0.81, -0.52, 0.29))
        try:
            r = getattr(cq.Workplane().add(va), op)(cq.Workplane().add(vb))
            rv = _sol(r)
            vol = rv.Volume()
            ok = rv.isValid() and vol > 1e-3
            if op == "cut":
                ok = ok and vol <= va.Volume() * 1.001
            else:
                ok = ok and vol <= min(va.Volume(), vb.Volume()) * 1.001
            ba, bb_, br = va.BoundingBox(), vb.BoundingBox(), rv.BoundingBox()     # the result must lie inside its inputs
            tol = 2.0
            inside = lambda q, B: (q.xmin >= B.xmin - tol and q.xmax <= B.xmax + tol and q.ymin >= B.ymin - tol and
                                   q.ymax <= B.ymax + tol and q.zmin >= B.zmin - tol and q.zmax <= B.zmax + tol)
            ok = ok and inside(br, ba) and (op == "cut" or inside(br, bb_))
            if ok:
                return cq.Workplane().add(rv)
        except Exception:
            pass
        if attempt == 0:
            va, vb = va.fix(), vb.fix()
    LOG.append(f"{op} failed: {what}")
    return cq.Workplane().add(_sol(a)) if op == "cut" else None

# ------------------------------------------------------------------------------------------------ sections
def _closed(x, right):
    """A closed spline in the plane x = const through the right-hand profile points (y >= 0, from the bottom centre
    to the top centre) and their mirror."""
    pts = [(y, z) for y, z in right] + [(-y, z) for y, z in right[-2:0:-1]]
    return cq.Wire.assembleEdges([cq.Edge.makeSpline([cq.Vector(x, y, z) for y, z in pts], periodic=True)])


def body_profile(hw, zb, zs, zt, thw):
    """Right half of a body section: flat floor, tucked rocker, a near-vertical flank, the shoulder crease at zs
    (widest), then the top tumbling in to half width thw at zt."""
    return [(0, zb), (hw - 150, zb), (hw - 45, zb + 35), (hw - 10, zb + 140), (hw - 2, zs - 90), (hw, zs),
            (hw - 22, zs + 28), (thw + 60, zt - 30), (thw, zt), (0.5 * thw, zt + 4)]


def house_profile(bhw, thw, zb, zt):
    """Right half of a glasshouse section: vertical inside the body, then the side glass leaning in to the roof."""
    zt = max(zt, zb + 110)
    d = max(bhw - thw, 4.0)
    return [(0, zb), (bhw, zb), (bhw, zb + 40), (thw + 0.55 * d, 0.5 * (zb + 40 + zt - 45)), (thw + min(45.0, 0.25 * d), zt - 45),
            (thw, zt), (0.5 * thw, zt + 3)]


def _loft(wires):
    return cq.Workplane().add(cq.Solid.makeLoft(wires, ruled=False))


def _extent(wp, axis):
    from cadanything.mesh import triangles
    V, _ = triangles(wp.val() if hasattr(wp, "val") else wp, 1.0, 0.3)
    return V[:, axis].min(), V[:, axis].max()


def _prism_x(poly_yz, x0, x1):
    """A prism along x of a polygon in the yz plane (lamp, grille and plate outlines seen from the front)."""
    w = cq.Workplane("YZ").workplane(offset=x0).polyline(poly_yz).close().extrude(x1 - x0)
    return w


def _prism_z(poly_xy, z0, z1):
    return cq.Workplane("XY").workplane(offset=z0).polyline(poly_xy).close().extrude(z1 - z0)


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane().add(S.bx(x0, x1, y0, y1, z0, z1).val())


# ------------------------------------------------------------------------------------------------ wheels
def wheel(D, tw, rim_d, side):
    """Tyre, rim, hub, cap, brake disc and calliper of one wheel, axis along y, centre at the origin; side = +1 for
    the left wheels (outer face toward +y)."""
    R, rr = D / 2, rim_d / 2
    prof = []
    for t in np.linspace(-1, 1, 15):                         # a rounded section: bulged sidewalls, a flat tread
        z = t * tw / 2
        r = R - 22 * abs(t) ** 6 - 6 * abs(t) ** 2
        prof.append((r, z))
    inner = [(rr + 18, tw / 2 - 12), (rr - 2, tw / 2 - 30), (rr - 2, -tw / 2 + 30), (rr + 18, -tw / 2 + 12)]
    ring = [(r, z) for r, z in prof] + inner                 # (r, z): a closed ring section, away from the axis
    tyre = (cq.Workplane("XZ").polyline([(r, z) for r, z in ring]).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).rotate((0, 0, 0), (1, 0, 0), 90))
    out = [("tyre", tyre, "tyre_rubber")]
    so = side * 1.0
    barrel = cq.Workplane("XZ").circle(rr - 2).circle(rr - 14).extrude(tw / 2 - 20, both=True)
    face_y = so * (tw / 2 - 40)
    face = cq.Workplane("XZ").workplane(offset=-face_y).circle(rr - 6).extrude(24 * -so)
    for k in range(5):                                       # five windows between five spokes
        a0 = 2 * math.pi * k / 5 + math.radians(15)
        a1 = a0 + 2 * math.pi / 5 - math.radians(30)
        r0, r1 = 78, rr - 28
        pts = [(r0 * math.cos(a0), r0 * math.sin(a0))] + [(r1 * math.cos(a), r1 * math.sin(a)) for a in np.linspace(a0, a1, 8)] + \
              [(r0 * math.cos(a1), r0 * math.sin(a1))]
        win = cq.Workplane("XZ").workplane(offset=-face_y - so * 40).polyline(pts).close().extrude(so * 80)
        face = face.cut(win)
    hub = cq.Workplane("XZ").workplane(offset=-face_y).circle(62).extrude(-so * 40)
    cap = cq.Workplane("XZ").workplane(offset=-face_y - so * 40).circle(34).extrude(-so * 8)
    disc = cq.Workplane("XZ").workplane(offset=-so * 10).circle(150).circle(60).extrude(-so * 26)
    calliper = S.rounded_box(110, 60, 70, r_v=12, at=(-118, -so * 40, 110))
    out += [("rim", barrel.union(face).union(hub), "wheel_alloy"), ("cap", cap, "trim_dark"), ("brake disc", disc, "brake_steel"),
            ("calliper", calliper, "calliper")]
    return out


# ------------------------------------------------------------------------------------------------ lines on surfaces
class _Surf:
    """Points on a solid's outer surface, read from its tessellation: the farthest vertex along a direction near a
    given place. Lines, pillars and strips are laid on the body this way, with no boolean on the lofted surfaces."""
    def __init__(self, shape, tol=0.6):
        from cadanything.mesh import triangles
        self.V, _ = triangles(shape.val() if hasattr(shape, "val") else shape, tol, 0.15)

    def side(self, x, z, s, r=9.0):            # outermost y on side s at (x, z)
        V = self.V
        m = (np.abs(V[:, 0] - x) < r) & (np.abs(V[:, 2] - z) < r) & (V[:, 1] * s > 0)
        return float((V[m, 1] * s).max()) * s if m.any() else None

    def top(self, x, y, r=9.0):                 # highest z at (x, y)
        V = self.V
        m = (np.abs(V[:, 0] - x) < r) & (np.abs(V[:, 1] - y) < r)
        return float(V[m, 2].max()) if m.any() else None

    def end(self, y, z, s, r=9.0):              # the front (s=+1) or rear (s=-1) surface x at (y, z)
        V = self.V
        m = (np.abs(V[:, 1] - y) < r) & (np.abs(V[:, 2] - z) < r)
        return float((V[m, 0] * s).max()) * s if m.any() else None


def _strip(points, r, out=None, lift=0.8):
    pts = [p for p in points if p is not None and None not in p]
    clean = []
    for p in pts:
        if not clean or math.dist(p, clean[-1]) > 4:
            clean.append(p)
    if len(clean) < 2:
        return None
    try:
        return S.tube(clean, r)
    except Exception:
        return None


def surface_lines(shell, house, W2, c, xf, xr, wheelbase, R, bx, ro, pillars=True):
    """Shut lines (2 mm dark beads) for the doors, the sill, the bonnet and the tailgate; black A, B and C pillars and a
    belt strip laid on the glasshouse."""
    sb, sh = _Surf(shell), _Surf(house)
    out = []
    lines = []
    def keep(L):
        return [p for p in L if None not in p]
    for x in (wheelbase - R - 60, bx, R + 50):                 # door edges
        for s in (1, -1):
            top = sb.top(x, s * 0.80 * W2) or 900
            L = []
            for z in np.arange(c + 120, top - 25, 25):
                y = sb.side(x, z, s)
                L.append((x, None if y is None else y + s * 0.8, z))
            lines.append(keep(L))
    for s in (1, -1):
        L = []
        for x in np.arange(R + 50, wheelbase - R - 60, 60):                                    # sills
            y = sb.side(x, c + 230, s); L.append((x, None if y is None else y + s * 0.8, c + 230))
        lines.append(keep(L))
        L = []
        for x in np.arange(wheelbase + 20, xf - 200, 50):                                      # bonnet sides
            z = sb.top(x, s * 0.80 * W2); L.append((x, s * 0.80 * W2, None if z is None else z + 0.8))
        lines.append(keep(L))
        L = []
        for z in np.arange(570, 900, 25):                                                       # tailgate sides
            x = sb.end(s * 0.76 * W2, z, -1); L.append((None if x is None else x - 0.8, s * 0.76 * W2, z))
        lines.append(keep(L))
    L = []
    for y in np.arange(-0.80 * W2, 0.80 * W2 + 1, 50):                                         # bonnet front
        z = sb.top(xf - 200, y); L.append((xf - 200, y, None if z is None else z + 0.8))
    lines.append(keep(L))
    L = []
    for y in np.arange(-0.76 * W2, 0.76 * W2 + 1, 50):                                         # tailgate bottom
        x = sb.end(y, 570, -1); L.append((None if x is None else x - 0.8, y, 570))
    lines.append(keep(L))
    beads = [b for b in (_strip(L, 2.2) for L in lines) if b is not None]
    if beads:
        out.append(("shut lines", cq.Compound.makeCompound([b.val() for b in beads]), "gap_dark"))
    pil = []
    for s in ((1, -1) if pillars else ()):
        a = [(x, s * (0.70 * W2 + (0.55 - 0.70) * W2 * (wheelbase + 60 - x) / 960), None) for x in np.arange(wheelbase + 40, wheelbase - 920, -40)]
        pil.append([(x, y, sh.top(x, y)) for x, y, _ in a if sh.top(x, y) is not None])        # A pillar along the screen edge
        zr0, zr1 = 960, sh.top(bx, s * 0.55 * W2) or 1400
        pil.append([(bx, sh.side(bx, z, s), z) for z in np.arange(zr0, zr1 - 30, 30) if sh.side(bx, z, s) is not None])   # B pillar
        cc = [(x, s * (0.53 * W2 + 0.025 * W2 * (-(x) - 0.18 * ro) / (0.59 * ro)), None) for x in np.arange(-0.18 * ro, -0.80 * ro, -30)]
        pil.append([(x, y, sh.top(x, y)) for x, y, _ in cc if sh.top(x, y) is not None])       # C pillar along the rear screen
        pil.append([(x, sh.side(x, 975, s), 975) for x in np.arange(wheelbase - 80, -0.80 * ro, -60) if sh.side(x, 975, s) is not None])   # belt
    strips = []
    for k, L in enumerate(pil):
        r = (34, 38, 55, 10)[k % 4]
        st = _strip(L, r)
        if st is not None:
            strips.append(st.val())
    if strips:
        out.append(("pillars and belt", cq.Compound.makeCompound(strips), "trim_black_gloss"))
    return out


# ------------------------------------------------------------------------------------------------ the car
def hatchback(length=4260, width=1800, height=1460, wheelbase=2650, front_overhang=880, track=1560,
              tyre="205/55 R16", clearance=140, paint="car_paint", glass="glass_tint"):
    D, tw, rim_d = tyre_diameter(tyre)
    R = D / 2
    rear_overhang = length - wheelbase - front_overhang
    xf, xr = wheelbase + front_overhang, -rear_overhang
    W2 = width / 2
    c = clearance
    ws0 = wheelbase - 60                                      # cowl: the windscreen's base
    bx = 0.38 * wheelbase                                     # B pillar
    belt = 0.64 * height

    def spline_profile(pts, plane):
        """A closed outline through pts in a workplane: a smooth spline, the closing edge straight."""
        return cq.Workplane(plane).moveTo(*pts[0]).spline([tuple(p) for p in pts[1:]], includeCurrent=True).close()

    # three views of the body; the body is their intersection (crisp creases, robust booleans afterwards)
    side = [(xr + 120, c), (xr + 30, c + 120), (xr, 420), (xr + 10, 700), (xr + 60, belt + 10), (-0.45 * rear_overhang, belt + 20),
            (0.3 * wheelbase, belt + 5), (ws0, belt - 25), (xf - 420, 0.54 * height), (xf - 80, 0.47 * height), (xf - 5, 0.38 * height),
            (xf - 10, 300), (xf - 90, c + 30), (xf - 220, c)]
    body_side = spline_profile(side, "XZ").extrude(W2 + 50, both=True)
    plan = [(xr + 20, -0.84 * W2), (xr + 160, -0.985 * W2), (0.0, -W2), (wheelbase, -W2), (xf - 260, -0.975 * W2), (xf - 60, -0.86 * W2),
            (xf, -0.55 * W2), (xf, 0.55 * W2), (xf - 60, 0.86 * W2), (xf - 260, 0.975 * W2), (wheelbase, W2), (0.0, W2),
            (xr + 160, 0.985 * W2), (xr + 20, 0.84 * W2), (xr, 0.0)]
    body_plan = spline_profile(plan, "XY").extrude(height + 200).translate((0, 0, -100))
    zs = 0.535 * height                                       # shoulder crease
    front = [(0, c), (W2 - 60, c), (W2 - 8, c + 90), (W2, zs - 120), (W2, zs), (W2 - 30, zs + 25), (0.90 * W2, belt + 30),
             (0.0, belt + 40), (-0.90 * W2, belt + 30), (-W2 + 30, zs + 25), (-W2, zs), (-W2, zs - 120), (-W2 + 8, c + 90),
             (-W2 + 60, c)]
    body_front = cq.Workplane("YZ").polyline(front).close().extrude(xf - xr + 400).translate((xr - 200, 0, 0))
    body = bop(bop(body_side, body_plan, "intersect", "body side x plan"), body_front, "intersect", "body x front")
    body = S.safe_fillet(body, None, 14)

    # the glasshouse, the same way: side silhouette, plan and a leaning (tumblehome) section
    gside = [(ws0 + 30, belt - 60), (ws0 + 10, belt + 10), (wheelbase - 870, height - 40), (wheelbase - 1020, height - 10),
             (0.0, height - 16), (-0.35 * rear_overhang, height - 40), (-0.82 * rear_overhang, belt + 80), (-0.85 * rear_overhang, belt - 60)]
    house_side = spline_profile(gside, "XZ").extrude(W2, both=True)
    gplan = [(-0.86 * rear_overhang, -0.76 * W2), (0.0, -0.83 * W2), (ws0 - 200, -0.83 * W2), (ws0 + 40, -0.78 * W2),
             (ws0 + 40, 0.78 * W2), (ws0 - 200, 0.83 * W2), (0.0, 0.83 * W2), (-0.86 * rear_overhang, 0.76 * W2)]
    house_plan = spline_profile(gplan, "XY").extrude(height + 200).translate((0, 0, -100))
    gfront = [(-0.83 * W2, belt - 80), (0.83 * W2, belt - 80), (0.82 * W2, belt + 20), (0.62 * W2, height - 60), (0.55 * W2, height - 4),
              (-0.55 * W2, height - 4), (-0.62 * W2, height - 60), (-0.82 * W2, belt + 20)]
    house_front = cq.Workplane("YZ").polyline(gfront).close().extrude(xf - xr + 400).translate((xr - 200, 0, 0))
    house = bop(bop(house_side, house_plan, "intersect", "house side x plan"), house_front, "intersect", "house x front")
    house = S.safe_fillet(house, None, 10)
    kw = kz = 1.0

    # windows: openings cut from the glasshouse leave the pillars and the roof; the glass sits 8 mm inside them
    def window_side(x0, x1, z0, z1, slope_front=0.0, slope_rear=0.0):
        pts = [(x0, z0), (x1, z0), (x1 - slope_front, z1), (x0 + slope_rear, z1)]
        return cq.Workplane("XZ").polyline(pts).close().extrude(W2 + 100, both=True).intersect(
            _box(x0 - 2000, x1 + 2000, -W2 - 100, W2 + 100, -100, height + 200).cut(_box(x0 - 2000, x1 + 2000, -0.45 * W2, 0.45 * W2, -100, height + 200)))
    zw0, zw1 = belt + 25, height - 70
    front_win = window_side(bx + 45, wheelbase - 880, zw0, zw1, slope_front=320)
    rear_win = window_side(120.0, bx - 45, zw0, zw1 - 15, slope_rear=60)
    screen = _prism_z([(ws0 + 80, 0.74 * W2), (wheelbase - 900, 0.62 * W2), (wheelbase - 900, -0.62 * W2), (ws0 + 80, -0.74 * W2)], belt + 15, height + 100)
    rscreen = _prism_z([(-0.30 * rear_overhang, 0.62 * W2), (-0.95 * rear_overhang, 0.66 * W2), (-0.95 * rear_overhang, -0.66 * W2),
                        (-0.30 * rear_overhang, -0.62 * W2)], belt + 60, height + 100)
    frame = house
    for k_, op_ in enumerate((front_win, rear_win, screen, rscreen)):
        frame = bop(frame, op_, "cut", f"opening {k_}")
    glass_parts = []
    for name, op_ in (("front side windows", front_win), ("rear side windows", rear_win), ("windscreen", screen), ("rear screen", rscreen)):
        g = bop(house, op_, "intersect", name)
        if g is not None:
            glass_parts.append((name, g))
    roof = None
    glass_body = None

    # --- the shell and its cuts
    shell = body
    for x in (0.0, wheelbase):                                # wheel arches
        shell = bop(shell, cq.Workplane("XZ").center(x, R).circle(R + 42).extrude(W2 + 60, both=True), "cut", "arch")
    lip = None
    for x in (0.0, wheelbase):                                # black arch lips, 20 mm around each opening
        ring = cq.Workplane("XZ").center(x, R).circle(R + 62).circle(R + 42).extrude(W2 + 60, both=True)
        ring = ring.intersect(_box(x - R - 80, x + R + 80, -W2 - 60, W2 + 60, R - 120, 2 * R + 120))
        lip = ring if lip is None else lip.union(ring)
    lower = _box(xr - 50, xf + 50, -W2 - 60, W2 + 60, -300, c + 95)       # black lower trim and sills
    trim = bop(shell, lip.union(lower), "intersect", "trim")
    if trim is not None:                                      # nothing below the ground (the loft dips at the nose)
        trim = bop(trim, _box(xr - 60, xf + 60, -W2 - 70, W2 + 70, c - 25, c + 100), "intersect", "trim above ground") or trim
    shell = bop(shell, lip.union(lower), "cut", "trim")
    # lamps, grille, intake and plates, as prisms along x seen from the front and the back
    hl = lambda s: [(s * 0.40 * W2, 590), (s * 0.80 * W2, 615), (s * 0.83 * W2, 660), (s * 0.45 * W2, 650)]
    tl = lambda s: [(s * 0.55 * W2, 800), (s * 0.90 * W2, 805), (s * 0.88 * W2, 870), (s * 0.55 * W2, 880)]
    front_cuts = {"headlight left": _prism_x(hl(1), xf - 330, xf + 30), "headlight right": _prism_x(hl(-1), xf - 330, xf + 30)}
    rear_cuts = {"tail light left": _prism_x(tl(1), xr - 30, xr + 330), "tail light right": _prism_x(tl(-1), xr - 30, xr + 330)}
    grille = _prism_x([(-0.36 * W2, 520), (0.36 * W2, 520), (0.33 * W2, 575), (-0.33 * W2, 575)], xf - 260, xf + 30)
    intake = _prism_x([(-0.62 * W2, c + 110), (0.62 * W2, c + 110), (0.58 * W2, c + 200), (-0.58 * W2, c + 200)], xf - 260, xf + 30)
    fplate = _prism_x([(-262, c + 260), (262, c + 260), (262, c + 372), (-262, c + 372)], xf - 260, xf + 30)
    rplate = _prism_x([(-262, 600), (262, 600), (262, 712), (-262, 712)], xr - 30, xr + 260)
    parts = []
    for name, cut in list(front_cuts.items()) + list(rear_cuts.items()):
        lamp = bop(shell, cut, "intersect", name)
        if lamp is None:
            continue
        shell = bop(shell, cut, "cut", name)
        back = -25 if "head" in name else 25
        housing = bop(lamp, lamp.translate((back, 0, 0)), "intersect", name + " housing")
        lens = bop(lamp, housing, "cut", name + " lens") if housing is not None else lamp
        red = "tail" in name
        parts += [(f"{name} lens", lens, "lens_red" if red else "lens_clear"), (f"{name} housing", housing, "lamp_red" if red else "chrome")]
    for name, cut, mat in (("grille", grille, "trim_dark"), ("lower intake", intake, "trim_dark")):
        piece = bop(shell, cut, "intersect", name)
        if piece is None:
            continue
        shell = bop(shell, cut, "cut", name)
        back_ = bop(piece, piece.translate((-12, 0, 0)), "intersect", name + " set back")
        parts.append((name, back_ if back_ is not None else piece, mat))          # set back 12 mm
    for name, cut, d in (("front plate", fplate, -10), ("rear plate", rplate, 10)):
        piece = bop(shell, cut, "intersect", name)
        if piece is None:
            continue
        shell = bop(shell, cut, "cut", name)
        pl = bop(piece.translate((d, 0, 0)), cut, "intersect", name + " recess")
        parts.append((name, pl if pl is not None else piece, "plate_white"))   # in a 10 mm recess
    parts = [("body", shell, paint), ("roof and pillars", frame, "trim_black_gloss"),
             ("lower trim and arch lips", trim, "trim_dark")] + [(n, g, glass) for n, g in glass_parts] + parts
    parts += surface_lines(shell, house, W2, c, xf, xr, wheelbase, R, bx, rear_overhang, pillars=False)
    # mirrors on stalks, door handles
    for s_ in (1, -1):
        sd = "left" if s_ > 0 else "right"
        ym = s_ * (W2 - 30)
        stalk = _box(wheelbase - 200, wheelbase - 140, min(ym, ym + s_ * 90), max(ym, ym + s_ * 90), 900, 930)
        house_m = S.rounded_box(120, 210, 125, r_v=40, at=(wheelbase - 170, s_ * (W2 + 150), 880))
        house_m = S.safe_fillet(house_m, None, 18)
        mglass = _box(wheelbase - 232, wheelbase - 228, min(s_ * (W2 + 60), s_ * (W2 + 240)), max(s_ * (W2 + 60), s_ * (W2 + 240)), 892, 990)
        parts += [(f"mirror stalk {sd}", stalk, "trim_dark"), (f"mirror {sd}", house_m, paint), (f"mirror glass {sd}", mglass, "chrome")]
        for xh in (bx + 330, R + 260):
            parts.append((f"door handle {sd}", S.rounded_box(150, 34, 28, r_v=12, at=(xh, s_ * (W2 - 21), 790)), "trim_black_gloss"))
    # wheels
    for x in (0.0, wheelbase):
        for s_ in (1, -1):
            for lb, shp, mat in wheel(D, tw, rim_d, s_):
                sh = shp.val() if hasattr(shp, "val") else shp
                parts.append((f"{lb} {'front' if x else 'rear'} {'left' if s_ > 0 else 'right'}",
                              sh.translate(cq.Vector(x, s_ * track / 2, R)), mat))
    parts = [(lb, s, mat) for lb, s, mat in parts if s is not None]
    info = {"log": list(LOG), "tyre_d": D, "tyre_w": tw, "rim_d": rim_d, "rear_overhang": rear_overhang, "length": length, "width": width,
            "height": height, "wheelbase": wheelbase, "track": track, "kw": kw, "kz": kz}
    return parts, info


def measured(parts):
    """Length, width without mirrors, height and ground clearance of the built car, from its tessellation."""
    from cadanything.mesh import triangles
    V = []
    W = []
    for lb, s, _ in parts:
        v, _ = triangles(s.val() if hasattr(s, "val") else s, 1.0, 0.3)
        V.append(v)
        if not lb.startswith("mirror"):
            W.append(v)
    A, Bv = np.vstack(V), np.vstack(W)
    body = [triangles(s.val() if hasattr(s, "val") else s, 1.0, 0.3)[0] for lb, s, _ in parts if lb in ("body", "lower trim and arch lips")]
    Bd = np.vstack(body)
    return {"length": float(A[:, 0].max() - A[:, 0].min()), "width_without_mirrors": float(Bv[:, 1].max() - Bv[:, 1].min()),
            "width_with_mirrors": float(A[:, 1].max() - A[:, 1].min()), "height": float(A[:, 2].max()),
            "body_bottom": float(Bd[:, 2].min())}
