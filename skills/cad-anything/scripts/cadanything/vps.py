"""Vanishing points from straight lines, a camera from them, and radial lens distortion from the same lines.

    from cadanything.vps import segments, find_vps, principal_row_and_focal, camera_from_vps, k1_from_lines
    S = segments(gray, 40)                               # LSD segments (x0, y0, x1, y1), longer than 40 px
    vps = find_vps(gray, n=6)                            # strongest directions first, each with its support
    cy, f = principal_row_and_focal(vp_a, vp_b, vp_vertical, w, h)
    cam = camera_from_vps(vp_a, vp_b, f, w, h, height=1.0, cy=cy)
    k1, table = k1_from_lines(gray)                      # division-model k1 that lets the most lines meet

Sequential RANSAC: the direction with the most segment length is found first, its segments are removed, then the next.
A vanishing point is returned as a homogeneous 3-vector (an infinite one, for lines that are parallel in the image,
has a third component near zero). `principal_row_and_focal` is for photos whose verticals were straightened in
editing (a shift lens or a perspective correction): the principal point then moves up or down off the centre, and
three orthogonal vanishing points give its row together with the focal length.
"""
from __future__ import annotations

import math

import numpy as np


def segments(gray, min_len):
    """Line segments of a grey image (OpenCV LSD), longer than min_len px: (n, 4) x0, y0, x1, y1."""
    import cv2
    L = cv2.createLineSegmentDetector(0).detect(gray)[0]
    if L is None:
        return np.zeros((0, 4))
    L = L.reshape(-1, 4)
    d = L[:, 2:] - L[:, :2]
    return L[np.hypot(*d.T) > min_len]


def ransac_vp(S, iters=6000, tol_deg=0.6, rng=None):
    """The vanishing point supported by the most segment length: (homogeneous vp, inlier mask, support px). A segment
    supports a point when the direction from its midpoint to the point is within tol_deg of the segment's own."""
    rng = rng or np.random.default_rng(0)
    S = np.asarray(S, float)
    lines = np.cross(np.c_[S[:, :2], np.ones(len(S))], np.c_[S[:, 2:], np.ones(len(S))])
    lines /= np.linalg.norm(lines[:, :2], axis=1, keepdims=True)
    mid = (S[:, :2] + S[:, 2:]) / 2
    ds = S[:, 2:] - S[:, :2]
    w = np.hypot(*ds.T)
    best = (0.0, None, np.zeros(len(S), bool))
    for _ in range(iters):
        i, j = rng.choice(len(S), 2, replace=False)
        vp = np.cross(lines[i], lines[j])
        if np.linalg.norm(vp[:2]) < 1e-12:
            continue
        dv = vp[:2][None, :] - mid * vp[2]              # direction from the midpoint to the (possibly infinite) vp
        c = np.abs((dv * ds).sum(1)) / (np.linalg.norm(dv, axis=1) * w + 1e-12)
        inl = c > np.cos(np.radians(tol_deg))
        sc = w[inl].sum()
        if sc > best[0]:
            best = (sc, vp, inl)
    sc, vp, inl = best
    if inl.sum() >= 2:
        v = np.linalg.svd(lines[inl] * w[inl, None])[2][-1]   # least squares over all inliers
    else:
        v = vp if vp is not None else np.array([0.0, 0.0, 1.0])
    return v, inl, float(sc)


def _small_grey(img, k):
    """img scaled by k (area averaging), then made grey if it is a colour image (BGR)."""
    import cv2
    s = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k != 1 else img
    return cv2.cvtColor(s, cv2.COLOR_BGR2GRAY) if s.ndim == 3 else s


def find_vps(gray, n=6, k=0.5, min_len=40, tol_deg=1.0):
    """Up to n vanishing points of a photo, strongest first: [{"vp": (x, y) full-size px or None when at infinity,
    "homog": unit 3-vector in full-size px, "support_px", "segments", "of_segments"}]. "of_segments" is the number of
    line segments of the photo, the same in every entry. The photo (grey, or BGR) is searched at scale k."""
    S = segments(_small_grey(gray, k), min_len).astype(float)
    total = len(S)
    found = []
    for i in range(n):
        if len(S) < 4:
            break
        v, inl, sc = ransac_vp(S, tol_deg=tol_deg, rng=np.random.default_rng(i))
        p = v[:2] / v[2] / k if abs(v[2]) > 1e-9 else None
        h = np.array([v[0], v[1], v[2] * k])               # the same point in full-size pixels
        found.append({"vp": None if p is None else p.tolist(), "homog": (h / np.linalg.norm(h)).tolist(),
                      "support_px": float(sc / k), "segments": int(inl.sum()), "of_segments": total})
        S = S[~inl]
    return found


