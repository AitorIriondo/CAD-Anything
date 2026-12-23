"""Plants as CAD: leaves are thin lofted solids with a midrib curl and a droop, on stems and petioles; good enough to
read as the right plant at a few metres. Also an office Monstera with split leaves, a palm and planters. Each builder returns [(label, shape, material)], the pot's bottom at z = 0.

    from cadanything.library import plants as P
    leaves = [P.Leaf(900, 260, az=30, el=55, droop=0.25), ...]
    model.extend("Banana plant", P.potted(P.metal_pot(240, 520), leaves, stem_h=520), x=..., y=...)

Leaf: length and width (mm), az = compass direction it points to (deg, 0 = +x, 90 = +y), el = elevation of its base
(deg above horizontal), droop (share of the length the tip falls), curl (how much the blade cups), petiole (mm of bare
stalk before the blade), at = where its stalk starts relative to the plant's base (x, y, z).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import cadquery as cq
import numpy as np

from .. import shapes as S


@dataclass
class Leaf:
    length: float
    width: float
    az: float = 0.0
    el: float = 45.0
    droop: float = 0.15
    curl: float = 0.25
    petiole: float = 0.0
    at: tuple = (0.0, 0.0, 0.0)
    roll: float = 0.0
    kind: str = "broad"       # broad | sword | strap


def blade(length, width, curl=0.25, droop=0.15, thick=2.0, kind="broad", n=9):
    """A leaf blade along +x from its base at the origin."""
    secs = []
    for i in range(n):
        t = i / (n - 1)
        if kind == "sword":
            w = width * (0.75 + 0.25 * math.sin(math.pi * min(t, 0.85) / 0.85)) * (1 - t ** 3) + 1.5
        elif kind == "strap":
            w = width * (1 - t ** 4) * min(1, t * 6 + 0.25) + 1.5
        else:
            w = width * math.sin(math.pi * min(max(t, 0.03), 0.97)) ** 0.75 + 1.5
        x = length * t
        z = -droop * length * t ** 2
        slope = -2 * droop * t
        secs.append((x, w, z, slope))
    wires = []
    for x, w, z, slope in secs:
        c = curl * w * 0.35
        pl = cq.Plane(origin=(x, 0, z), xDir=(0, 1, 0), normal=(1, 0, slope))
        wp = (cq.Workplane(pl).moveTo(-w / 2, c).threePointArc((0, 0), (w / 2, c)).lineTo(w / 2, c + thick)
              .threePointArc((0, thick), (-w / 2, c + thick)).close())
        wires.append(wp.wires().val())
    return cq.Workplane(obj=cq.Solid.makeLoft(wires, True))


def place_leaf(leaf: Leaf):
    b = blade(leaf.length, leaf.width, leaf.curl, leaf.droop, kind=leaf.kind)
    if leaf.roll:
        b = b.rotate((0, 0, 0), (1, 0, 0), leaf.roll)
    b = b.rotate((0, 0, 0), (0, 1, 0), -leaf.el)
    ex, ey = math.cos(math.radians(leaf.az)), math.sin(math.radians(leaf.az))
    off = (leaf.petiole * math.cos(math.radians(leaf.el)) * ex, leaf.petiole * math.cos(math.radians(leaf.el)) * ey,
           leaf.petiole * math.sin(math.radians(leaf.el)))
    b = b.rotate((0, 0, 0), (0, 0, 1), leaf.az).translate(tuple(a + o for a, o in zip(leaf.at, off)))
    return b, off


def potted(pot_parts, leaves, stem_h=0.0, soil_z=None, stem_r=9, leaf_mat="leaf", stem_mat="stem", label="leaf"):
    """A pot (its parts, bottom at z = 0) with leaves whose stalks rise from the soil at `stem_h` above the pot base."""
    P = list(pot_parts)
    for i, lf in enumerate(leaves):
        base = (lf.at[0], lf.at[1], lf.at[2] + stem_h)
        lf2 = Leaf(**{**lf.__dict__, "at": base})
        b, off = place_leaf(lf2)
        P.append((f"{label} {i}", b, leaf_mat))
        if lf.petiole > 20:
            try:
                P.append((f"stalk {i}", S.tube([(base[0], base[1], (soil_z if soil_z is not None else stem_h) - 30),
                                               (base[0] + off[0], base[1] + off[1], base[2] + off[2])], stem_r), stem_mat))
            except Exception:
                pass
    return P


def metal_pot(r=240, h=520, mouth_r=None, mat="hammered_gold"):
    """A round-bellied metal planter (bottom at z = 0) with soil near the top."""
    mouth_r = mouth_r or r * 0.82
    prof = [(r * 0.55, 0), (r * 0.9, h * 0.12), (r, h * 0.42), (r * 0.95, h * 0.75), (mouth_r * 1.02, h * 0.97), (mouth_r, h)]
    pot = S.spline_lathe(prof).cut(S.cyl(mouth_r - 6, h, at=(0, 0, h * 0.25)))
    soil = S.cyl(mouth_r - 8, 12, at=(0, 0, h - 60))
    return [("pot", pot, mat), ("soil", soil, "soil")]


def cylinder_pot(r=160, h=230, mat="ceramic_white", band=None, band_mat="rope"):
    pot = S.lathe([(r * 0.86, 0), (r, h * 0.08), (r, h), (r - 7, h), (r - 7, 16), (0, 16)])
    P = [("pot", pot, mat), ("soil", S.cyl(r - 10, 10, at=(0, 0, h - 40)), "soil")]
    if band:
        z = band * h
        P.append(("band", cq.Workplane("XY").circle(r + 5).circle(r - 1).extrude(14).translate((0, 0, z)), band_mat))
        for k in range(10):
            a = 2 * math.pi * k / 10
            P.append((f"band knot {k}", S.cyl(7, 18, at=(math.cos(a) * (r + 4), math.sin(a) * (r + 4), z - 2)), band_mat))
    return P


def plume(length=480, r=34, droop=0.12, stem_len=300, n=9):
    """A pampas grass plume on its stalk, along +x from the origin (a fluffy spindle)."""
    wires = []
    for i in range(n):
        t = i / (n - 1)
        rr = max(r * math.sin(math.pi * (0.15 + 0.85 * t)) ** 0.6 * (1 - 0.65 * t), 2.0)
        x = stem_len + length * t
        z = -droop * (stem_len + length) * (x / (stem_len + length)) ** 2
        pl = cq.Plane(origin=(x, 0, z), xDir=(0, 1, 0), normal=(1, 0, -2 * droop * x / (stem_len + length)))
        wires.append(cq.Workplane(pl).ellipse(rr, rr * 0.7).wires().val())
    body = cq.Workplane(obj=cq.Solid.makeLoft(wires, True))
    stalk = None
    if stem_len > 20:
        stalk = S.tube([(0, 0, 0), (stem_len * 0.5, 0, -droop * 0.1 * stem_len),
                        (stem_len + 10, 0, -droop * (stem_len / (stem_len + length)) ** 2 * (stem_len + length))], 3.0)
    return body, stalk


def pampas_bunch(stems, plume_mat="pampas", stalk_mat="dry_stalk"):
    """stems: [(az, el, length, plume_len, r)] -> plumes rising from the origin (a vase mouth)."""
    P = []
    for i, (az, el, L, pl, r) in enumerate(stems):
        body, stalk = plume(pl, r, 0.08, L)
        for lb, s, m in ((f"plume {i}", body, plume_mat), (f"stalk {i}", stalk, stalk_mat)):
            if s is None:
                continue
            s = s.rotate((0, 0, 0), (0, 1, 0), -el).rotate((0, 0, 0), (0, 0, 1), az)
            P.append((lb, s, m))
    return P


def string_of_pearls(strands, pearl_r=7.5, mat="pearl_leaf", stem_mat="stem"):
    """Hanging strands: strands = [[(x, y, z), ...] polyline from the top down]; pearls every ~2.3 r along each."""
    import random
    rng = random.Random(4)
    P = []
    for i, pts in enumerate(strands):
        pearls = []
        for (a, b) in zip(pts[:-1], pts[1:]):
            L = math.dist(a, b)
            n = max(1, int(L / (pearl_r * 2.3)))
            for k in range(n):
                t = k / n
                p = tuple(a[j] + (b[j] - a[j]) * t for j in range(3))
                jit = (rng.uniform(-1, 1) * pearl_r * 0.8, rng.uniform(-1, 1) * pearl_r * 0.8, 0)
                pearls.append(cq.Solid.makeSphere(pearl_r * rng.uniform(0.8, 1.1), cq.Vector(p[0] + jit[0], p[1] + jit[1], p[2]),
                                                  angleDegrees1=-90, angleDegrees2=90))
        P.append((f"strand {i}", cq.Compound.makeCompound(pearls), mat))
    return P


def leaf_at(base, tip, width, view=(0.0, -1.0, 0.0), tilt_deg=0.0, curl=0.3, kind="broad", thick=2.0):
    """A leaf blade from a measured base point to a measured tip (mm, world), its face turned toward `view` (the
    direction it is seen from), then tilted `tilt_deg` about its own axis. For leaves traced in a photo: the blade
    then shows its full width to the camera, as in the picture."""
    import numpy as np
    b, t = np.asarray(base, float), np.asarray(tip, float)
    L = float(np.linalg.norm(t - b))
    d = (t - b) / L
    v = np.asarray(view, float)
    w = np.cross(d, v)
    if np.linalg.norm(w) < 1e-6:
        w = np.cross(d, [0, 0, 1.0])
    w /= np.linalg.norm(w)
    a = math.radians(tilt_deg)
    n = np.cross(d, w)
    w2 = math.cos(a) * w + math.sin(a) * n
    n2 = np.cross(d, w2)
    bl = blade(L, width, curl, 0.0, thick, kind)
    loc = cq.Location(cq.Plane(origin=tuple(b), xDir=tuple(d), normal=tuple(n2)))
    return bl.val().moved(loc)


def midrib(base, tip, width, view=(0.0, -1.0, 0.0), r=None):
    """The pale rib along a leaf's middle, a thin bar just in front of the blade."""
    import numpy as np
    b, t = np.asarray(base, float), np.asarray(tip, float)
    v = np.asarray(view, float)
    off = -v * 2.5
    r = r or max(1.6, width * 0.018)
    return cq.Solid.makeCone(r, r * 0.25, float(np.linalg.norm(t - b)) * 0.92, cq.Vector(*(b + off)), cq.Vector(*((t - b) / np.linalg.norm(t - b))))


