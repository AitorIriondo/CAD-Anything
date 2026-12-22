"""Tiny house: camera path and sparse points from the video (structure from motion), written to data/sfm.npz.

    python examples/tiny-house/reconstruct.py

The video (8.6 s, 2560 x 1440) walks in through the door of a tiny house. A moving camera sees every surface from
several places, so the room's shape comes from the video itself, without assumptions: COLMAP (pycolmap) finds and
matches features between frames, then solves every frame's camera and the 3D points they share. One camera model
for all frames (the same lens); the focal length and one radial distortion term are solved too.
The result has no scale: known sizes set it later (measure.py).
"""
import sys
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
VIDEO = HERE / "source" / "tiny-house_video-by-Sururi-Ballidag_Pexels.mp4"
WORK = HERE.parents[1] / "work" / "tiny-house"          # frames and COLMAP files: big, not kept
STEP = 3                                                # every third frame: 86 frames, 0.1 s apart
SCALE = 0.5                                             # features on 1280 x 720 frames (fast); poses are scale-free


def frames():
    out = WORK / "frames"
    out.mkdir(parents=True, exist_ok=True)
    v = cv2.VideoCapture(str(VIDEO))
    i, n = 0, 0
    while True:
        ok, f = v.read()
        if not ok:
            break
        if i % STEP == 0:
            f = cv2.resize(f, None, fx=SCALE, fy=SCALE, interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(out / f"f{i:04d}.jpg"), f, [cv2.IMWRITE_JPEG_QUALITY, 95])
            n += 1
        i += 1
    return out, n, i


def main():
    import pycolmap
    t0 = time.time()
    img_dir, n, total = frames()
    print(f"{n} frames of {total}")
    db = WORK / "db.db"
    if db.exists():
        db.unlink()
    ext = pycolmap.FeatureExtractionOptions()
    ext.sift.max_num_features = 8000
    rd = pycolmap.ImageReaderOptions()
    rd.camera_model = "SIMPLE_RADIAL"
    pycolmap.extract_features(db, img_dir, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=rd, extraction_options=ext)
    seq = pycolmap.SequentialPairingOptions()
    seq.overlap = 12
    pycolmap.match_sequential(db, pairing_options=seq)
    out = WORK / "sparse"
    out.mkdir(exist_ok=True)
    recs = pycolmap.incremental_mapping(db, img_dir, out)
    best = max(recs.values(), key=lambda r: r.num_reg_images())
    print(best.summary())
    cam = next(iter(best.cameras.values()))
    names, R, t = [], [], []
    for im in sorted(best.images.values(), key=lambda im: im.name):
        p = im.cam_from_world()
        names.append(int(im.name[1:5]))
        R.append(p.rotation.matrix()); t.append(p.translation)
    X = np.array([p.xyz for p in best.points3D.values()])
    C = np.array([p.color for p in best.points3D.values()])
    E = np.array([p.error for p in best.points3D.values()])
    TL = np.array([p.track.length() for p in best.points3D.values()])
    (HERE / "data").mkdir(exist_ok=True)
    np.savez_compressed(HERE / "data" / "sfm.npz", frames=np.array(names), R=np.array(R), t=np.array(t), X=X, rgb=C, err=E,
                        track=TL, params=np.array(cam.params), size=np.array([cam.width, cam.height]), scale=SCALE,
                        model=cam.model.name)
    print(f"{len(names)} of {n} frames solved, {len(X)} points, camera {cam.model.name} {np.round(cam.params, 4).tolist()} "
          f"at {cam.width} x {cam.height}; {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
