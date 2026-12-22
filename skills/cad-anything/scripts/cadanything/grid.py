"""Regular grids in a photo (pegboard holes, perforated sheet, tiles, a calibration pattern): find the dots, give each
an integer (column, row), and fit the homography from grid units to pixels. A grid is the best ruler a photo can hold:
hundreds of points with a known spacing on one plane.

    from cadanything.grid import detect_dots, index_grid, fit_grid
    pts = detect_dots(image_gray, box=(380, 330, 1870, 1850), dark=True, min_d=8, max_d=20)
    g = fit_grid(pts)            # g.H (grid units -> px), g.idx (n, 2), g.pts (n, 2), g.rms_px, g.pitch_px

A board made of several panels has one grid per panel (the holes of two sheets rarely line up across the seam): fit
each panel on its own. Separate them by the gap the seam leaves (`split_rows`) or by the panel's box.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np


@dataclass
class Grid:
    H: np.ndarray          # 3x3, grid units (col, row) -> pixels
    idx: np.ndarray        # (n, 2) integer grid coordinates
    pts: np.ndarray        # (n, 2) detected pixels
    rms_px: float
    pitch_px: float

    def to_px(self, ij):
        p = np.c_[np.asarray(ij, float), np.ones(len(ij))] @ self.H.T
        return p[:, :2] / p[:, 2:]

    def to_grid(self, px):
        p = np.c_[np.asarray(px, float), np.ones(len(px))] @ np.linalg.inv(self.H).T
        return p[:, :2] / p[:, 2:]


def detect_dots(gray, box=None, dark=True, min_d=6, max_d=30, min_circularity=0.6, mask=None):
    """Centres (px) of round dots (holes) inside box (x0, y0, x1, y1), optionally limited to a mask."""
    import cv2
    x0, y0, x1, y1 = box or (0, 0, gray.shape[1], gray.shape[0])
    reg = gray[y0:y1, x0:x1]
    p = cv2.SimpleBlobDetector_Params()
    p.filterByColor = True; p.blobColor = 0 if dark else 255
    p.filterByArea = True; p.minArea = np.pi * (min_d / 2) ** 2; p.maxArea = np.pi * (max_d / 2) ** 2
    p.filterByCircularity = True; p.minCircularity = min_circularity
    p.filterByInertia = True; p.minInertiaRatio = 0.5
    p.filterByConvexity = True; p.minConvexity = 0.8
    p.minThreshold, p.maxThreshold, p.thresholdStep = 20, 160, 10
    kp = cv2.SimpleBlobDetector_create(p).detect(reg)
    pts = np.array([(k.pt[0] + x0, k.pt[1] + y0) for k in kp]) if kp else np.zeros((0, 2))
    if mask is not None and len(pts):
        keep = mask[pts[:, 1].astype(int).clip(0, mask.shape[0] - 1), pts[:, 0].astype(int).clip(0, mask.shape[1] - 1)] > 0
        pts = pts[keep]
    return pts


def basis(q):
    """Median step vectors along the two grid directions, the pitch in px, and a KD-tree of the points."""
    from scipy.spatial import cKDTree
    t = cKDTree(q)
    d, i = t.query(q, k=5)
    s = float(np.median(d[:, 1]))
    V = (q[i[:, 1:]] - q[:, None, :]).reshape(-1, 2)
    L = np.linalg.norm(V, axis=1)
    V = V[(L > 0.75 * s) & (L < 1.25 * s)]
    hx = V[np.abs(V[:, 0]) > np.abs(V[:, 1])]; hx = np.where(hx[:, :1] < 0, -hx, hx)
    vy = V[np.abs(V[:, 1]) > np.abs(V[:, 0])]; vy = np.where(vy[:, 1:] < 0, -vy, vy)
    return np.median(hx, 0), np.median(vy, 0), s, t


def index_grid(q, tol=0.22):
    """(indices into q, integer (col, row)) of the points that belong to one grid. Grown in rings from a central seed
    that has all four neighbours, with a homography refit at every ring: robust to perspective, mild lens distortion
    and dots hidden by things in front of the grid. Points off the grid (screws, stray blobs) are left out."""
    import cv2
    q = np.asarray(q, float)
    ex, ey, s, t = basis(q)
    cen = np.median(q, 0)
    full = [k for k in range(len(q)) if sum(t.query(q[k] + v)[0] < 0.25 * s for v in (ex, -ex, ey, -ey)) == 4]
    seed = min(full, key=lambda k: np.linalg.norm(q[k] - cen)) if full else int(np.argmin(np.linalg.norm(q - cen, axis=1)))
    B = np.stack([ex, ey], 1)
    r = 3.5 * s
    sel = np.linalg.norm(q - q[seed], axis=1) < r
    ij = np.round(np.linalg.solve(B, (q[sel] - q[seed]).T).T)
    Hm, _ = cv2.findHomography(ij.astype(np.float32), q[sel].astype(np.float32), cv2.RANSAC, tol * s)
    ok = np.ones(sel.sum(), bool)
    while True:
        r *= 1.35
        sel = np.linalg.norm(q - q[seed], axis=1) < r
        ph = np.c_[q[sel], np.ones(sel.sum())] @ np.linalg.inv(Hm).T
        ij = np.round(ph[:, :2] / ph[:, 2:])
        back = np.c_[ij, np.ones(len(ij))] @ Hm.T
        back = back[:, :2] / back[:, 2:]
        ok = np.linalg.norm(back - q[sel], axis=1) < tol * s
        if ok.sum() >= 4:
            Hm, _ = cv2.findHomography(ij[ok].astype(np.float32), q[sel][ok].astype(np.float32), 0)
        if r > 2 * np.ptp(q, 0).max():
            break
    return np.nonzero(sel)[0][ok], ij[ok]


def fit_grid(q, tol=0.22):
    import cv2
    q = np.asarray(q, float)
    ks, ij = index_grid(q, tol)
    ij = ij - ij.min(0)                       # columns and rows from 0 at the top left dot found
    Hm, _ = cv2.findHomography(ij.astype(np.float32), q[ks].astype(np.float32), 0)
    g = Grid(Hm, ij, q[ks], 0.0, basis(q[ks])[2])
    g.rms_px = float(np.sqrt(np.mean(np.sum((g.to_px(ij) - q[ks]) ** 2, 1))))
    return g


def row_residuals(g):
    """Mean residual (px) per grid row: a jump between rows shows a seam between two panels."""
    r = g.pts - g.to_px(g.idx)
    return {int(j): r[g.idx[:, 1] == j].mean(0) for j in np.unique(g.idx[:, 1])}