def traced_plant(leaves, stalk_from=None, leaf_mat="leaf", stem_mat="stem", stem_r=8, kind="broad", label="leaf", rib_mat=None):
    """leaves: [(base, tip, width, tilt_deg)] in mm (world). Stalks run from `stalk_from` (the soil) to each base;
    rib_mat adds a midrib to each blade."""
    P = []
    for i, (b, t, w, tilt) in enumerate(leaves):
        P.append((f"{label} {i}", leaf_at(b, t, w, tilt_deg=tilt, kind=kind), leaf_mat))
        if rib_mat:
            P.append((f"rib {i}", midrib(b, t, w), rib_mat))
        if stalk_from is not None:
            try:
                mid = tuple((stalk_from[j] * 0.6 + b[j] * 0.4) + (0, 0, 60)[j] for j in range(3))
                P.append((f"stalk {i}", S.spline_tube([tuple(stalk_from), mid, tuple(b)], stem_r), stem_mat))
            except Exception:
                P.append((f"stalk {i}", S.tube([tuple(stalk_from), tuple(b)], stem_r), stem_mat))
    return P


def plume_at(base, tip, r, view=(0.0, -1.0, 0.0)):
    """A pampas plume (fluffy spindle) from a measured base to a measured tip, with its thin stalk below the base."""
    import numpy as np
    b, t = np.asarray(base, float), np.asarray(tip, float)
    L = float(np.linalg.norm(t - b)); d = (t - b) / L
    w = np.cross(d, np.asarray(view, float)); w /= (np.linalg.norm(w) or 1.0)
    n = np.cross(d, w)
    body, _ = plume(L, r, 0.0, 0.0)
    loc = cq.Location(cq.Plane(origin=tuple(b), xDir=tuple(d), normal=tuple(n)))
    return body.val().moved(loc)


