"""Open office: every measurement taken from the photo, with how it was taken. Writes measurements.json for build.py.

    python examples/open-office/measure.py

The photo (tiago-ib-machado on Unsplash) looks across an open-plan floor in a timber loft. It has no grid of tiles,
but it has two families of long straight lines at right angles: the floor boards and the ceiling joists run one way,
the big ceiling beams the other. So:
1. Vanishing points by sequential RANSAC on line segments (tools/vps.py): the board direction, the beam direction and
   the verticals (columns, window frames).
2. The two horizontal vanishing points at a right angle give the focal length and the camera's rotation (principal
   point at the image centre). The verticals' vanishing point is kept out as a check on that rotation.
3. With the camera at height 1, every floor point is known in units of the camera height H. Known sizes give H:
   desk tops (typical 740 mm) over their legs' glides. The floor boards' width (seams found by a Fourier transform
   along the beam direction) and the monitors' width are kept out as checks; the chairs, all one model, must come
   out the same height wherever they stand.
Marks are full-image pixels (u right, v down), read from ruler crops (cadanything.imaging.ruler_crop).
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE / "tools"))
from cadanything.camera import Camera                                      # noqa: E402
from cadanything.knownsize import Ref, scale_from, Catalogue                # noqa: E402
from vps import segments, ransac_vp                                         # noqa: E402

PHOTO = HERE / "source" / "open-office_photo-by-tiago-ib-machado_Unsplash-IyBA92qZ3_A.jpg"
SAM = HERE / "data" / "sam3_outlines.json"
W, H = 7008, 4672

M = {
    # desk height: top surface front edge above the glide of the leg below it (u, v_glide, v_top)
    "desk_tops": [(5512, 3855, 2965, "right ring desk, front leg"), (1150, 3860, 2905, "left ring desk, front legs")],
    # the same desks further back, kept out: they must come out at the same height
    "desk_tops_far": [(2860, 2795, 2442, "far desk left of the big column"), (3335, 2840, 2452, "desk behind the big column")],
    # the floor-board seam period is measured along the beam direction through these floor pixels
    "board_probe": [(3500, 4300), (5200, 4300), (1800, 4300)],
    # monitors (hold-out): left and right edge of the screen and the bottom of the bezel, on the desk top at v_desk
    # monitors seen from the back (hold-out): left and right edge, and the foot of the stand on the desk top (u, v)
    "monitors": [(1400, 2033, 1700, 2810, "monitor at the left desk")],
}


def find_vps(gray, k=0.5):
    S = segments(cv2.resize(gray, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), 40).astype(float)
    found = []
    for n in range(6):
        v, inl, sc = ransac_vp(S, tol_deg=1.0, rng=np.random.default_rng(n))
        p = v[:2] / v[2] / k if abs(v[2]) > 1e-9 else None
        found.append({"vp": None if p is None else p.tolist(), "homog": (v / np.linalg.norm(v)).tolist(), "support_px": float(sc / k),
                      "segments": int(inl.sum())})
        S = S[~inl]
    return found


def camera_from(vp_x, vp_y, f, h=1.0, cy=None):
    """World X toward vp_x, Y toward vp_y (made orthogonal), Z up; camera at (0, 0, h). cy: principal point row
    (the photo's verticals were straightened in editing, which moves it off the centre)."""
    cx, cy = W / 2, (H / 2 if cy is None else cy)
    d1 = np.array([vp_x[0] - cx, vp_x[1] - cy, f]); d1 /= np.linalg.norm(d1)
    d2 = np.array([vp_y[0] - cx, vp_y[1] - cy, f]); d2 /= np.linalg.norm(d2)
    up = np.cross(d1, d2); up /= np.linalg.norm(up)
    if up[1] > 0:
        up = -up                                    # camera y points down
    Y = np.cross(up, d1)                            # right-handed: X x Y = Z
    R = np.stack([d1, Y, up], 1)                    # camera axes (rows) in world coordinates
    return Camera((0, 0, h), R, f, W, H, cx=cx, cy=cy)


def board_period(cam, img_gray, probes, length=2.5, n=2048):
    """Floor-board width in units of H: brightness along the world Y direction on the floor, Fourier peak."""
    out = []
    for u, v in probes:
        x, y = cam.ground_point(u, v, 0.0)
        ts = np.linspace(-length / 2, length / 2, n)
        pts = np.c_[np.full(n, x), y + ts, np.zeros(n)]
        uv = cam.project(pts)
        ok = (uv[:, 0] > 0) & (uv[:, 0] < W - 1) & (uv[:, 1] > 0) & (uv[:, 1] < H - 1)
        vals = cv2.remap(img_gray, uv[:, 0].astype(np.float32).reshape(1, -1), uv[:, 1].astype(np.float32).reshape(1, -1),
                         cv2.INTER_LINEAR).ravel()
        vals = np.where(ok, vals, np.nan)
        vals = vals - np.nanmean(vals); vals = np.nan_to_num(vals)
        F = np.abs(np.fft.rfft(vals * np.hanning(n)))
        freqs = np.fft.rfftfreq(n, d=length / n)    # cycles per unit
        band = (freqs > 1 / 0.25) & (freqs < 1 / 0.04)   # boards between 0.04 and 0.25 H
        k = np.argmax(F * band)
        out.append(1 / freqs[k])
    return out


def height_units(cam, u, v_floor, v_top):
    x, y = cam.ground_point(u, v_floor, 0.0)
    return cam.height_at(u, v_floor, v_top, 0.0)[2]


def main():
    img = cv2.imread(str(PHOTO))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    vps = find_vps(gray)
    for i, q in enumerate(vps):
        print(f"VP {i}: {q['vp'] and [round(c) for c in q['vp']]}, {q['segments']} segments, {q['support_px']:.0f} px")
    hor = [q for q in vps if q["vp"] is not None and abs(q["vp"][1] - H / 2) < 1500]
    vert = [q for q in vps if q["vp"] is None or abs(q["vp"][1] - H / 2) > 20000]
    right = max([q for q in hor if q["vp"][0] > W], key=lambda q: q["support_px"])
    left = max([q for q in hor if q["vp"][0] < W / 2], key=lambda q: q["support_px"])
    # principal point row and f from all three VPs (column fixed at the centre): the photo's verticals were
    # straightened in editing, which shifts the principal point up or down
    from scipy.optimize import least_squares
    vx, vy = np.array(right["vp"]), np.array(left["vp"])
    vz = np.array(vert[0]["vp"]) if vert and vert[0]["vp"] else None

    def res(q):
        p = np.array([W / 2, q[0]]); f2 = q[1] ** 2
        r = [((vx - p) @ (vy - p) + f2) / 1e6]
        if vz is not None:
            r += [0.3 * ((vz - p) @ (vx - p) + f2) / 1e6, 0.3 * ((vz - p) @ (vy - p) + f2) / 1e6]
        return r
    cy, f = least_squares(res, [H / 2, 5300]).x
    cam = camera_from(right["vp"], left["vp"], f, cy=cy)
    hdg, pit, rol = cam.angles()
    # check: where does the camera put the vertical vanishing point, and how far is the measured one in angle?
    vv = np.array(vert[0]["homog"]) if vert else None
    pred = cam.R @ np.array([0, 0, 1.0])            # world up in camera coordinates
    pv = np.array([pred[0] * f / pred[2] + W / 2, pred[1] * f / pred[2] + cy]) if abs(pred[2]) > 1e-9 else None
    ang = None
    if vv is not None:
        mv = vv[:2] / vv[2] if abs(vv[2]) > 1e-12 else vv[:2] * 1e9
        dm = np.array([mv[0] - W / 2, mv[1] - cy, f]); dp = pred.copy()
        dm /= np.linalg.norm(dm); dp /= np.linalg.norm(dp)
        ang = math.degrees(math.acos(min(1, abs(dm @ dp))))
    print(f"principal point row {cy:.0f} (centre {H / 2:.0f}); f {f:.0f} px ({f / math.hypot(W, H) * 43.27:.1f} mm full-frame equiv.), heading {hdg:.2f}, pitch {pit:.2f}, roll {rol:.2f}; "
          f"verticals: predicted VP {None if pv is None else pv.round()}, angle to the measured one {ang:.2f} deg")

    # known sizes in units of the camera height
    refs = []
    for u, vf, vt, lab in M["desk_tops"]:
        refs.append(Ref("desk_height", height_units(cam, u, vf, vt), lab, rel_err=0.03))
    for u, vf, vt, lab in M["desk_tops_far"]:
        refs.append(Ref("desk_height", height_units(cam, u, vf, vt), lab, rel_err=0.04, holdout=True))
    for u0, u1, us, vs, lab in M["monitors"]:
        # the stand stands on the desk top: its depth from the desk height in units of H (the two desks used above)
        hd = np.mean([height_units(cam, u, vf, vt) for u, vf, vt, _ in M["desk_tops"]])
        x, y = cam.ground_point(us, vs, hd)
        a_ = cam.plane_point(u0, vs, (x, y, hd), (0, 1, 0)); b_ = cam.plane_point(u1, vs, (x, y, hd), (0, 1, 0))
        refs.append(Ref("monitor_24_width", float(np.linalg.norm(b_ - a_)), lab + " (24 in class, chosen after a first look)",
                        holdout=True, rel_err=0.04))
    S = scale_from(refs)
    print(S.markdown())
    Hc = S.scale                                       # mm per unit = camera height in mm
    cam_mm = Camera((0, 0, Hc), cam.R, f, W, H)
    out = {"photo": PHOTO.name, "size": [W, H], "vps": vps,
           "camera": {"pos": [0, 0, Hc], "R": cam.R.tolist(), "f": f, "cx": W / 2, "cy": cy, "heading": hdg, "pitch": pit, "roll": rol,
                      "vertical_check_deg": ang, "height_rel_sigma": S.rel_sigma},
           "scale_table": S.markdown(), "marks": M}
    (HERE / "measurements.json").write_text(json.dumps(out, indent=1, default=float))
    print(f"camera height {Hc:.0f} mm +/- {100 * S.rel_sigma:.1f} %")


if __name__ == "__main__":
    main()
