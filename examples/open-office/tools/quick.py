"""Fast check: the model rendered from the photo's camera beside the photo, and the edge overlay."""
import sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
import cv2, numpy as np
import build as Bd
from cadanything.render_fast import from_camera
from cadanything.overlay import overlay
t = time.time(); m = Bd.build(); print("build %.0f s" % (time.time() - t))
rgb, depth, ids = from_camera(m, Bd.CAM, scale=0.2)
rgb = (np.clip(rgb, 0, 1) * 255).astype(np.uint8) if rgb.dtype != np.uint8 else rgb
ph = cv2.resize(cv2.imread(str(Bd.PHOTO)), (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_AREA)
cv2.imwrite(str(HERE.parents[1] / "work" / "oo_fast.jpg"), np.hstack([ph, cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)]))
overlay(m, Bd.CAM, Bd.PHOTO, str(HERE.parents[1] / "work" / "oo_overlay.jpg"), scale=0.25, thick=2)
