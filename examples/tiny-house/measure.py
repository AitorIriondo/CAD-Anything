"""Tiny house: everything measured from the video, in mm. Writes measurements.json for build.py.

    python examples/tiny-house/reconstruct.py   # once: the cameras and 3D points (data/sfm.npz)
    python examples/tiny-house/measure.py

1. Up is the normal of the counter and table tops (both level, fitted to their 3D points). The house's long axis is
   along the biggest wall (the one with the shelves). The floor is the plane of the points on the floor boards.
2. The reconstruction has no scale. Known sizes give it: the counter height (typical 900), the dinner plates (270)
   and the wine glasses (205), each measured on its own 3D points. Kept out as checks: the interior width of the house
   (a house on a road trailer is at most 2550 mm wide outside) and the chairs' seat height.
3. Objects: SAM 3 outlined 35 kinds of things in six frames; the 3D points seen inside an outline (a z-buffer keeps
   only the nearest) belong to it, and points of one kind are grouped into objects by distance.
Coordinates: x along the house toward the kitchen end, y across from the right wall to the shelf wall, z up from the
floor; mm.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.cluster.hierarchy import fcluster, linkage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
from cadanything.sfm import SfM, sam3_masks, fit_plane, points_in_masks, dominant_vertical_plane  # noqa: E402
from cadanything.knownsize import Ref, scale_from, Catalogue    # noqa: E402

FRAMES = (6, 66, 129, 162, 201, 255)
LABELS = ("kitchen counter", "kitchen cabinet", "dining table", "chair", "window", "sink", "faucet", "shelf", "floor lamp",
          "plant", "picture frame", "towel", "coffee maker", "light switch", "lamp shade", "vase", "candle", "wine glass",
          "plate", "bowl", "placemat", "pine cone", "bottle", "cutlery", "electrical outlet", "door")
EXTRA = {"tiny_house_interior_width": {"kind": "typical", "value": 2350, "lo": 2200, "hi": 2450,
                                       "source": "EU road limit 2550 mm outside, minus two framed walls of 50-175 mm"}}


def masks(frame):
    """{label: [(score, mask, box)]} of one frame's SAM 3 outlines (data/sam3_f####.json, 1280 x 720 frames)."""
    return sam3_masks(HERE / "data" / f"sam3_f{frame:04d}.json", (720, 1280))


def per_label(s):
    return points_in_masks(s, FRAMES, masks, min_score=0.45)


