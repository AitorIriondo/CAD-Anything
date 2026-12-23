"""Radial lens distortion from straight lines (cadanything.vps.k1_from_lines): for each k1 (division model, r over the
half diagonal) the segments are undistorted and three vanishing points found; the k1 that lets the most segment length
agree with three VPs wins. Run: python distortion.py <photo>"""
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "skills" / "cad-anything" / "scripts"))
from cadanything.vps import k1_from_lines  # noqa: E402

if __name__ == "__main__":
    img = cv2.imread(sys.argv[1])
    best, table = k1_from_lines(img)
    for k1, sup in table:
        print(f"k1 {k1:+.3f}: support {sup:.0f}")
    print(f"best k1 {best:+.3f}")
