"""Plants as CAD: leaves are thin lofted solids with a midrib curl and a droop, on stems and petioles; good enough to
read as the right plant at a few metres. Each builder returns [(label, shape, material)], the pot's bottom at z = 0.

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