def main(sfm_path=HERE / "data" / "sfm.npz", write=True):
    """Measure on one SfM solution. write=False only prints and returns the numbers (reconstruct.py uses it to
    compare a new solution with the shipped one)."""
    s = SfM(sfm_path)
    lab_pts = per_label(s)
    up0 = -np.mean([r[1] for r in s.R], 0)
    tops = np.array(lab_pts["kitchen counter"] + lab_pts["dining table"])
    n, c_top, inl = fit_plane(s.X[tops], tol=0.15)
    up = n if n @ up0 > 0 else -n
    good = (s.err < 1.5) & (s.track >= 3)
    # the long axis: the normal of the biggest wall among vertical planes
    P = s.X[good]
    cen = np.array([s.centre(i) for i in range(len(s.frames))]).mean(0)
    P = P[np.linalg.norm(P - cen, axis=1) < 140]
    best = dominant_vertical_plane(P, up, tol=0.35, iters=6000, max_tilt=0.05, rng=np.random.default_rng(1))
    a = best[0] - (best[0] @ up) * up; a /= np.linalg.norm(a)
    b = np.cross(up, a)
    look = np.mean([r[2] for r in s.R], 0)               # the camera walks in along the house, so it looks along x
    if abs(look @ a) > abs(look @ b):                    # the plane found is an end wall: turn the axes by 90 deg
        a, b = b, -a
    if np.mean([r[2] for r in s.R], 0) @ b > 0:          # x (= -b) runs the way the camera looks: toward the kitchen
        a, b = -a, -b
    h_top = c_top @ up
    # floor: points on the floor boards at the bottom right of the late frames
    fl = []
    for fr in (201, 255):
        i = s.index(fr); vis, uv, z = s.visible(i)
        sel = vis[(uv[vis, 1] >= 600) & (uv[vis, 0] >= 900)]
        fl += sel.tolist()
    nf, cf, _ = fit_plane(s.X[fl], tol=0.25)
    h_floor = cf @ up

    def world(X, K=1.0, y0=0.0):
        X = np.atleast_2d(X)
        return np.stack([-(X @ b) * K, (X @ a) * K - y0, (X @ up - h_floor) * K], 1)

    # known sizes, in reconstruction units
    counter_h = h_top - h_floor
    def horizontal_diam(ix, q=90):
        W = world(s.X[ix]); c = np.median(W[:, :2], 0)
        return 2 * np.percentile(np.linalg.norm(W[:, :2] - c, axis=1), q)
    plates, glasses = [], []
    for fr in FRAMES:
        i = s.index(fr); vis, uv, z = s.visible(i)
        u, v = uv[vis, 0].astype(int), uv[vis, 1].astype(int)
        M = masks(fr)
        for sc, m, box in M.get("plate", []):
            ix = vis[m[v, u]]
            if sc >= 0.6 and len(ix) >= 8:
                # a circle seen at an angle is an ellipse whose long axis keeps the full diameter: length x depth / f
                import cv2
                cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                c_ = max(cs, key=cv2.contourArea)
                if len(c_) >= 5:
                    (_, _), (ea, eb), _ = cv2.fitEllipse(c_)
                    zz = np.median(z[ix])
                    plates.append(max(ea, eb) * zz / s.f)
        for sc, m, box in M.get("wine glass", []):
            ix = vis[m[v, u]]
            if sc >= 0.6 and len(ix) >= 20:
                hz = world(s.X[ix])[:, 2]
                glasses.append(np.percentile(hz, 98) - np.percentile(hz, 2))
    plates = np.array(plates); glasses = np.array(glasses)
    plate_d = float(np.percentile(plates, 75))       # dinner plates are the largest; side plates and bowls are smaller
    glass_h = float(np.median(glasses))
    # walls (y across): the shelf wall and the right wall, from points on them
    W = world(s.X[good])
    def wall_y(sel):
        n_, c_, _ = fit_plane(W[sel], tol=0.6)
        return float(c_[1])
    y_shelf = wall_y((W[:, 1] > 48) & (W[:, 1] < 64) & (W[:, 2] > 35) & (W[:, 2] < 80))
    y_right = wall_y((W[:, 1] < -25) & (W[:, 1] > -40) & (W[:, 2] > 10) & (W[:, 2] < 80))
    width = y_shelf - y_right

    cat = Catalogue.default(EXTRA)
    refs = [Ref("counter_height", counter_h, "kitchen counter and dining top, above the floor boards", rel_err=0.02),
            Ref("dinner_plate_diameter", plate_d, f"dinner plates on the table ({len(plates)} found)", rel_err=0.05),
            Ref("wine_glass_height", glass_h, f"wine glasses on the table ({len(glasses)} found)", rel_err=0.06),
            Ref("tiny_house_interior_width", width, "between the shelf wall and the right wall", holdout=True, rel_err=0.02)]
    S = scale_from(refs, cat)
    K = S.scale
    print(S.markdown())
    y0 = y_right * K                                     # y = 0 on the right wall

    objects = {}
    for lab in LABELS:
        ix = lab_pts.get(lab, [])
        if len(ix) < 5:
            continue
        Wl = world(s.X[ix], K, y0)
        cl = fcluster(linkage(Wl, "single"), 120, "distance") if len(Wl) > 1 else np.ones(1, int)
        obs = []
        for c in np.unique(cl):
            Q = Wl[cl == c]
            if len(Q) < 6:
                continue
            obs.append({"n": int(len(Q)), "lo": np.percentile(Q, 3, 0).round(0).tolist(), "hi": np.percentile(Q, 97, 0).round(0).tolist(),
                        "median": np.median(Q, 0).round(0).tolist()})
        objects[lab] = sorted(obs, key=lambda o: -o["n"])
    cams = []
    for i, fr in enumerate(s.frames):
        Cw = world(s.centre(i), K, y0)[0]
        Rw = np.stack([np.r_[-(s.R[i][k] @ b), s.R[i][k] @ a, s.R[i][k] @ up] for k in range(3)])   # rows: camera axes in world
        cams.append({"frame": int(fr), "pos": Cw.round(1).tolist(), "R": Rw.round(6).tolist()})
    Wall = world(s.X[good], K, y0)
    out = {
        "video": "tiny-house_video-by-Sururi-Ballidag_Pexels.mp4",
        "frame_size": [int(s.w), int(s.h)], "video_scale": s.scale, "f_px": float(s.f), "k1": float(s.k),
        "cx": float(s.cx), "cy": float(s.cy), "mm_per_unit": K, "scale_rel_sigma": S.rel_sigma,
        "counter_height": counter_h * K, "plate_d": plate_d * K, "glass_h": glass_h * K,
        "width": width * K, "y_shelf_wall": (y_shelf * K - y0), "y_right_wall": 0.0,
        "points_p99_z": float(np.percentile(Wall[:, 2], 99)), "scale_table": S.markdown(),
        "objects": objects, "cameras": cams,
        "frame_axes": {"up": up.tolist(), "a": a.tolist(), "b": b.tolist(), "h_floor": float(h_floor)},
    }
    if write:
        (HERE / "measurements.json").write_text(json.dumps(out, indent=1))
        (HERE.parents[1] / "work" / "tiny-house").mkdir(parents=True, exist_ok=True)
        np.save(HERE.parents[1] / "work" / "tiny-house" / "points_world.npy", np.c_[Wall, s.rgb[good]])
    print(f"scale {K:.2f} mm per unit; counter {counter_h * K:.0f} mm, plates {plate_d * K:.0f}, glasses {glass_h * K:.0f}, "
          f"width {width * K:.0f}; camera height {np.mean([c['pos'][2] for c in cams]):.0f} mm on average")
    return out


if __name__ == "__main__":
    main()
