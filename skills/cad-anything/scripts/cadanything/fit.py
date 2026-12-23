"""Fit a parametric object's place and turn to its outline in a photo, and a five-star base to the casters it shows.

    from cadanything.fit import mesh_of, fit_pose, iou_at, caster_points, base_centre, fit_star
    VF = mesh_of(parts)                                   # triangles once, reused for every pose
    x, y, yaw, iou, iou0 = fit_pose(parts, mask, cam, x0, y0, yaw0, V_F=VF, ignore=in_front)
    pts = caster_points(mask)                             # floor points of the casters (px)
    c, how = base_centre(pts, cam, forward)               # base centre on the floor from a circle through them
    c, turn, rms = fit_star(pts, cam, c)                  # the star's centre and turn from its five casters

The object's triangles are projected with the solved camera and filled; (x, y, yaw) moves to maximise the overlap
(IoU) with the mask by coordinate descent with shrinking steps. A fraction of a second per object at 1/5 of the
photo's size. Triangles behind or within 200 mm of the camera are left out, so a pose that puts the object behind
the camera cannot score. `ignore` marks pixels where other things stand in front: the model may extend there unseen
without penalty (a chair partly behind a desk is fitted on its visible part).
"""
from __future__ import annotations

import math

import numpy as np


def mesh_of(parts, tol=4.0, ang=0.6):
    """One triangle mesh (V, F) of [(label, shape, material)] parts, coarse enough for silhouettes."""
    from .mesh import triangles
    from .model import as_shape
    Vs, Fs, off = [], [], 0
    for _, s, _ in parts:
        V, F = triangles(as_shape(s), tol, ang)
        Vs.append(V)
        Fs.append(F + off)
        off += len(V)
    return np.vstack(Vs), np.vstack(Fs)


def silhouette(V, F, cam, x, y, z, yaw_deg, shape, k, near=200.0, fill="union"):
    """Filled outline (bool image of `shape`, photo scaled by k) of the mesh turned by yaw about z and moved to x, y, z.

    fill="union" fills every triangle on its own, so the outline is solid. fill="evenodd" is the single cv2.fillPoly
    call of the first open-office version, where overlapping triangles (front and back faces) cancel and the outline
    has holes; kept only to reproduce results made with it."""
    import cv2
    a = math.radians(yaw_deg)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    P = V @ Rz.T + (x, y, z)
    uv = cam.project(P) * k
    dep = (P - cam.pos) @ cam.R[2]
    sil = np.zeros(shape, np.uint8)
    tri = uv[F]
    ok = np.isfinite(tri).all(axis=(1, 2)) & (dep[F] > near).all(axis=1)      # nothing behind or at the camera
    polys = np.round(tri[ok]).astype(np.int32)
    if fill == "evenodd":
        cv2.fillPoly(sil, list(polys), 1)
    else:
        for q in polys:
            cv2.fillConvexPoly(sil, q, 1)
    return sil.astype(bool)


def fit_pose(parts, mask, cam, x, y, yaw, z=0.0, k=1 / 6, steps=((250, 30), (100, 12), (40, 5)), ignore=None,
             starts=None, V_F=None, yaw_range=None, xy_box=None, fill="union"):
    """Place (x, y) and turn (yaw deg) that make the projected object overlap `mask` best.

    Returns (x, y, yaw, iou, iou_start). steps: (mm, deg) per stage. starts: extra yaw starting values (the best is
    kept). yaw_range, xy_box: hard limits (lo, hi) and (x0, x1, y0, y1). V_F: a mesh from mesh_of, to skip meshing.
    fill: see silhouette. The mask is shrunk by k with area averaging, so parts thinner than about 1/k px vanish.
    """
    import cv2
    V, F = V_F if V_F is not None else mesh_of(parts)
    small = cv2.resize(mask.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_AREA) > 0
    ign = None if ignore is None else cv2.resize(ignore.astype(np.uint8), None, fx=k, fy=k,
                                                  interpolation=cv2.INTER_NEAREST) > 0
    ys, xs = np.nonzero(small)
    y0, y1 = max(0, ys.min() - 80), min(small.shape[0], ys.max() + 80)
    x0, x1 = max(0, xs.min() - 80), min(small.shape[1], xs.max() + 80)
    win = small[y0:y1, x0:x1]
    iw = None if ign is None else ign[y0:y1, x0:x1] & ~win

    def score(px, py, pa):
        if yaw_range is not None and not (yaw_range[0] <= pa <= yaw_range[1]):
            return -1.0
        if xy_box is not None and not (xy_box[0] <= px <= xy_box[1] and xy_box[2] <= py <= xy_box[3]):
            return -1.0
        s = silhouette(V, F, cam, px, py, z, pa, small.shape, k, fill=fill)[y0:y1, x0:x1]
        if iw is not None:
            s = s & ~iw
        return (s & win).sum() / max((s | win).sum(), 1)
    best = (x, y, yaw)
    bs = score(*best)
    s0 = bs
    for a0 in (starts or []):
        sc = score(x, y, a0)
        if sc > bs:
            best, bs = (x, y, a0), sc
    for dxy, da in steps:
        improved = True
        while improved:
            improved = False
            for cand in ((best[0] + dxy, best[1], best[2]), (best[0] - dxy, best[1], best[2]),
                         (best[0], best[1] + dxy, best[2]), (best[0], best[1] - dxy, best[2]),
                         (best[0], best[1], best[2] + da), (best[0], best[1], best[2] - da)):
                sc = score(*cand)
                if sc > bs + 1e-4:
                    best, bs, improved = cand, sc, True
    return best[0], best[1], best[2], bs, s0


