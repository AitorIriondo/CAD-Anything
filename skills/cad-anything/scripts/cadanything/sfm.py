"""Structure from motion for a walk-through video: frames, a COLMAP solve, and the result as cameras and points.

    from cadanything import sfm
    img_dir, n, total = sfm.video_frames(video, work / "frames", step=3, scale=0.5)
    info = sfm.reconstruct(img_dir, work, out_npz)       # pycolmap: features, sequential matching, incremental mapping
    s = sfm.SfM(out_npz)                                  # cameras (R, t), points X, errors, track lengths, colours
    vis, uv, z = s.visible(i)                             # points that are the nearest thing at their pixel
    pts = sfm.points_in_masks(s, frames, lambda fr: sfm.sam3_masks(f"sam3_f{fr:04d}.json", (s.h, s.w)))
    n, c, inliers = sfm.fit_plane(P, tol=0.15)

A moving camera sees every surface from several places, so a room's shape comes from the video itself: COLMAP finds
and matches features between frames, then solves every frame's camera and the 3D points they share, with one camera
for all frames (SIMPLE_RADIAL: focal length, principal point, one radial term). The result has no scale; known sizes
set it (cadanything.knownsize). pycolmap is imported only when `reconstruct` runs.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np


def video_frames(video, out_dir, step=3, scale=0.5, quality=95):
    """Every `step`-th frame of a video, resized by `scale`, as out_dir/f####.jpg (#### = the frame number).
    Returns (out_dir, frames written, frames in the video)."""
    import cv2
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    v = cv2.VideoCapture(str(video))
    i, n = 0, 0
    while True:
        ok, f = v.read()
        if not ok:
            break
        if i % step == 0:
            if scale != 1:
                f = cv2.resize(f, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(out / f"f{i:04d}.jpg"), f, [cv2.IMWRITE_JPEG_QUALITY, quality])
            n += 1
        i += 1
    return out, n, i


def reconstruct(img_dir, work_dir, out_npz, camera_model="SIMPLE_RADIAL", max_features=8000, overlap=12, scale=1.0):
    """COLMAP on a folder of frames named f####.jpg: one shared camera, sequential matching (each frame with its
    `overlap` neighbours), incremental mapping. The largest reconstruction is written to out_npz (frames, R, t, X,
    rgb, err, track, params, size, scale, model) and summarised in the return value. scale: the frames' fraction of
    the video's size, stored for later use."""
    import pycolmap
    t0 = time.time()
    img_dir, work = Path(img_dir), Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    db = work / "db.db"
    if db.exists():
        db.unlink()
    ext = pycolmap.FeatureExtractionOptions()
    ext.sift.max_num_features = max_features
    rd = pycolmap.ImageReaderOptions()
    rd.camera_model = camera_model
    pycolmap.extract_features(db, img_dir, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=rd,
                              extraction_options=ext)
    seq = pycolmap.SequentialPairingOptions()
    seq.overlap = overlap
    pycolmap.match_sequential(db, pairing_options=seq)
    out = work / "sparse"
    out.mkdir(exist_ok=True)
    recs = pycolmap.incremental_mapping(db, img_dir, out)
    best = max(recs.values(), key=lambda r: r.num_reg_images())
    cam = next(iter(best.cameras.values()))
    names, R, t = [], [], []
    for im in sorted(best.images.values(), key=lambda im: im.name):
        p = im.cam_from_world()
        names.append(int(im.name[1:5]))
        R.append(p.rotation.matrix())
        t.append(p.translation)
    pts = list(best.points3D.values())
    X = np.array([p.xyz for p in pts])
    Path(out_npz).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_npz, frames=np.array(names), R=np.array(R), t=np.array(t), X=X,
                        rgb=np.array([p.color for p in pts]), err=np.array([p.error for p in pts]),
                        track=np.array([p.track.length() for p in pts]), params=np.array(cam.params),
                        size=np.array([cam.width, cam.height]), scale=scale, model=cam.model.name)
    return {"frames": len(names), "points": len(X), "model": cam.model.name, "params": np.array(cam.params).tolist(),
            "size": [cam.width, cam.height], "summary": best.summary(), "seconds": time.time() - t0}


