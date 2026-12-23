"""Reference solution: the package's SfM path on the tiny-house video, as examples/tiny-house/reconstruct.py runs it,
with its frames and COLMAP files in `out` instead of work/."""
import importlib.util

from common import ROOT

VIDEO = ROOT / "examples" / "tiny-house" / "source" / "tiny-house_video-by-Sururi-Ballidag_Pexels.mp4"


def solve(out):
    out.mkdir(parents=True, exist_ok=True)
    if importlib.util.find_spec("pycolmap") is None:
        return                                            # check.py skips the case
    from cadanything import sfm
    img_dir, n, total = sfm.video_frames(VIDEO, out / "frames", step=3, scale=0.5)
    r = sfm.reconstruct(img_dir, out / "colmap", out / "sfm.npz", camera_model="SIMPLE_RADIAL", max_features=8000,
                        overlap=12, scale=0.5)
    print(f"  sfm: {r['frames']} of {n} frames, {r['points']} points, {r['seconds']:.0f} s")
