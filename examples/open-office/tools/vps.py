"""Vanishing points of a photo (cadanything.vps.find_vps): each with its support. Run: python vps.py <photo> [scale]"""
import sys
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "skills" / "cad-anything" / "scripts"))
from cadanything.vps import find_vps  # noqa: E402

if __name__ == "__main__":
    k = float(sys.argv[2]) if len(sys.argv) > 2 else 0.5
    img = cv2.imread(sys.argv[1])
    for n, q in enumerate(find_vps(img, n=5, k=k, min_len=40 * k / 0.5, tol_deg=0.6)):
        print(f"VP {n}: support {q['support_px']:.0f} px, {q['segments']} segs, at "
              f"{None if q['vp'] is None else [round(c) for c in q['vp']]} (full-res px)")
