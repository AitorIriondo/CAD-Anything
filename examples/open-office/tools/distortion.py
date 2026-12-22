"""Radial lens distortion from straight lines: for each k1 (division model, r normalised by the half diagonal) the
segments are undistorted and three vanishing points found; the k1 that lets the most segment length agree with
three VPs wins. Run: python distortion.py <photo>"""
import sys
import numpy as np, cv2
sys.path.insert(0, __file__.rsplit("tools", 1)[0] + "tools")
from vps import segments, ransac_vp

def undistort_pts(p, k1, c, R):
    q = (p - c) / R
    r2 = (q ** 2).sum(1, keepdims=True)
    return c + (p - c) / (1 + k1 * r2)

def support(S, k1, c, R, n=3):
    U = np.c_[undistort_pts(S[:, :2], k1, c, R), undistort_pts(S[:, 2:], k1, c, R)]
    tot = 0; vps = []
    for i in range(n):
        v, inl, sc = ransac_vp(U, iters=3000, tol_deg=0.5, rng=np.random.default_rng(i))
        tot += sc; vps.append(v); U = U[~inl]
    return tot, vps

if __name__ == "__main__":
    img = cv2.imread(sys.argv[1]); k = 0.5
    g = cv2.cvtColor(cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    S = segments(g, 60).astype(float)
    h, w = g.shape; c = np.array([w / 2, h / 2]); R = np.hypot(w, h) / 2
    for k1 in (-0.12, -0.08, -0.05, -0.03, -0.015, 0.0, 0.015, 0.03, 0.05):
        tot, vps = support(S, k1, c, R)
        print(f"k1 {k1:+.3f}: support {tot:.0f}")