def iou_at(parts_or_VF, mask, cam, x, y, yaw, z=0.0, k=1 / 5, ignore=None, fill="union"):
    """Overlap of the projected object with the outline at one pose (the same rules as fit_pose)."""
    import cv2
    V, F = parts_or_VF if isinstance(parts_or_VF, tuple) else mesh_of(parts_or_VF)
    small = cv2.resize(mask.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_AREA) > 0
    s = silhouette(V, F, cam, x, y, z, yaw, small.shape, k, fill=fill)
    if ignore is not None:
        ign = cv2.resize(ignore.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST) > 0
        s = s & ~(ign & ~small)
    return (s & small).sum() / max((s | small).sum(), 1)


# ------------------------------------------------------------------------------------- five-star bases on casters
def caster_points(mask, band=0.14, min_area=30, max_width=0.4):
    """Floor points (u, v) of the casters of a chair outline: the blobs of the outline's bottom band (its lowest
    `band` share), each its lowest pixel. Blobs wider than max_width of the outline are not casters."""
    import cv2
    ys, xs = np.nonzero(mask)
    v0, v1 = ys.min(), ys.max()
    b = mask.copy()
    b[: int(v1 - band * (v1 - v0))] = False
    b = cv2.dilate(b.astype(np.uint8), np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(b, 8)
    pts = []
    for i in range(1, n):
        _, _, w, _, a = st[i]
        if a < min_area or w > max_width * (xs.max() - xs.min() + 1):
            continue
        yy, xx = np.nonzero((lab == i) & mask)
        if len(yy):
            j = np.argmax(yy)
            pts.append((float(xx[j]), float(yy[j])))
    return pts


def base_centre(pts, cam, forward, R=320.0):
    """Centre (x, y) on the floor of a base whose casters stand on a circle of radius R, from the caster floor points
    seen (px). forward: the camera's viewing direction (its first two components are used); the camera sees the
    front of the base, so the centre lies behind the casters. Returns (centre, how)."""
    from scipy.optimize import least_squares
    fw = np.asarray(forward, float)[:2]
    P = np.array([cam.ground_point(u, v, 0.0) for u, v in pts])
    if len(P) >= 3:
        sols = [least_squares(lambda c: np.hypot(*(P - c).T) - R, P.mean(0) + s * fw * R).x for s in (1, -1)]
        c = max(sols, key=lambda c: (c - P.mean(0)) @ fw)
        if (c - P.mean(0)) @ fw < 0:
            c = P.mean(0) + fw * 0.6 * R
        return c, "fitted to %d casters" % len(P)
    if len(P) == 2:
        mid = P.mean(0)
        d = np.linalg.norm(P[1] - P[0])
        nrm = np.array([-(P[1] - P[0])[1], (P[1] - P[0])[0]]) / max(d, 1e-6)
        if nrm @ fw < 0:
            nrm = -nrm
        return mid + nrm * math.sqrt(max(R * R - (d / 2) ** 2, 0)), "from 2 casters"
    return P[0] + fw * R, "from 1 caster"


def fit_star(pts, cam, c0, R=320.0, arms=5):
    """The star base (arms casters on radius R) whose projected casters lie nearest the casters seen (px): its
    centre (x, y), absolute turn (deg, the first arm from +x) and rms distance (px), least squares from many turns."""
    from scipy.optimize import least_squares
    U = np.array(pts, float)
    step = 360.0 / arms

    def res(q):
        ang = np.radians(q[2] + step * np.arange(arms))
        C = cam.project(np.c_[q[0] + R * np.cos(ang), q[1] + R * np.sin(ang), np.zeros(arms)])
        return np.linalg.norm(U[:, None, :] - C[None, :, :], axis=2).min(1)
    best = None
    for a0 in range(0, int(step), 6):
        s = least_squares(res, [c0[0], c0[1], a0], x_scale=[100, 100, 10])
        if best is None or s.cost < best.cost:
            best = s
    return best.x[:2], float(best.x[2]), float(np.sqrt(np.mean(best.fun ** 2)))
