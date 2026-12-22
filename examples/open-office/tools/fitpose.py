"""Fit a parametric object's place and turn to its outline in the photo: the object's triangles are projected with
the solved camera and filled, and (x, y, yaw) moves to maximise the overlap (IoU) with the mask. Coordinate descent
with shrinking steps; a fraction of a second per object at 1/6 of the photo's size. (Proposed for cadanything.)"""
import math

import cv2
import numpy as np


def _tris(parts):
    from cadanything.mesh import triangles
    from cadanything.model import as_shape
    Vs, Fs, off = [], [], 0
    for _, s, _ in parts:
        V, F = triangles(as_shape(s), 4.0, 0.6)
        Vs.append(V); Fs.append(F + off); off += len(V)
    return np.vstack(Vs), np.vstack(Fs)


def silhouette(V, F, cam, x, y, z, yaw_deg, shape, k):
    a = math.radians(yaw_deg)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    P = V @ Rz.T + (x, y, z)
    uv = cam.project(P) * k
    dep = (P - cam.pos) @ cam.R[2]
    sil = np.zeros(shape, np.uint8)
    tri = uv[F]
    ok = np.isfinite(tri).all(axis=(1, 2)) & (dep[F] > 200).all(axis=1)      # nothing behind or at the camera
    cv2.fillPoly(sil, list(np.round(tri[ok]).astype(np.int32)), 1)
    return sil.astype(bool)


def fit(parts, mask, cam, x, y, yaw, z=0.0, k=1 / 6, steps=((250, 30), (100, 12), (40, 5)), weight_out=1.0, ignore=None,
        starts=None, V_F=None, yaw_range=None, xy_box=None):
    """Returns (x, y, yaw, iou, iou_start). ignore: pixels where other things stand in front (the model may extend
    there unseen without penalty: a chair partly behind a desk is fitted on its visible part). starts: extra yaw
    starting values (the best start is kept)."""
    V, F = V_F if V_F is not None else _tris(parts)
    small = cv2.resize(mask.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_AREA) > 0
    ign = None if ignore is None else cv2.resize(ignore.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST) > 0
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
        s = silhouette(V, F, cam, px, py, z, pa, small.shape, k)[y0:y1, x0:x1]
        if iw is not None:
            s = s & ~iw
        inter = (s & win).sum(); uni = (s | win).sum()
        return inter / max(uni, 1)
    best = (x, y, yaw); bs = score(*best); s0 = bs
    for a0 in (starts or []):
        sc = score(x, y, a0)
        if sc > bs:
            best, bs = (x, y, a0), sc
    for dxy, da in steps:
        improved = True
        while improved:
            improved = False
            for cand in ((best[0] + dxy, best[1], best[2]), (best[0] - dxy, best[1], best[2]), (best[0], best[1] + dxy, best[2]),
                         (best[0], best[1] - dxy, best[2]), (best[0], best[1], best[2] + da), (best[0], best[1], best[2] - da)):
                sc = score(*cand)
                if sc > bs + 1e-4:
                    best, bs, improved = cand, sc, True
    return best[0], best[1], best[2], bs, s0


def iou_at(parts_or_VF, mask, cam, x, y, yaw, z=0.0, k=1 / 5, ignore=None):
    """The overlap of the projected model with the outline at one pose (same rules as fit)."""
    V, F = parts_or_VF if isinstance(parts_or_VF, tuple) else _tris(parts_or_VF)
    small = cv2.resize(mask.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_AREA) > 0
    s = silhouette(V, F, cam, x, y, z, yaw, small.shape, k)
    if ignore is not None:
        ign = cv2.resize(ignore.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST) > 0
        s = s & ~(ign & ~small)
    return (s & small).sum() / max((s | small).sum(), 1)
