"""Vanishing points of a photo by sequential RANSAC on line segments (LSD): the strongest direction first, its
segments removed, then the next. Prints each VP with its support. Run: python vps.py <photo> [scale]"""
import sys
import numpy as np, cv2

def segments(gray, min_len):
    L = cv2.createLineSegmentDetector(0).detect(gray)[0].reshape(-1, 4)
    d = L[:, 2:] - L[:, :2]
    return L[np.hypot(*d.T) > min_len]

def ransac_vp(S, iters=6000, tol_deg=0.6, rng=None):
    rng = rng or np.random.default_rng(0)
    lines = np.cross(np.c_[S[:, :2], np.ones(len(S))], np.c_[S[:, 2:], np.ones(len(S))])
    lines /= np.linalg.norm(lines[:, :2], axis=1, keepdims=True)
    mid = (S[:, :2] + S[:, 2:]) / 2; ds = S[:, 2:] - S[:, :2]; w = np.hypot(*ds.T)
    best = (0, None, None)
    for _ in range(iters):
        i, j = rng.choice(len(S), 2, replace=False)
        vp = np.cross(lines[i], lines[j])
        if np.linalg.norm(vp[:2]) < 1e-12: continue
        dv = vp[:2][None, :] - mid * vp[2]      # direction from midpoint to the (possibly infinite) VP
        c = np.abs((dv * ds).sum(1)) / (np.linalg.norm(dv, axis=1) * w + 1e-12)
        inl = c > np.cos(np.radians(tol_deg)); sc = w[inl].sum()
        if sc > best[0]: best = (sc, vp, inl)
    sc, vp, inl = best
    u, s, vt = np.linalg.svd(lines[inl] * w[inl, None]); v = vt[-1]
    return v, inl, sc

if __name__ == "__main__":
    img = cv2.imread(sys.argv[1]); k = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    g = cv2.cvtColor(cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    S = segments(g, 40 * k / 0.5)
    print("segments", len(S))
    out = []
    for n in range(5):
        v, inl, sc = ransac_vp(S)
        p = v[:2] / v[2] / k if abs(v[2]) > 1e-9 else None
        print(f"VP {n}: support {sc:.0f} px, {inl.sum()} segs, at {None if p is None else p.round(0)} (full-res px), homog {np.round(v / np.linalg.norm(v), 4)}")
        out.append((v, inl)); S = S[~inl]
        if len(S) < 30: break
