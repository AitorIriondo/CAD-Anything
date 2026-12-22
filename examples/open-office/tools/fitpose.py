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
    sil = np.zeros(shape, np.uint8)
    tri = uv[F]
    ok = np.isfinite(tri).all(axis=(1, 2))
    cv2.fillPoly(sil, list(np.round(tri[ok]).astype(np.int32)), 1)
    return sil.astype(bool)


def fit(parts, mask, cam, x, y, yaw, z=0.0, k=1 / 6, steps=((250, 30), (100, 12), (40, 5)), weight_out=1.0):
    """Returns (x, y, yaw, iou, iou_start)."""
    V, F = _tris(parts)
    small = cv2.resize(mask.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_AREA) > 0
    ys, xs = np.nonzero(small)
    y0, y1 = max(0, ys.min() - 80), min(small.shape[0], ys.max() + 80)
    x0, x1 = max(0, xs.min() - 80), min(small.shape[1], xs.max() + 80)
    win = small[y0:y1, x0:x1]

    def score(px, py, pa):
        s = silhouette(V, F, cam, px, py, z, pa, small.shape, k)[y0:y1, x0:x1]
        inter = (s & win).sum(); uni = (s | win).sum()
        return inter / max(uni, 1)
    best = (x, y, yaw); bs = score(*best); s0 = bs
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
