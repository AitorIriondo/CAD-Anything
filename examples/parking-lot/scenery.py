"""Planting and building pieces for the parking lot: trees with branches and a leafy crown, a clipped hedge, and a
simple two-storey facade. All CadQuery solids in mm.

Leaves are clusters: small flattened icosahedra (20 faces each), jittered in size, flattening and colour, placed
around the branch tips and over the crown's outer shell, so the crown reads as foliage, not as balls.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path

import numpy as np
import cadquery as cq

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "cad-anything" / "scripts"))
from cadanything import shapes as S           # noqa: E402

_PHI = (1 + 5 ** 0.5) / 2
_ICO_V = np.array([(-1, _PHI, 0), (1, _PHI, 0), (-1, -_PHI, 0), (1, -_PHI, 0), (0, -1, _PHI), (0, 1, _PHI), (0, -1, -_PHI),
                   (0, 1, -_PHI), (_PHI, 0, -1), (_PHI, 0, 1), (-_PHI, 0, -1), (-_PHI, 0, 1)], float)
_ICO_V /= np.linalg.norm(_ICO_V[0])
_ICO_F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
          (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
          (8, 6, 7), (9, 8, 1)]


def cluster(c, r, flat=0.6, rot=0.0):
    """A leaf cluster: an icosahedron of radius r at c, flattened in z and turned about z."""
    ca, sa = math.cos(rot), math.sin(rot)
    V = _ICO_V * r
    V = np.c_[V[:, 0] * ca - V[:, 1] * sa, V[:, 0] * sa + V[:, 1] * ca, V[:, 2] * flat] + np.asarray(c)
    faces = [cq.Face.makeFromWires(cq.Wire.makePolygon([cq.Vector(*V[i]) for i in f], close=True)) for f in _ICO_F]
    return cq.Solid.makeSolid(cq.Shell.makeShell(faces))


def tapered(points, r0, r1):
    """A branch: a chain of cylinders along the points, the radius falling from r0 to r1, with spheres at the joints."""
    out = []
    n = len(points) - 1
    for i in range(n):
        a, b = np.array(points[i], float), np.array(points[i + 1], float)
        r = r0 + (r1 - r0) * (i + 0.5) / n
        d = b - a; L = float(np.linalg.norm(d))
        cyl = cq.Solid.makeCylinder(r, L, cq.Vector(*a), cq.Vector(*(d / L)))
        out.append(cyl)
        out.append(cq.Solid.makeSphere(r, cq.Vector(*b), angleDegrees1=-90, angleDegrees2=90))
    return out


def tree(x, y, z_ground, z_root, height, crown_d, seed, n_leaves=320, mats=("leaf_a", "leaf_b", "leaf_c", "leaf_d")):
    """[(label, shape, material)]: trunk from z_root, 5-6 branches from the fork, n_leaves clusters in the crown."""
    rnd = random.Random(seed)
    fork = z_ground + 0.42 * height
    parts = [("trunk", cq.Compound.makeCompound(tapered([(x, y, z_root), (x, y, z_ground + 0.2 * height), (x + 15, y - 10, fork)], 75, 55)), "bark")]
    tips = []
    branches = []
    nb = rnd.randint(5, 6)
    for k in range(nb):
        a = 2 * math.pi * k / nb + rnd.uniform(-0.3, 0.3)
        reach = crown_d * rnd.uniform(0.30, 0.42)
        up = height * rnd.uniform(0.32, 0.48)
        p1 = (x + 0.35 * reach * math.cos(a), y + 0.35 * reach * math.sin(a), fork + 0.35 * up)
        p2 = (x + 0.75 * reach * math.cos(a + 0.15), y + 0.75 * reach * math.sin(a + 0.15), fork + 0.75 * up)
        p3 = (x + reach * math.cos(a + 0.25), y + reach * math.sin(a + 0.25), fork + up)
        branches += tapered([(x + 15, y - 10, fork), p1, p2, p3], 42, 14)
        tips += [p2, p3]
    parts.append(("branches", cq.Compound.makeCompound(branches), "bark"))
    zc = fork + 0.45 * height * 0.95
    groups = {m: [] for m in mats}
    for i in range(n_leaves):
        if i < len(tips) * 6:                              # first the clusters around the branch tips
            t = tips[i % len(tips)]
            c = (t[0] + rnd.gauss(0, 160), t[1] + rnd.gauss(0, 160), t[2] + rnd.gauss(40, 140))
        else:                                              # then over the crown's outer shell
            u, v = rnd.uniform(0, 2 * math.pi), rnd.uniform(-0.35, 1.0)
            rr = crown_d / 2 * (rnd.uniform(0.72, 1.0) if rnd.random() < 0.8 else rnd.uniform(0.3, 0.7))
            c = (x + rr * math.cos(u) * math.sqrt(1 - v * v), y + rr * math.sin(u) * math.sqrt(1 - v * v),
                 zc + rr * 0.82 * v)
        r = rnd.uniform(95, 165)
        groups[mats[rnd.randrange(len(mats))]].append(cluster(c, r, rnd.uniform(0.5, 0.75), rnd.uniform(0, math.pi)))
    for m, sol in groups.items():
        if sol:
            parts.append((f"foliage {m[-1]}", cq.Compound.makeCompound(sol), m))
    return parts


def hedge(x0, x1, y0, depth, height, z0, seed, step=170):
    """A clipped hedge: a rounded core and leaf clusters over its sides and top."""
    rnd = random.Random(seed)
    core = S.rounded_box(x1 - x0, depth - 120, height - 80, r_v=120, at=((x0 + x1) / 2, y0 + depth / 2, z0))
    parts = [("core", core, "leaf_d")]
    groups = {"leaf_a": [], "leaf_b": [], "leaf_c": []}
    keys = list(groups)
    x = x0 + 80
    while x < x1 - 80:
        for zz, yy in ((z0 + height - 90, y0 + 0.3 * depth), (z0 + height - 90, y0 + 0.7 * depth), (z0 + 0.8 * height, y0 + 70),
                       (z0 + 0.55 * height, y0 + 70), (z0 + 0.3 * height, y0 + 70), (z0 + 0.8 * height, y0 + depth - 70),
                       (z0 + 0.55 * height, y0 + depth - 70), (z0 + 0.3 * height, y0 + depth - 70)):
            c = (x + rnd.uniform(-60, 60), yy + rnd.uniform(-30, 30), zz + rnd.uniform(-40, 40))
            groups[keys[rnd.randrange(3)]].append(cluster(c, rnd.uniform(95, 140), rnd.uniform(0.7, 0.9), rnd.uniform(0, 3)))
        x += step
    for m, sol in groups.items():
        parts.append((f"leaves {m[-1]}", cq.Compound.makeCompound(sol), m))
    return parts


def facade(x0, x1, y_face, height, storeys, win_w, win_h, n_win, sill_z, z0=0.0):
    """A rendered two-storey wall facing -y with a plinth, window openings with frames, sills and glass, and a cornice."""
    t = 300.0
    wall = S.bx(x0, x1, y_face, y_face + t, z0, height)
    cuts, frames, glass, sills = [], [], [], []
    pitch = (x1 - x0) / n_win
    for s in range(storeys):
        zb = sill_z + s * (height - sill_z) / storeys
        for k in range(n_win):
            xc = x0 + pitch * (k + 0.5)
            cuts.append(S.bx(xc - win_w / 2, xc + win_w / 2, y_face - 1, y_face + 120, zb, zb + win_h))
            fr = S.bx(xc - win_w / 2, xc + win_w / 2, y_face + 80, y_face + 140, zb, zb + win_h).cut(
                S.bx(xc - win_w / 2 + 60, xc + win_w / 2 - 60, y_face + 70, y_face + 150, zb + 60, zb + win_h - 60))
            mull = S.bx(xc - 25, xc + 25, y_face + 90, y_face + 130, zb + 60, zb + win_h - 60)
            frames += [fr, mull]
            glass.append(S.bx(xc - win_w / 2 + 60, xc + win_w / 2 - 60, y_face + 105, y_face + 115, zb + 60, zb + win_h - 60))
            sills.append(S.bx(xc - win_w / 2 - 40, xc + win_w / 2 + 40, y_face - 50, y_face + 80, zb - 50, zb))
    for c_ in cuts:
        wall = wall.cut(c_)
    plinth = S.bx(x0, x1, y_face - 30, y_face, z0, z0 + 450)
    cornice = S.bx(x0, x1, y_face - 120, y_face + t, height - 150, height)
    comp = lambda L: cq.Compound.makeCompound([(s.val() if hasattr(s, "val") else s) for s in L])
    return [("wall", wall, "render_wall"), ("plinth", plinth, "plinth_stone"), ("cornice", cornice, "plinth_stone"),
            ("window frames", comp(frames), "frame_grey"), ("window glass", comp(glass), "window_glass"),
            ("sills", comp(sills), "plinth_stone")]
