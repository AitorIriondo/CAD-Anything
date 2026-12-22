"""Helpers for the tiny house: the structure-from-motion result as cameras and points in a world frame with z up,
and objects found by SAM 3 in several frames turned into 3D point sets.

Kept with the example for now; candidates for the package (cadanything.sfm) once a second video uses them.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


class SfM:
    def __init__(self, path=HERE / "data" / "sfm.npz"):
        d = np.load(path)
        self.frames = list(d["frames"])
        self.R, self.t = d["R"], d["t"]
        self.X, self.err, self.track, self.rgb = d["X"], d["err"], d["track"], d["rgb"]
        self.f, self.cx, self.cy, self.k = d["params"]
        self.w, self.h = d["size"]
        self.scale = float(d["scale"])               # frames were this fraction of the video's size

    def centre(self, i):
        return -self.R[i].T @ self.t[i]

    def project(self, i, X):
        """Points -> pixels of frame index i (SIMPLE_RADIAL), and depths."""
        Xc = np.atleast_2d(X) @ self.R[i].T + self.t[i]
        z = Xc[:, 2]
        x, y = Xc[:, 0] / z, Xc[:, 1] / z
        r2 = x * x + y * y
        d = 1 + self.k * r2
        return np.stack([self.f * x * d + self.cx, self.f * y * d + self.cy], 1), z

    def index(self, frame):
        return self.frames.index(frame)

    def visible(self, i, cell=6, slack=1.12):
        """Indices of points that are the nearest thing at their pixel in frame i (a z-buffer of the points)."""
        uv, z = self.project(i, self.X)
        ok = (z > 0) & (uv[:, 0] >= 0) & (uv[:, 0] < self.w) & (uv[:, 1] >= 0) & (uv[:, 1] < self.h)
        idx = np.nonzero(ok)[0]
        cu, cv = (uv[idx, 0] // cell).astype(int), (uv[idx, 1] // cell).astype(int)
        key = cv * 10000 + cu
        zmin = {}
        for k, zz in zip(key, z[idx]):
            if zz < zmin.get(k, np.inf):
                zmin[k] = zz
        near = np.array([zz <= slack * zmin[k] for k, zz in zip(key, z[idx])])
        return idx[near], uv, z


def masks(frame):
    """{label: [(score, mask bool at frame size)]} from data/sam3_f####.json."""
    import cv2
    res = json.loads((HERE / "data" / f"sam3_f{frame:04d}.json").read_text())
    out = {}
    for lab, dets in res.items():
        for d in dets:
            m = np.zeros((720, 1280), np.uint8)
            for c in d["contours"]:
                cv2.fillPoly(m, [np.asarray(c, np.int32)], 1)
            out.setdefault(lab, []).append((d["score"], m.astype(bool), d["box"]))
    return out


def fit_plane(P, iters=2000, tol=None, rng=None):
    rng = rng or np.random.default_rng(0)
    if tol is None:
        tol = 0.004 * np.linalg.norm(np.ptp(P, 0))
    best = None
    for _ in range(iters):
        a, b, c = P[rng.choice(len(P), 3, replace=False)]
        n = np.cross(b - a, c - a)
        if np.linalg.norm(n) < 1e-12:
            continue
        n /= np.linalg.norm(n)
        inl = np.abs((P - a) @ n) < tol
        if best is None or inl.sum() > best.sum():
            best = inl
    Q = P[best]
    c = Q.mean(0)
    n = np.linalg.svd(Q - c)[2][2]
    return n, c, best