class SfM:
    """A solved video: frame numbers, camera rotations R (world to camera) and translations t, points X with their
    reprojection errors, track lengths and colours, and the SIMPLE_RADIAL camera (f, cx, cy, k) of size w x h."""

    def __init__(self, path):
        d = np.load(path)
        self.frames = list(d["frames"])
        self.R, self.t = d["R"], d["t"]
        self.X, self.err, self.track, self.rgb = d["X"], d["err"], d["track"], d["rgb"]
        self.f, self.cx, self.cy, self.k = d["params"]
        self.w, self.h = d["size"]
        self.scale = float(d["scale"])               # frames were this fraction of the video's size

    def centre(self, i):
        """Camera centre of frame index i."""
        return -self.R[i].T @ self.t[i]

    def project(self, i, X):
        """Points -> pixels of frame index i (SIMPLE_RADIAL), and depths."""
        Xc = np.atleast_2d(X) @ self.R[i].T + self.t[i]
        z = Xc[:, 2]
        x, y = Xc[:, 0] / z, Xc[:, 1] / z
        d = 1 + self.k * (x * x + y * y)
        return np.stack([self.f * x * d + self.cx, self.f * y * d + self.cy], 1), z

    def index(self, frame):
        """Index of a frame number."""
        return self.frames.index(frame)

    def visible(self, i, cell=6, slack=1.12):
        """Indices of the points that are the nearest thing at their pixel in frame i (a z-buffer of the points on a
        grid of `cell` px; a point within `slack` times the nearest depth counts), with all points' pixels and depths."""
        uv, z = self.project(i, self.X)
        ok = (z > 0) & (uv[:, 0] >= 0) & (uv[:, 0] < self.w) & (uv[:, 1] >= 0) & (uv[:, 1] < self.h)
        idx = np.nonzero(ok)[0]
        cu, cv = (uv[idx, 0] // cell).astype(int), (uv[idx, 1] // cell).astype(int)
        key = cv * 10000 + cu
        zmin = {}
        for k, zz in zip(key, z[idx]):
            if zz < zmin.get(k, np.inf):
                zmin[k] = zz
        near = np.array([zz <= slack * zmin[k] for k, zz in zip(key, z[idx])], bool)
        return idx[near], uv, z


def sam3_masks(path, size):
    """{label: [(score, mask bool of size (h, w), box)]} from a segment_sam3.py result file (contours per detection)."""
    import cv2
    res = json.loads(Path(path).read_text())
    h, w = size
    out = {}
    for lab, dets in res.items():
        for d in dets:
            m = np.zeros((h, w), np.uint8)
            for c in d["contours"]:
                cv2.fillPoly(m, [np.asarray(c, np.int32)], 1)
            out.setdefault(lab, []).append((d["score"], m.astype(bool), d["box"]))
    return out


def points_in_masks(s, frames, masks_of, min_score=0.45):
    """{label: sorted point indices}: the points visible in any of `frames` inside a mask of that label with
    score >= min_score. masks_of(frame) gives {label: [(score, mask, box)]} (sam3_masks, for example)."""
    out = {}
    for fr in frames:
        vis, uv, z = s.visible(s.index(fr))
        u, v = uv[vis, 0].astype(int), uv[vis, 1].astype(int)
        for lab, lst in masks_of(fr).items():
            for sc, m, _ in lst:
                if sc >= min_score:
                    out.setdefault(lab, set()).update(vis[m[v, u]].tolist())
    return {k: sorted(v) for k, v in out.items()}


def fit_plane(P, iters=2000, tol=None, rng=None):
    """RANSAC plane through points P (n, 3), refined by least squares on the inliers: (unit normal, centroid, inlier
    mask). tol: inlier distance (default 0.4 % of the points' extent)."""
    rng = rng or np.random.default_rng(0)
    P = np.asarray(P, float)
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


def dominant_vertical_plane(P, up, tol, iters=6000, max_tilt=0.05, rng=None):
    """Normal of the plane perpendicular to the floor that holds the most points (the biggest wall): RANSAC over
    triples whose normal is within max_tilt (|n . up|) of horizontal. Returns (normal, inlier count)."""
    rng = rng or np.random.default_rng(1)
    up = np.asarray(up, float)
    best = None
    for _ in range(iters):
        p3 = P[rng.choice(len(P), 3, replace=False)]
        nn = np.cross(p3[1] - p3[0], p3[2] - p3[0])
        if np.linalg.norm(nn) < 1e-9:
            continue
        nn /= np.linalg.norm(nn)
        if abs(nn @ up) > max_tilt:
            continue
        k = (np.abs((P - p3[0]) @ nn) < tol).sum()
        if best is None or k > best[1]:
            best = (nn, k)
    return best