def plume_fibres(base, tip, r, n=46, fibre_len=None, seed=0):
    """A pampas plume as real fluff: n thin tapered fibres springing from a spine between base and tip, longest in
    the lower middle, pointing outward and up. Reads soft in a render where a solid spindle reads as a leaf."""
    import numpy as np
    import random as _r
    rng = _r.Random(seed)
    b, t = np.asarray(base, float), np.asarray(tip, float)
    L = float(np.linalg.norm(t - b)); d = (t - b) / L
    a = np.cross(d, [0, 0, 1.0]) if abs(d[2]) < 0.95 else np.cross(d, [1.0, 0, 0])
    a /= np.linalg.norm(a); c = np.cross(d, a)
    fl = fibre_len or r * 1.9
    solids = [cq.Solid.makeCylinder(2.0, L, cq.Vector(*b), cq.Vector(*d))]
    for k in range(n):
        s = rng.uniform(0.06, 0.98)
        env = math.sin(math.pi * (0.1 + 0.9 * s)) ** 0.7 * (1 - 0.55 * s)
        ang = rng.uniform(0, 2 * math.pi)
        out = math.cos(ang) * a + math.sin(ang) * c
        dirv = 0.55 * d + 0.83 * out
        dirv /= np.linalg.norm(dirv)
        p0 = b + d * (s * L)
        ln = fl * env * rng.uniform(0.7, 1.15) + 8
        solids.append(cq.Solid.makeCone(3.4, 0.6, ln, cq.Vector(*p0), cq.Vector(*dirv)))
    return cq.Compound.makeCompound(solids)


