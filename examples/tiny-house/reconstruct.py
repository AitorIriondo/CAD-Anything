"""Tiny house: camera path and sparse points from the video (structure from motion), written to data/sfm.npz.

    python examples/tiny-house/reconstruct.py

The video (8.6 s, 2560 x 1440) walks in through the door of a tiny house. A moving camera sees every surface from
several places, so the room's shape comes from the video itself, without assumptions: COLMAP (pycolmap) finds and
matches features between frames, then solves every frame's camera and the 3D points they share. One camera model
for all frames (the same lens); the focal length and one radial distortion term are solved too.
The result has no scale: known sizes set it later (measure.py).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
from cadanything import sfm                                         # noqa: E402

VIDEO = HERE / "source" / "tiny-house_video-by-Sururi-Ballidag_Pexels.mp4"
WORK = HERE.parents[1] / "work" / "tiny-house"          # frames and COLMAP files: big, not kept
STEP = 3                                                # every third frame: 86 frames, 0.1 s apart
SCALE = 0.5                                             # features on 1280 x 720 frames (fast); poses are scale-free


def main():
    img_dir, n, total = sfm.video_frames(VIDEO, WORK / "frames", step=STEP, scale=SCALE)
    print(f"{n} frames of {total}")
    r = sfm.reconstruct(img_dir, WORK, HERE / "data" / "sfm.npz", camera_model="SIMPLE_RADIAL", max_features=8000,
                        overlap=12, scale=SCALE)
    print(r["summary"])
    print(f"{r['frames']} of {n} frames solved, {r['points']} points, camera {r['model']} "
          f"{[round(v, 4) for v in r['params']]} at {r['size'][0]} x {r['size'][1]}; {r['seconds']:.0f} s")


if __name__ == "__main__":
    main()
