"""Geometry consistency of a whole model, as numbers: objects that float, hang in the air or cut into each other.

    from cadanything.check import check
    rep = check(model, wall_mounted=r"(mirror|shelf|lamp|poster|frame|pegboard)", floor=r"^(Floor|Room)")
    print(rep["text"])                 # rep["penetrations"], rep["floating"], rep["unsupported"]

Every surface is sampled about every 6.5 mm (dense enough that each 20 mm cell holds both faces of a part); each part becomes height columns on a 20 mm grid. PENETRATION: a sample
of object A lies inside a part of object B by more than `tol` (default 8 mm) vertically and the part holds that
height in the 8 neighbouring cells too (so touching faces and thin walls do not count). FLOATING: an object touches
nothing and is not on the floor. UNSUPPORTED: it touches something, but nothing lies under its lowest points within
15 mm (wall-mounted objects are not checked for support). Works in metres internally; reports in mm.
"""
import re

import numpy as np

from .mesh import model_triangles

CELL = 0.02


def object_of(label):
    return label.split(" | ")[0] if " | " in label else label.split(" ")[0]


def sample(T, spacing, rng):
    """Points on the triangles T (n,3,3): vertices plus random points, ~one per spacing^2."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    k = np.maximum(0, np.round(area / spacing ** 2)).astype(int)
    idx = np.repeat(np.arange(len(T)), k)
    u, v = rng.random(len(idx)), rng.random(len(idx))
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    pts = a[idx] + u[:, None] * (b[idx] - a[idx]) + v[:, None] * (c[idx] - a[idx])
    return np.concatenate([T.reshape(-1, 3), pts])


def key2(xy):
    ij = np.floor(xy / CELL).astype(np.int64)
    return ij[:, 0] * 1_000_003 + ij[:, 1]


def check(model, skip=r"^$", wall_mounted=r"(poster|tv|window|mirror|frame|shelf|lamp|light|clock|bracket|print|pegboard|board|curtain|sign)",
          floor=r"^(Floor|Room|Ground|Walls?)\b", tol_mm=8.0, spacing_mm=6.5, top=40, allow=()):
    """Consistency report of a cadanything Model (see the module notes). allow: object pairs that are meant to
    overlap (a plant rooted in its soil, a cushion pressed into a seat); they are listed, not reported.
    The report also lists what was left out: the objects skipped (`skip`), the allowed pairs that overlap, and the
    objects exempted from the support test (`wall_mounted`), in "text" and as "skipped", "allowed", "exempted"."""
    tol, spacing = tol_mm / 1000.0, spacing_mm / 1000.0
    rng = np.random.default_rng(0)
    skip = re.compile(skip)
    P, PART, OBJ = [], [], []
    labels, objects, obj_index, skipped = [], [], {}, []
    for label, mat, T in model_triangles(model, 1.0, 0.4):
        T = T / 1000.0
        o = object_of(label)
        if skip.search(label) or skip.search(o):
            if o not in skipped:
                skipped.append(o)
            continue
        pts = sample(T, spacing, rng)
        pid = len(labels); labels.append(label)
        oid = obj_index.setdefault(o, len(objects))
        if oid == len(objects):
            objects.append(o)
        P.append(pts); PART.append(np.full(len(pts), pid)); OBJ.append(np.full(len(pts), oid))
    P, PART, OBJ = np.concatenate(P), np.concatenate(PART), np.concatenate(OBJ)
    part_obj = np.zeros(len(labels), int)
    part_obj[PART] = OBJ

    # height columns per (cell, part)
    K = key2(P[:, :2])
    order = np.lexsort((PART, K))
    Ks, Ps, Zs = K[order], PART[order], P[order, 2]
    brk = np.r_[0, np.flatnonzero((np.diff(Ks) != 0) | (np.diff(Ps) != 0)) + 1, len(Ks)]
    ck, cp = Ks[brk[:-1]], Ps[brk[:-1]]
    zmin = np.minimum.reduceat(Zs, brk[:-1]); zmax = np.maximum.reduceat(Zs, brk[:-1])
    co = part_obj[cp]
    NP = len(labels)
    comb = ck * NP + cp                      # sorted, since columns are sorted by (cell, part)
    # query: each sample against the columns of its cell
    lo = np.searchsorted(ck, K, "left"); hi = np.searchsorted(ck, K, "right")
    worst = {}
    maxm = int((hi - lo).max())
    for j in range(maxm):
        idx = lo + j
        ok = idx < hi
        q = np.flatnonzero(ok)
        c = idx[q]
        other = co[c] != OBJ[q]
        z = P[q, 2]
        depth = np.minimum(z - zmin[c], zmax[c] - z)
        hit = other & (depth > tol)
        # inside sideways too: the same part must hold z in the 8 neighbouring cells (else it is a touching face)
        hq, hc = q[hit], c[hit]
        inside = np.ones(len(hq), bool)
        for off in (1, -1, 1_000_003, -1_000_003, 1_000_004, 1_000_002, -1_000_002, -1_000_004):   # 8 neighbours
            nk = (ck[hc] + off) * NP + cp[hc]
            pos = np.searchsorted(comb, nk)
            pos = np.minimum(pos, len(comb) - 1)
            found = comb[pos] == nk
            zq = P[hq, 2]
            inside &= found & (zmin[pos] - 1e-6 <= zq) & (zq <= zmax[pos] + 1e-6)
        hit_idx = np.flatnonzero(hit)[inside]
        for s_, cc, d in zip(q[hit_idx], c[hit_idx], depth[hit_idx]):
            pair = tuple(sorted((objects[OBJ[s_]], objects[co[cc]])))
            if d > worst.get(pair, (0,))[0]:
                worst[pair] = (float(d), P[s_].round(3).tolist(), labels[PART[s_]], labels[cp[cc]])

    # contact and support
    touching = np.zeros(len(objects), bool)
    for shift in (0.0, CELL / 2, CELL / 4, 3 * CELL / 4):     # offset grids: a contact on a cell boundary is never missed                    # two grids, so a contact on a cell boundary is not missed
        V = np.floor((P + shift) / CELL).astype(np.int64)
        vkey = (V[:, 0] * 1_000_003 + V[:, 1]) * 1_000_003 + V[:, 2]
        uv, inv = np.unique(vkey, return_inverse=True)
        nobj_in_voxel = np.zeros(len(uv), int)
        pairs = np.unique(np.c_[inv, OBJ], axis=0)
        np.add.at(nobj_in_voxel, pairs[:, 0], 1)
        touching[np.unique(OBJ[nobj_in_voxel[inv] >= 2])] = True
    floor_re, wall_re = re.compile(floor, re.I), re.compile(wall_mounted, re.I)
    obj_labels = {}
    for pid, lb in enumerate(labels):
        obj_labels.setdefault(part_obj[pid], []).append(lb)
    named = lambda rx, oid: bool(rx.search(objects[oid]) or any(rx.search(lb) for lb in obj_labels.get(oid, [])))
    floating, unsupported = [], []
    exempted = [o for oid, o in enumerate(objects) if not floor_re.search(o) and named(wall_re, oid)]
    for oid, o in enumerate(objects):
        if floor_re.search(o):
            continue
        m = OBJ == oid
        z0 = P[m, 2].min()
        if z0 < 0.004:
            continue
        if not touching[oid]:
            floating.append((o, round(float(z0), 3))); continue
        if named(wall_re, oid):
            continue
        bottom = P[m][P[m, 2] < z0 + 0.01]
        kb = key2(bottom[:, :2])
        supported, gap = False, 9.0
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                kk = kb + dx * 1_000_003 + dy
                l2, h2 = np.searchsorted(ck, kk, "left"), np.searchsorted(ck, kk, "right")
                for j in range(int((h2 - l2).max()) if len(kk) else 0):
                    idx = l2 + j; ok = idx < h2
                    c = idx[ok]; zb = bottom[ok, 2]
                    oth = co[c] != oid
                    below = oth & (zmax[c] <= zb + 0.01)
                    if below.any():
                        g = (zb - zmax[c])[below]
                        gap = min(gap, float(np.abs(g).min()))
                        if (np.abs(g) < 0.015).any():
                            supported = True
        if not supported:
            unsupported.append((o, round(float(z0), 3), round(gap, 3) if gap < 9 else None))

    allowed = {tuple(sorted(p)) for p in allow}
    pen = sorted(((k, v) for k, v in worst.items() if k not in allowed), key=lambda kv: -kv[1][0])
    ok_pairs = [k for k in worst if k in allowed]
    skipped = [o for o in skipped if o not in obj_index]          # an object with some parts kept is checked
    L = [f"{len(objects)} objects, {len(labels)} parts, {len(P)} samples",
         "skipped (not checked): " + (", ".join(skipped) or "none"),
         "exempted from the support test (wall_mounted): " + (", ".join(exempted) or "none"),
         f"PENETRATIONS deeper than {tol * 1000:.0f} mm: {len(pen)} pairs (deepest first)"]
    for (o1, o2), (d, at, l1, l2) in pen[:top]:
        L.append(f"  {d * 1000:5.0f} mm  {o1}  <->  {o2}   at {[round(1000 * v) for v in at]} mm   [{l1} / {l2}]")
    if ok_pairs:
        L.append("allowed contacts (meant to overlap): " + "; ".join(f"{a} / {b}" for a, b in ok_pairs))
    L.append(f"FLOATING (touch nothing, not on the floor): {len(floating)}")
    L += [f"  {o}  (lowest point z {z0 * 1000:.0f} mm)" for o, z0 in floating]
    L.append(f"UNSUPPORTED (touch something, nothing under the lowest points within 15 mm): {len(unsupported)}")
    L += [f"  {o}  (lowest z {z0 * 1000:.0f} mm, nearest surface below " + ("none" if g is None else f"{g * 1000:.0f} mm away") + ")"
          for o, z0, g in unsupported]
    return {"penetrations": [[o1, o2, round(d * 1000, 1), [round(1000 * v) for v in at], l1, l2] for (o1, o2), (d, at, l1, l2) in pen],
            "floating": floating, "unsupported": unsupported, "skipped": skipped, "exempted": exempted,
            "allowed": [list(k) for k in ok_pairs], "text": "\n".join(L)}