# ------------------------------------------------------------------- office plants: Monstera, palm, planters
def pot_with_leaves(pot_r, pot_h, leaves, pot="pot_terracotta", leaf="leaf", stem="stem"):
    """A round planter with given leaves [(base, tip, width, kind)] in world-like local coordinates (pot base at the
    origin). Each leaf gets a thin stalk from the soil to its base."""
    out = [("pot", S.spline_lathe([(pot_r * 0.82, 0), (pot_r * 0.9, pot_h * 0.3), (pot_r, pot_h * 0.95), (pot_r * 1.02, pot_h)]), pot),
           ("soil", S.cyl(pot_r * 0.95, 8, at=(0, 0, pot_h - 30)), "soil")]
    for b, tp, wdt, kind in leaves:
        try:
            out.append(("leaf", leaf_at(b, tp, wdt, kind=kind, curl=0.25), leaf))
            p0 = (b[0] * 0.3, b[1] * 0.3, pot_h - 25)
            if math.dist(p0, b) > 20:
                out.append(("stalk", S.tube([p0, tuple(b)], 5 if kind == "broad" else 3), stem))
        except Exception:
            pass
    return out


def _frame_to(shape, origin, xdir, normal):
    """Move a shape built in its own XY frame (x along the leaf, z its face normal) to origin with those axes."""
    pl = cq.Plane(origin=tuple(map(float, origin)), xDir=tuple(map(float, xdir)), normal=tuple(map(float, normal)))
    return shape.moved(cq.Location(pl))


