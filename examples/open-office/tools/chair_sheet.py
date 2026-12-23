"""Sheet of every fitted chair: its SAM 3 outline (yellow) and the projected CAD chair (magenta), on the photo."""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "tools")); sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
import cv2, numpy as np
import build as Bd
from cadanything.mesh import triangles
m = Bd.build()
cands = Bd.dedupe(Bd.dets("office chair", 0.4), 0.45)
tiles = []
for r in Bd.CHAIR_ROWS:
    d = [c for c in cands if [int(v) for v in c["box"]] == r["box"]][0]
    mk = Bd.mask_of(d); s = np.zeros((Bd.H, Bd.W), np.uint8)
    for p in m.parts:
        if p.object != r["id"]:
            continue
        Vp, Fp = triangles(p.shape, 3, 0.6); tri = Bd.CAM.project(Vp)[Fp]
        dep = (Vp - Bd.CAM.pos) @ Bd.CAM.R[2]
        ok = np.isfinite(tri).all(axis=(1, 2)) & (dep[Fp] > 200).all(axis=1)
        for q in np.round(tri[ok]).astype(np.int32):           # each triangle on its own: a solid outline (union)
            cv2.fillConvexPoly(s, q, 1)
    u0, v0, u1, v1 = r["box"]; pad = max(60, (u1 - u0) // 5)
    u0, v0, u1, v1 = max(0, u0 - pad), max(0, v0 - pad), min(Bd.W, u1 + pad), min(Bd.H, v1 + pad)
    img = cv2.cvtColor(Bd.IMG[v0:v1, u0:u1], cv2.COLOR_RGB2BGR).copy()
    th = max(2, (u1 - u0) // 200)
    for msk, col in ((mk, (0, 255, 255)), (s.astype(bool), (255, 0, 255))):
        cs, _ = cv2.findContours(msk[v0:v1, u0:u1].astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(img, cs, -1, col, th)
    t = cv2.resize(img, (360, 360))
    cv2.rectangle(t, (0, 0), (150, 26), (0, 0, 0), -1)
    cv2.putText(t, r["id"], (5, 19), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    tiles.append(t)
while len(tiles) % 4:
    tiles.append(np.zeros_like(tiles[0]))
rows = [np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]
cv2.imwrite(str(HERE / "out" / "chair_fit.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
print(len(Bd.CHAIR_ROWS), "chairs")
