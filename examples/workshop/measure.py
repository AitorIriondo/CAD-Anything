"""Workshop: every measurement taken from the photo, with how it was taken. Writes measurements.json for build.py.

    python examples/workshop/measure.py

The photo (camera-obscura on Unsplash) looks at a wall with two pegboards. A pegboard is the best ruler a photo can
hold: about 800 holes on one plane with one spacing. So:
1. The holes are found (cadanything.grid) and indexed per plywood panel: each board is two panels whose hole grids
   do not line up across the seam.
2. One camera is fitted to all four panels at once (focal length, heading, pitch; each panel its own origin and a
   small rotation, each board its own depth). The hole spacing is the unit. Roll and panel rotation trade against
   each other, so roll is set from the vertical edges of the room and the bench's front edge.
3. Objects of known size on the boards give the spacing in mm: the A4 sheet pinned to the right board and the 50
   tooth chainring on the left one (chain pitch 1/2 in, teeth counted in the photo). Kept out as checks: the 2 kg
   fire extinguisher, a 400 ml aerosol can on the bench, and the TV (reported as a diagonal in inches).
4. The bench top meets the wall behind the left board; its front edge then gives its depth. The floor is not in the
   picture: it is placed one typical workbench height below the top (marked typical in the evidence).
Object outlines come from SAM 3 text prompts (segment_sam3.py, optional: its output is kept in data/), and are merged
into one list of instances here.
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
from cadanything.camera import Camera, pitch_roll_from_verticals          # noqa: E402
from cadanything.grid import detect_dots, fit_grid                         # noqa: E402
from cadanything.frommask import rasterise, plane_coords                   # noqa: E402
from cadanything.knownsize import Ref, scale_from                          # noqa: E402

PHOTO = HERE / "source" / "workshop_photo-by-camera-obscura_Unsplash-v-LAxH7JSzI.jpg"
SAM = HERE / "data" / "sam3_outlines.json"
W, H = 4576, 3432
P0 = 32.0                      # provisional hole pitch (mm); the known sizes rescale everything afterwards
ROLL = 0.3                     # deg, from vertical edges (0.1 to 0.9) and the bench front edge (0.3 to 0.5)

# ---------------------------------------------------------------- marks read on ruler crops (full-image px)
M = {
    "boards": {"left": (380, 330, 1870, 1850), "right": (2580, 320, 4260, 1850)},
    "seam_v": {"left": 1090, "right": 1020},          # rows of holes above / below the seam between two panels
    "bench_back_left": (1150, 2365),                   # where the steel top meets the wall, left end
    "bench_front": [(1000, 2522), (1900, 2521), (3000, 2546)],
    "bench_front_left_u": 953, "bench_front_right_u": 3040,
    "bench_drawer_bottom_v": 2890, "bench_band_v": 2554,
    "drawer_splits_u": [1270, 2620],                   # joints between drawer fronts on the front edge
    "niche": (2665, 2610, 3005, 2905),                 # open box at the right end of the bench (u0, v0, u1, v1)
    "tv": (1278, 2, 2979, 269),
    "receiver": (1798, 258, 2531, 442),
    "shelf_right": (3946, 1838, 4570, 1940),
    "chainring_teeth": 50,                             # counted: FFT of the brightness around the rim (peaks 50, 51)
    "a4_sheet_id": "sheet of paper",
}


def load_instances(min_score=0.4):
    """Merge SAM 3 detections of all prompts into one instance list (one label each). Specific prompts first; a
    detection mostly inside one already kept is a duplicate."""
    res = json.loads(SAM.read_text())
    skip = {"wall", "label", "cable", "handle", "board", "rack", "table", "floor", "ceiling", "plastic bag", "tube",
            "seat", "gear", "lamp", "drawer", "hook", "pegboard"}
    generic = ["tool", "box", "container", "electronic device", "product package", "metal rod"]
    order = [k for k in res if k not in skip and k not in generic] + generic
    S = 4
    inst = []
    for key in order:
        for d in sorted(res.get(key, []), key=lambda d: -d["score"]):
            if d["score"] < min_score or not d["contours"]:
                continue
            m = rasterise(d["contours"], (H // S, W // S), 1 / S)
            a = m.sum()
            if a < 20:
                continue
            if any(np.logical_and(m, o["m"]).sum() / a > 0.6 for o in inst):
                continue
            inst.append({"label": key, "score": d["score"], "box": d["box"], "contours": d["contours"], "m": m})
    for i, o in enumerate(inst):
        o["id"] = i
        del o["m"]
    return inst, res


def panels(gray):
    out, found = {}, 0
    for b, box in M["boards"].items():
        q = detect_dots(gray, box, min_d=7, max_d=18)
        found += len(q)
        one = fit_grid(q)                                # the whole board as one grid: the seam shows in its error
        for part, sel in (("top", q[:, 1] < M["seam_v"][b]), ("bottom", q[:, 1] >= M["seam_v"][b])):
            out[f"{b}_{part}"] = fit_grid(q[sel])
        print(f"{b} board: {len(q)} holes found; one grid: {len(one.idx)} indexed, rms {one.rms_px:.1f} px; per panel: "
              + ", ".join(f"{part} {len(out[f'{b}_{part}'].idx)} indexed, rms {out[f'{b}_{part}'].rms_px:.1f} px"
                          for part in ("top", "bottom")))
    print(f"holes found on both boards: {found}")
    return out


def solve_camera(G):
    names = list(G)
    board = {n: n.split("_")[0] for n in names}

    def pts3(n, q, depth_left):
        k = names.index(n)
        x0, z0, rot = q[3 * k:3 * k + 3]
        ij = G[n].idx
        c, s = math.cos(rot), math.sin(rot)
        u, v = ij[:, 0] * P0, -ij[:, 1] * P0
        return np.c_[x0 + c * u - s * v, np.full(len(ij), 4500.0 if board[n] == "right" else depth_left), z0 + s * u + c * v]

    def unpack(x):
        return Camera.look((0, 0, 0), x[0], x[1], math.exp(x[2]), W, H, ROLL), x[3:-1], x[-1]

    def res(x):
        cam, q, dl = unpack(x)
        return np.concatenate([(cam.project(pts3(n, q, dl)) - G[n].pts).ravel() for n in names])

    c0 = Camera.look((0, 0, 0), 0, -5, 6800, W, H, ROLL)
    x0 = [0, -5, math.log(6800)]
    for n in names:
        p = c0.plane_point(*G[n].to_px([[0, 0]])[0], (0, 4500, 0), (0, 1, 0))
        x0 += [p[0], p[2], 0.0]
    x0 += [4500.0]
    s = least_squares(res, x0, loss="soft_l1", f_scale=2.0, x_scale="jac")
    cam, q, dl = unpack(s.x)
    e = np.linalg.norm(res(s.x).reshape(-1, 2), axis=1)
    pan = {}
    for n in names:
        k = names.index(n)
        pan[n] = {"x0": float(q[3 * k]), "z0": float(q[3 * k + 1]), "rot_deg": math.degrees(q[3 * k + 2]),
                  "y": 4500.0 if board[n] == "right" else float(dl),
                  "cols": [int(G[n].idx[:, 0].min()), int(G[n].idx[:, 0].max())],
                  "rows": [int(G[n].idx[:, 1].min()), int(G[n].idx[:, 1].max())], "rms_px": G[n].rms_px, "holes": len(G[n].idx)}
    return cam, pan, {"median_px": float(np.median(e)), "p90_px": float(np.percentile(e, 90)), "n": int(len(e))}


def panel_frame(p):
    """origin, x direction (along rows), up direction of a panel on its wall plane (mm, provisional scale)."""
    r = math.radians(p["rot_deg"])
    return np.array([p["x0"], p["y"], p["z0"]]), np.array([math.cos(r), 0, math.sin(r)]), np.array([-math.sin(r), 0, math.cos(r)])


def on_panel(cam, p, px, offset=0.0):
    o, ex, ez = panel_frame(p)
    o = o + np.array([0, -offset, 0])
    q = plane_coords(cam, px, o, (0, -1, 0), ex)
    return q


def main():
    img = cv2.imread(str(PHOTO))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    G = panels(gray)
    cam, pan, fit = solve_camera(G)
    print("camera: f %.0f px, heading %.2f, pitch %.2f, roll %.2f; holes %d, median %.2f px, 90%% %.2f px"
          % (cam.f, *cam.angles(), fit["n"], fit["median_px"], fit["p90_px"]))

    # vertical edges, as the check on roll
    L = cv2.createLineSegmentDetector(0).detect(gray)[0].reshape(-1, 4)
    d = L[:, 2:] - L[:, :2]
    ln, ang = np.hypot(*d.T), np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 180
    segs = [((a, b), (c, e)) for a, b, c, e in L[(ln > 200) & (np.abs(ang - 90) < 6)]]
    pr_vert = pitch_roll_from_verticals(segs, cam.f, W, H)

    inst, raw = load_instances()
    by = lambda lab: [o for o in inst if o["label"] == lab]

    # ---------------------------------------------------------------- known sizes (provisional mm)
    sheet = max(raw["sheet of paper"], key=lambda d: d["score"])
    q = on_panel(cam, pan["right_top"], np.array(sheet["contours"][0], float), offset=1.0)
    (_, _), (a, b), _ = cv2.minAreaRect(q.astype(np.float32))
    a4_long = max(a, b)
    ring = max(raw["chainring"], key=lambda d: d["box"][2] - d["box"][0])
    q = on_panel(cam, pan["left_top"], np.array(ring["contours"][0], float), offset=30.0)
    (_, _), (a, b), _ = cv2.minAreaRect(q.astype(np.float32))
    (_, _), (ea, eb), _ = cv2.fitEllipse(q.astype(np.float32))
    ring_d = max(ea, eb)                                      # a ring tilted on its hook: the long axis is its diameter
    N = M["chainring_teeth"]
    ring_tip = 12.7 / math.sin(math.pi / N) + 0.6 * 7.9      # pitch circle + tooth tips (0.6 roller diameters)

    ext = max(raw["fire extinguisher"], key=lambda d: d["score"])
    q = on_panel(cam, pan["right_top"], np.array(ext["contours"][0], float), offset=-30.0 + 110)   # on the wall, axis ~110 mm out
    ext_h = float(np.ptp(q[:, 1]))

    tv = M["tv"]

    tv_pts = on_panel(cam, pan["right_top"], np.array([[tv[0], tv[3]], [tv[2], tv[3]]], float), offset=60.0)
    tv_w = float(np.linalg.norm(tv_pts[1] - tv_pts[0]))
    refs = [Ref("a4_long", a4_long, "A4 sheet pinned to the right board", rel_err=0.02),
            Ref("chainring_tip", ring_d, f"{N} tooth chainring on the left board", value=round(ring_tip, 1),
                value_rel_sigma=0.012, rel_err=0.02),
            Ref("fire_extinguisher_small_height", ext_h, "fire extinguisher on the wall (body and valve)", holdout=True,
                rel_err=0.03),
            Ref("tv_50in_width", tv_w, "TV above the boards (class chosen after a first look: a check, not proof)",
                holdout=True, rel_err=0.01)]
    ext_known = {"fire_extinguisher_small_height": {"kind": "typical", "value": 340, "lo": 280, "hi": 400,
                                                     "source": "portable 1-2 kg powder extinguishers (EN 3), 280-400 mm"},
                 "tv_50in_width": {"kind": "typical", "value": 1118, "lo": 1107, "hi": 1130,
                                   "source": "50 in 16:9 panel 1107 mm wide plus a thin bezel"}}
    from cadanything.knownsize import Catalogue
    cat = Catalogue.default(ext_known)
    S = scale_from(refs, cat)
    s = S.scale
    pitch = P0 * s
    print(S.markdown())
    print("hole pitch %.1f mm (+/- %.1f %%)" % (pitch, 100 * S.rel_sigma))

    # rescale the camera world about the camera (all model points scale with the pitch)
    for p in pan.values():
        p["x0"] *= s; p["z0"] *= s; p["y"] *= s
    wall_y = pan["right_top"]["y"] + (12 + 20)       # board 12 mm plywood on 20 mm battens: the concrete behind
    # bench top
    B = cam.plane_point(*M["bench_back_left"], (0, wall_y, 0), (0, 1, 0))
    z_top = B[2]
    fl = cam.ground_point(M["bench_front_left_u"], M["bench_front"][0][1], z_top)
    fr = cam.ground_point(M["bench_front_right_u"], M["bench_front"][-1][1], z_top)
    y_front = (fl[1] + fr[1]) / 2
    band = cam.plane_point(1000, M["bench_band_v"], (0, fl[1], 0), (0, 1, 0))[2]
    bottom = cam.plane_point(1600, M["bench_drawer_bottom_v"], (0, fl[1], 0), (0, 1, 0))[2]
    splits = [cam.plane_point(u, 2700, (0, y_front, 0), (0, 1, 0))[0] for u in M["drawer_splits_u"]]
    n0 = cam.plane_point(M["niche"][0], M["niche"][3], (0, y_front, 0), (0, 1, 0))
    n1 = cam.plane_point(M["niche"][2], M["niche"][1], (0, y_front, 0), (0, 1, 0))
    bench_h = 900.0                                   # typical workbench height (820-980): the floor is not visible
    z_floor = z_top - bench_h

    # TV and checks after the scale
    tv_w_mm = tv_w * s
    tv_diag_in = tv_w_mm * math.hypot(16, 9) / 16 / 25.4
    ext_h_mm = ext_h * s

    world = lambda p: [float(p[0]), float(p[1]), float(p[2] - z_floor)]
    cam_w = cam.with_(pos=np.array([0.0, 0.0, -z_floor]))
    out = {
        "photo": PHOTO.name, "size": [W, H],
        "camera": {"pos": cam_w.pos.tolist(), "heading": cam_w.angles()[0], "pitch": cam_w.angles()[1],
                   "roll": cam_w.angles()[2], "f": cam_w.f},
        "fit": fit, "verticals_pitch_roll": list(pr_vert),
        "pitch_mm": pitch, "scale_rel_sigma": S.rel_sigma,
        "panels": {n: {**p, "z0": p["z0"] - z_floor} for n, p in pan.items()},
        "wall_y": wall_y,
        "bench": {"top_z": z_top - z_floor, "x0": fl[0], "x1": fr[0], "y_front": y_front, "y_back": wall_y,
                  "band_z": band - z_floor, "drawer_bottom_z": bottom - z_floor, "splits_x": splits,
                  "niche": [n0[0], n1[0], n0[2] - z_floor, n1[2] - z_floor], "height_basis": "typical 900 (820-980)"},
        "refs": {"a4_long_mm": a4_long * s, "chainring_tip_mm": ring_d * s, "chainring_model_tip_mm": ring_tip,
                 "extinguisher_height_mm": ext_h_mm, "tv_width_mm": tv_w_mm, "tv_diagonal_in": tv_diag_in},
        "scale_table": S.markdown(),
        "instances": inst,
        "marks": M,
    }
    (HERE / "measurements.json").write_text(json.dumps(out, indent=1, default=float))
    print("bench top %.0f mm deep, %.0f wide; TV %.0f mm wide = %.1f in; extinguisher %.0f mm; camera %.0f mm high"
          % (wall_y - y_front, fr[0] - fl[0], tv_w_mm, tv_diag_in, ext_h_mm, -z_floor))
    print(len(inst), "instances")


if __name__ == "__main__":
    main()