def monstera_leaf(L, W=None, slits=6, holes=True, thick=2.0, seed=0):
    """A split-leaf (Monstera) blade in its own frame: base at the origin, midrib along +x, face toward +z. Heart-
    shaped outline with basal lobes, deep slits from the edge toward the midrib, and a row of holes beside it."""
    rng = np.random.default_rng(seed)
    W = W or 0.85 * L
    ts = np.linspace(0, 1, 60)
    half = W / 2 * np.clip(1 - ((ts - 0.4) / 0.6) ** 2, 0, 1) ** 0.7     # widest at 40 % of the length
    side = [(L * t, h) for t, h in zip(ts, half)]
    # heart-shaped base: the rounded basal lobes reach back past the stalk, with the sinus at the origin
    lobe = [(-0.05 * L, 0.07 * W), (-0.085 * L, 0.16 * W), (-0.085 * L, 0.25 * W), (-0.05 * L, 0.31 * W)]
    # slits: wedges cut from the edge toward the midrib, slanted toward the base like the real leaf. The outline is
    # built with x increasing along each half, and the edge samples inside a slit's mouth are replaced by the slit,
    # so the polygon never folds back on itself (the first version inserted the notch after a later sample).
    cuts = []
    for c in sorted(rng.uniform(0.22, 0.86, 3 * slits)):
        if len(cuts) < slits and all(abs(c - c0) > 0.075 for c0 in cuts):
            cuts.append(c)
    w = 0.026 * L                                         # half width of a slit's mouth at the edge
    def edge_y(x):
        return float(np.interp(x, [p[0] for p in side], [p[1] for p in side]))
    def slitted(sign):
        out = [p for p in lobe]
        xs_ = [p[0] for p in side if p[0] > 0.04 * L]
        for c in cuts:
            xs_ = [x for x in xs_ if abs(x - c * L) > w] + [c * L - w, c * L + w]
        xs_ = sorted(xs_)
        depth = {c: 0.5 + 0.2 * rng.random() for c in cuts}
        for x in xs_:
            out.append((x, edge_y(x)))
            for c in cuts:
                if abs(x - (c * L - w)) < 1e-9:
                    yi = max(0.19 * W, edge_y(c * L) * (1 - depth[c]))   # roots stay clear of the holes
                    xi = c * L - 0.035 * L                    # the slit's root lies nearer the base
                    out += [(xi - 0.12 * w, yi), (xi + 0.12 * w, yi)]
        return [(x, sign * y) for x, y in out]
    up = slitted(1)
    down = slitted(-1)[::-1]
    poly = [(0, 0)] + up + [(L, 0)] + down
    clean = []
    for p in poly:
        if not clean or math.dist(p, clean[-1]) > 0.5:
            clean.append(p)
    blade = cq.Workplane("XY").polyline(clean).close().extrude(thick)
    if holes:
        roots = [c - 0.035 for c in cuts]
        spots = [(a + b) / 2 for a, b in zip(roots, roots[1:])] if len(roots) > 1 else list(np.linspace(0.3, 0.78, 4))
        for t in spots:                                   # one hole between two slits on each side of the midrib
            for s in (-1, 1):
                r = 0.018 * L * (0.7 + 0.6 * rng.random())
                try:
                    blade = blade.cut(cq.Workplane("XY").ellipse(1.5 * r, r).extrude(thick + 2).translate((t * L, s * 0.11 * W, -1)))
                except Exception:
                    pass
    return blade.val()