def principal_row_and_focal(vp_a, vp_b, vp_v, w, h, f0=None, weight_v=0.3):
    """Principal point row and focal length from three orthogonal vanishing points (two horizontal, one vertical;
    vp_v may be None), the column fixed at the image centre. Least squares on the orthogonality of the three
    directions; returns (cy, f)."""
    from scipy.optimize import least_squares
    va, vb = np.asarray(vp_a, float), np.asarray(vp_b, float)
    vz = None if vp_v is None else np.asarray(vp_v, float)

    def res(q):
        p = np.array([w / 2, q[0]])
        f2 = q[1] ** 2
        r = [((va - p) @ (vb - p) + f2) / 1e6]
        if vz is not None:
            r += [weight_v * ((vz - p) @ (va - p) + f2) / 1e6, weight_v * ((vz - p) @ (vb - p) + f2) / 1e6]
        return r
    cy, f = least_squares(res, [h / 2, f0 or 0.75 * math.hypot(w, h)]).x
    return float(cy), float(abs(f))


def camera_from_vps(vp_x, vp_y, f, w, h, height=1.0, cy=None, cx=None):
    """A Camera at (0, 0, height) with world X toward vp_x, Y toward vp_y (made orthogonal) and Z up."""
    from .camera import Camera
    cx = w / 2 if cx is None else cx
    cy = h / 2 if cy is None else cy
    d1 = np.array([vp_x[0] - cx, vp_x[1] - cy, f]); d1 /= np.linalg.norm(d1)
    d2 = np.array([vp_y[0] - cx, vp_y[1] - cy, f]); d2 /= np.linalg.norm(d2)
    up = np.cross(d1, d2); up /= np.linalg.norm(up)
    if up[1] > 0:
        up = -up                                    # camera y points down
    Y = np.cross(up, d1)                            # right-handed: X x Y = Z
    R = np.stack([d1, Y, up], 1)                    # camera axes (rows) in world coordinates
    return Camera((0, 0, height), R, f, w, h, cx=cx, cy=cy)


# ------------------------------------------------------------------------------------------------ lens distortion
def undistort_points(p, k1, c, R):
    """Division model: p_u = c + (p - c) / (1 + k1 r^2), r normalised by R (the half diagonal)."""
    p = np.asarray(p, float)
    q = (p - c) / R
    r2 = (q ** 2).sum(1, keepdims=True)
    return c + (p - c) / (1 + k1 * r2)


def line_support(S, k1, c, R, n=3, iters=3000, tol_deg=0.5):
    """Segment length that n vanishing points explain after undistorting the segments with k1: (support, vps)."""
    S = np.asarray(S, float)
    U = np.c_[undistort_points(S[:, :2], k1, c, R), undistort_points(S[:, 2:], k1, c, R)]
    tot, vps = 0.0, []
    for i in range(n):
        if len(U) < 4:
            break
        v, inl, sc = ransac_vp(U, iters=iters, tol_deg=tol_deg, rng=np.random.default_rng(i))
        tot += sc
        vps.append(v)
        U = U[~inl]
    return tot, vps


def k1_from_lines(gray, candidates=(-0.12, -0.08, -0.05, -0.03, -0.015, 0.0, 0.015, 0.03, 0.05), k=0.5, min_len=60, n=3):
    """Radial distortion k1 (division model, r over the half diagonal) that lets the most line length meet in n
    vanishing points, for a grey or BGR photo searched at scale k. Returns (k1, [(k1, support)])."""
    g = _small_grey(gray, k)
    S = segments(g, min_len).astype(float)
    hh, ww = g.shape[:2]
    c = np.array([ww / 2, hh / 2])
    R = math.hypot(ww, hh) / 2
    table = [(float(k1), float(line_support(S, k1, c, R, n)[0])) for k1 in candidates]
    return max(table, key=lambda t: t[1])[0], table