def monstera(height, spread, pot_top, n=11, seed=0, leaf="leaf", stem="stem", split=True):
    """A Monstera in a planter: leaves on long stalks from the soil at pot_top, rising to `height` (floor to the top
    leaf) and spreading over `spread` (mm, across)."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        th = 2 * math.pi * i / n + rng.normal(0, 0.25)
        hfrac = 0.45 + 0.55 * (i % 4) / 3 * rng.uniform(0.8, 1.0)
        L = rng.uniform(0.26, 0.38) * spread
        reach = rng.uniform(0.15, 0.32) * spread
        zb = pot_top + (height - pot_top - 0.25 * L) * hfrac
        base = np.array([reach * math.cos(th), reach * math.sin(th), zb])
        soil = np.array([0.05 * spread * math.cos(th), 0.05 * spread * math.sin(th), pot_top - 20])
        mid = (soil + base) / 2 + np.array([0, 0, 0.15 * (zb - pot_top)])
        try:
            out.append(("stalk", S.spline_tube([tuple(soil), tuple(mid), tuple(base)], 6), stem))
        except Exception:
            out.append(("stalk", S.tube([tuple(soil), tuple(base)], 6), stem))
        outward = np.array([math.cos(th), math.sin(th), 0.0])
        droop = math.radians(rng.uniform(15, 45))
        xdir = outward * math.cos(droop) - np.array([0, 0, math.sin(droop)])
        side = np.cross([0, 0, 1.0], outward)
        normal = np.cross(xdir, side)
        if normal[2] < 0:
            normal = -normal
        twist = rng.normal(0, 0.3)
        normal = normal * math.cos(twist) + side * math.sin(twist)
        blade = None
        for kw in (({}, {"holes": False}, {"holes": False, "slits": 0}) if split else ({"holes": False, "slits": 0},)):
            try:
                b = monstera_leaf(L, W=(None if split else 0.38 * L), seed=seed * 100 + i, **kw)
                if b.isValid() and b.Volume() > 10:
                    blade = b; break
            except Exception:
                continue
        if blade is not None:
            out.append(("leaf", _frame_to(blade, base, xdir, normal), leaf))
    return out


def palm(height, spread, pot_top, n=12, leaflets=22, seed=0, leaf="leaf_palm", stem="stem"):
    """A Kentia/Areca-type palm: fronds on arching rachises from the soil, each with narrow leaflets on both sides,
    longest at mid-frond."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        th = 2 * math.pi * i / n + rng.normal(0, 0.3)
        lean = math.radians(rng.uniform(8, 38))
        Lf = rng.uniform(0.75, 1.0) * max(height - pot_top, 300) / max(math.cos(lean) * 0.85, 0.4)
        outward = np.array([math.cos(th), math.sin(th), 0.0])
        p0 = np.array([0.04 * spread * math.cos(th), 0.04 * spread * math.sin(th), pot_top - 20])
        d0 = outward * math.sin(lean) + np.array([0, 0, math.cos(lean)])
        p1 = p0 + d0 * 0.55 * Lf
        p2 = p1 + outward * min(0.45 * Lf, 0.4 * spread) + np.array([0, 0, -0.10 * Lf + 0.25 * Lf * math.cos(lean)])
        pts = [p0 + (p1 - p0) * t for t in (0, 0.5, 1.0)] + [p1 + (p2 - p1) * 0.5, p2]
        try:
            out.append(("rachis", S.spline_tube([tuple(p) for p in pts], 4), stem))
        except Exception:
            out.append(("rachis", S.tube([tuple(p0), tuple(p1), tuple(p2)], 4), stem))
        lfs = []
        for k in range(leaflets):
            t = 0.2 + 0.78 * k / (leaflets - 1)
            q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
            tan = 2 * (1 - t) * (p1 - p0) + 2 * t * (p2 - p1); tan /= np.linalg.norm(tan)
            side = np.cross(tan, [0, 0, 1.0]); side /= (np.linalg.norm(side) + 1e-9)
            ll = (0.08 + 0.30 * math.sin(math.pi * min(t * 1.1, 1.0))) * Lf * 0.6
            for s in (-1, 1):
                dirv = s * side * 0.75 + tan * 0.55 - np.array([0, 0, 0.35]); dirv /= np.linalg.norm(dirv)
                nrm = np.cross(dirv, tan); nrm = nrm if nrm[2] > 0 else -nrm
                w = max(14.0, 0.06 * ll)
                poly = [(0, 0), (0.15 * ll, w / 2), (0.75 * ll, w / 2.4), (ll, 0), (0.75 * ll, -w / 2.4), (0.15 * ll, -w / 2)]
                blade = cq.Workplane("XY").polyline(poly).close().extrude(1.2).val()
                lfs.append(_frame_to(blade, q, dirv, nrm))
        out.append(("fronds", cq.Compound.makeCompound(lfs), leaf))
    return out


def planter(r, h, mat="pot_terracotta"):
    return [("pot", S.spline_lathe([(r * 0.82, 0), (r * 0.9, h * 0.3), (r, h * 0.95), (r * 1.02, h)]), mat),
            ("soil", S.cyl(r * 0.95, 8, at=(0, 0, h - 30)), "soil")]
