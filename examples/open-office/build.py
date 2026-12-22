"""Open office: the CAD model, built from measurements.json (made by measure.py), the SAM 3 outlines and the
parametric pieces in office_lib.py.

    python examples/open-office/build.py        # -> out/ : STEP, GLB, evidence.md, check.txt, drawings

Every chair, desk, monitor, column, pot and window is a parametric solid placed by a measurement; outlines only say
where things are and how big, never what their surfaces look like. Coordinates: mm; the camera at x = y = 0, 1.40 m
above the floor; x along the floor boards and joists, y along the ceiling beams, z up.
"""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import office_lib as O                                                       # noqa: E402
sys.path.insert(0, str(HERE / "tools"))
from fitpose import fit                                                      # noqa: E402
from cadanything import shapes as S                                         # noqa: E402
from cadanything.camera import Camera                                       # noqa: E402
from cadanything.colour import Palette                                      # noqa: E402
from cadanything.frommask import rasterise, lathe_standing                  # noqa: E402
from cadanything.materials import define                                    # noqa: E402
from cadanything.model import Model, place                                  # noqa: E402

MEAS = json.loads((HERE / "measurements.json").read_text(encoding="utf-8"))
W, H = MEAS["size"]
C = MEAS["camera"]
CAM = Camera(C["pos"], np.array(C["R"]), C["f"], W, H, cx=C["cx"], cy=C["cy"])
PHOTO = HERE / "source" / MEAS["photo"]
IMG = cv2.cvtColor(cv2.imread(str(PHOTO)), cv2.COLOR_BGR2RGB)
RAW = json.loads((HERE / "data" / "sam3_outlines.json").read_text())
DESK_Z = 740.0
BEAM_Z = 3910.0                       # bottom of the beams over the right column (measure.py notes)
COL_W = 285.0                         # the columns whose feet are seen: 283 and 284 mm
NEUTRAL = [(3400, 1550, 3600, 1700), (6300, 1650, 6500, 1800), (2400, 2050, 2650, 2200)]   # two white walls, the whiteboard
PAL = Palette(IMG, NEUTRAL)


def dets(key, min_score=0.5):
    return [d for d in RAW.get(key, []) if d["score"] >= min_score]


def mask_of(d):
    return rasterise(d["contours"], (H, W))


def dedupe(ds, iou=0.5):
    keep = []
    for d in sorted(ds, key=lambda d: -d["score"]):
        b = d["box"]
        ok = True
        for q in keep:
            c = q["box"]
            ix = max(0, min(b[2], c[2]) - max(b[0], c[0])); iy = max(0, min(b[3], c[3]) - max(b[1], c[1]))
            inter = ix * iy; a = (b[2] - b[0]) * (b[3] - b[1]); a2 = (c[2] - c[0]) * (c[3] - c[1])
            if inter / min(a, a2) > iou:
                ok = False; break
        if ok:
            keep.append(d)
    return keep


def view_dir():
    f = CAM.R[2].copy(); f[2] = 0
    return f / np.linalg.norm(f)


# ---------------------------------------------------------------------------------------------- materials
def materials():
    def col(box):
        x0, y0, x1, y1 = box
        m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True
        return PAL.of(m)
    fl = col((3800, 3800, 4600, 4100))                                    # honey pine between the reflections, cast removed
    define("pine_floor", "wood", fl, rgb2=tuple(int(c * 0.8) for c in fl), rough=0.35, scale_mm=600, grain_dir="x",
           ring_scale=2.0, distortion=4.0, board_var=0.18, coat=0.18)
    define("floor_dark", "plain", (40, 30, 24), rough=0.9)
    define("timber_dark", "wood", col((3080, 2500, 3250, 2900)), rgb2=tuple(int(c * 0.7) for c in col((3080, 2500, 3250, 2900))),
           rough=0.6, scale_mm=600, grain_dir="z", ring_scale=2.0, distortion=6.0)
    define("ceiling_timber", "wood", col((2600, 150, 2900, 300)), rgb2=tuple(int(c * 0.7) for c in col((2600, 150, 2900, 300))),
           rough=0.6, scale_mm=500, grain_dir="x")
    define("beam_black", "plastic", col((4500, 1060, 4700, 1100)), rough=0.6)
    define("wall_white", "plaster", (226, 222, 214), rough=0.9)          # white paint (typical): the photo's wall is in shade
    define("desk_top", "plain", (26, 36, 42), rough=0.9)               # matt slate linoleum (the photo's top shows the lights)
    define("desk_edge", "wood", (196, 150, 104), rough=0.5, scale_mm=60, grain_dir="x")
    define("leg_green", "metal", col((5480, 3300, 5540, 3500)), rough=0.45)
    define("chair_white", "plastic", (226, 226, 222), rough=0.35)
    define("chair_mesh", "fabric", (74, 76, 82), rough=0.9, scale_mm=2)
    define("chair_cushion", "fabric", (40, 40, 44), rough=0.85, scale_mm=3)
    define("caster_grey", "plastic", (120, 122, 126), rough=0.4)
    define("black_plastic", "plastic", (30, 30, 32), rough=0.45)
    define("monitor_black", "plastic", (24, 24, 26), rough=0.35)
    define("lamp_white", "plastic", (236, 236, 234), rough=0.4)
    define("led_soft", "emit", (255, 250, 242), strength=12.0)
    define("cable_black", "rubber", (20, 20, 20), rough=0.6)
    define("duct_alu", "brushed", (196, 198, 202), rough=0.32)
    define("window_frame", "metal", (32, 34, 38), rough=0.5)
    define("window_glass", "emit", (212, 228, 246), strength=3.5)       # the bright overcast sky in the openings
    define("wb_frame", "brushed", (170, 172, 176), rough=0.35)
    define("wb_white", "plastic", (240, 242, 244), rough=0.2)
    define("pot_terracotta", "ceramic", col((5150, 3100, 5400, 3350)), rough=0.6)    # the pots' colour from the photo
    define("leaf", "leaf", (52, 104, 46), rgb2=(84, 136, 60), rough=0.45)
    define("leaf_palm", "leaf", (66, 118, 52), rgb2=(96, 146, 66), rough=0.45)
    define("stem", "plastic", (70, 92, 46), rough=0.6)


# ---------------------------------------------------------------------------------------------- structure
COLUMNS = []          # (x, y, how)


def columns(m):
    """Columns: where the foot is seen, from the foot; elsewhere from the column's width in the image (all the
    columns are one size, 285 mm, as the two with visible feet show) at mid height of their visible part."""
    for d in dedupe(dets("wooden column", 0.36), 0.3):
        mk = mask_of(d)
        ys, xs = np.nonzero(mk)
        v0, v1 = ys.min(), ys.max()
        rows = np.linspace(v0 + 0.3 * (v1 - v0), v0 + 0.7 * (v1 - v0), 9)
        wpx = np.median([np.ptp(xs[np.abs(ys - r) < 3]) for r in rows if np.any(np.abs(ys - r) < 3)])
        uc = float(np.median(xs[np.abs(ys - (v0 + v1) / 2) < 30]))
        if v1 > 3250:                                            # the foot is on the floor in the picture
            x, y = CAM.ground_point(uc, v1, 0.0)
            how = "foot on the floor"
        else:
            depth = CAM.f * COL_W / wpx
            P = CAM.pos + CAM.ray(uc, (v0 + v1) / 2) * depth / (CAM.ray(uc, (v0 + v1) / 2) @ CAM.R[2])
            x, y = P[0], P[1]
            how = f"depth from its width ({wpx:.0f} px for 285 mm)"
        if any(math.hypot(x - a, y - b) < 600 for a, b, _ in COLUMNS) or y > 40000:
            continue
        COLUMNS.append((float(x), float(y), how))
    for i, (x, y, how) in enumerate(COLUMNS):
        name = f"Column {i + 1}"
        m.add(f"{name} | post", S.bx(x - COL_W / 2, x + COL_W / 2, y - COL_W / 2, y + COL_W / 2, 0, BEAM_Z), "timber_dark")
        m.evidence(name, "measured" if "foot" in how else "estimated", how, 60 if "foot" in how else 600)


BOARD_W = None
FLOOR_X = (-6500, 14000)          # boards here (what the camera sees); the room runs on to ROOM_X1
ROOM_X1 = 26000


def floor_boards(m, yw):
    """Pine boards along x (the joists' direction): their width from the photo's seams at its bottom edge (four
    gaps between five seams on two columns of pixels), random lengths 2.1-4.2 m with staggered end joints."""
    global BOARD_W
    gaps = []
    for u, vs in ((3400, (4440, 4520, 4610)), (3600, (4395, 4485, 4560))):
        P = np.array([CAM.ground_point(u, v, 0) for v in vs])
        gaps += list(np.abs(np.diff(P[:, 1])))
    BOARD_W = float(np.mean(gaps))
    rng = np.random.default_rng(7)
    n = 0
    for y in np.arange(600, yw, BOARD_W):
        x = FLOOR_X[0] - rng.uniform(0, 3000)
        while x < FLOOR_X[1]:
            L = rng.uniform(2100, 4200)
            a, b = max(x, FLOOR_X[0]), min(x + L, FLOOR_X[1])
            if b - a > 60:
                m.add(f"Floor | board {n}", S.bx(a + 1, b - 1, y + 1, min(y + BOARD_W, yw) - 1, -20, 0).edges(">Z").chamfer(0.8),
                      "pine_floor")
                n += 1
            x += L
    m.evidence("Floor", "measured", f"{n} pine boards {BOARD_W:.0f} mm wide (seams at the photo's bottom edge, gaps "
               f"{', '.join(f'{g:.0f}' for g in gaps)} mm); lengths and joints guessed (2.1-4.2 m, staggered)", 15)


def room(m):
    ys = [y for _, y, _ in COLUMNS]
    xs = [x for x, _, _ in COLUMNS]
    yw = max(ys) + 1800
    x0, x1 = FLOOR_X[0], ROOM_X1
    floor_boards(m, yw)
    m.add("Room | subfloor", S.bx(x0, x1, 600, yw, -60, -20), "floor_dark")
    m.add("Room | floor beyond", S.bx(FLOOR_X[1], x1, 600, yw, -20, 0), "pine_floor")
    m.add("Room | left wall", S.bx(x0 - 250, x0, -2000, yw + 250, 0, BEAM_Z + 700), "wall_white")
    m.add("Room | back wall", S.bx(x0, x1, yw, yw + 250, 0, BEAM_Z + 700), "wall_white")
    m.evidence("Room", "estimated", f"floor from the camera height; back wall 1.8 m behind the last column (guessed: "
               f"its foot is hidden), at y = {yw:.0f}; left wall guessed (outside the picture)", 1500)
    # ceiling: beams along y over the column lines, joists along x on them, a boarded deck above
    beam_xs = sorted({round(x / 100) * 100 for x, _, _ in COLUMNS})
    for x in beam_xs:
        m.add("Ceiling | beam", S.bx(x - 140, x + 140, -2000, yw, BEAM_Z, BEAM_Z + 330), "beam_black")
    for y in np.arange(-1500, yw, 600):
        m.add("Ceiling | joist", S.bx(x0, x1, y - 40, y + 40, BEAM_Z + 330, BEAM_Z + 530), "ceiling_timber")
    for x in np.arange(FLOOR_X[0], ROOM_X1, 140):                 # boarded deck over the joists, boards along y
        m.add("Ceiling | deck board", S.bx(x + 1, x + 139, -2000, yw, BEAM_Z + 530, BEAM_Z + 552), "ceiling_timber")
    m.evidence("Ceiling", "estimated", "beam bottoms 3910 mm (top of the right column); beams over the column lines; "
               "joists every 600 mm and their depth typical", 150)
    return yw


def windows(m, yw):
    """Steel windows in the back wall: each outlined window on the wall plane (width and head measured, the sill
    hidden behind the desks: typical 900 mm), then the same window repeated at the measured spacing along the wall
    where the photo shows wall but no outline (guessed)."""
    seen = []
    for d in dedupe(dets("window", 0.5), 0.3):
        u0, v0, u1, v1 = d["box"]
        a = CAM.plane_point(u0, v1, (0, yw, 0), (0, 1, 0)); b = CAM.plane_point(u1, v0, (0, yw, 0), (0, 1, 0))
        w, z1 = abs(b[0] - a[0]), max(a[2], b[2])
        if 300 < w < 3500 and z1 < BEAM_Z:
            seen.append(((a[0] + b[0]) / 2, w, z1))
    seen.sort()
    w_med = float(np.median([s_[1] for s_ in seen])); head = float(np.median([s_[2] for s_ in seen]))
    gaps = [b_[0] - a_[0] for a_, b_ in zip(seen, seen[1:]) if b_[0] - a_[0] > w_med * 1.1]
    step = float(np.median(gaps)) if gaps else 2 * w_med
    xs = [(x, w, z1, "measured") for x, w, z1 in seen]
    x = seen[0][0]
    while x - step > FLOOR_X[0] + w_med:
        x -= step; xs.append((x, w_med, head, "guessed"))
    x = seen[-1][0]
    while x + step < ROOM_X1 - w_med:
        x += step
        if all(abs(x - q[0]) > w_med for q in xs):
            xs.append((x, w_med, head, "guessed"))
    wall = next(p_ for p_ in m.parts if p_.label == "Room | back wall")
    cut = wall.shape
    for x, w, z1, how in xs:                                         # openings in the wall for the windows
        cut = cut.cut(S.bx(x - w / 2 + 2, x + w / 2 - 2, yw - 5, yw + 300, 902, z1 - 2).val())
    wall.shape = cut
    for i, (x, w, z1, how) in enumerate(sorted(xs)):
        z0 = 900.0
        m.extend(f"Window {i + 1}", O.window(w, z1 - z0, bars_v=1, bars_h=4), x=x, y=yw - 1, z=z0)
        m.evidence(f"Window {i + 1}", "estimated" if how == "measured" else "guessed",
                   "width and head from its outline on the back wall; sill typical 900 mm" if how == "measured" else
                   f"repeats the seen windows ({w_med:.0f} mm wide, every {step:.0f} mm) where the wall continues", 300)


# ---------------------------------------------------------------------------------------------- furniture
PODS = []             # (cx, cy, r_out, r_in)
LOOSE = []            # monitors on desks that are not seen: (x, y)
IOU = {}              # object -> (overlap with its outline at the first guess, after fitting)


def pods(m):
    """Round pod desks: the front edge of each desk top, back-projected onto the plane of the top (740 mm, the desk
    height that set the scale), is fitted with a circle; the inner edge is a typical 750 mm desk depth inside."""
    from scipy.optimize import least_squares
    tops = [d for d in RAW["table top"] if d["score"] >= 0.8]
    legs = [d for d in dets("table leg", 0.45)]
    leg_pts = []
    for d in legs:
        c = np.array(max(d["contours"], key=len), float)
        b = c[c[:, 1] > c[:, 1].max() - 8]
        try:
            leg_pts.append(CAM.ground_point(float(b[:, 0].mean()), float(c[:, 1].max()) - 15, 0.0))
        except ValueError:
            pass
    for i, d in enumerate(tops):
        mk = mask_of(d)
        ys, xs = np.nonzero(mk)
        P = []
        for u in np.arange(xs.min() + 5, xs.max() - 5, 8):
            col = ys[xs == u]
            if len(col) > 3:
                P.append(CAM.ground_point(u, col.max(), DESK_Z))
        P = np.array(P)
        s = least_squares(lambda p: np.hypot(P[:, 0] - p[0], P[:, 1] - p[1]) - p[2], np.r_[P.mean(0) + [0, 1500], 1500],
                          loss="soft_l1", f_scale=30)
        cx, cy, R = s.x
        rms = float(np.sqrt(np.median((np.hypot(P[:, 0] - cx, P[:, 1] - cy) - R) ** 2)))
        if rms > 120 or not 900 < R < 2600:
            continue
        r_in = R - 750
        my_legs = [(x - cx, y - cy) for x, y in leg_pts if r_in - 300 < math.hypot(x - cx, y - cy) < R + 400]
        my_legs = [(r_ * math.cos(a), r_ * math.sin(a)) for a, r_ in
                   [(math.atan2(y, x), (R + r_in) / 2) for x, y in my_legs]]
        holes = [(x - cx, y - cy, COL_W / 2) for x, y, _ in COLUMNS if r_in - 150 < math.hypot(x - cx, y - cy) < R + 150]
        name = f"Pod desk {len(PODS) + 1}"
        m.extend(name, O.ring_desk(R, r_in, legs=my_legs, column_holes=holes), x=cx, y=cy)
        PODS.append((cx, cy, R, r_in))
        m.evidence(name, "measured", f"front edge of the top fitted with a circle (R {R:.0f} mm, rms {rms:.0f} mm, "
                   f"{len(P)} points); depth 750 mm typical; {len(my_legs)} legs where they are seen; full ring assumed", 60)


def nearest_pod(x, y):
    if not PODS:
        return None
    return min(PODS, key=lambda p: abs(math.hypot(x - p[0], y - p[1]) - p[2]))


def chairs(m):
    """Every chair: the lowest caster in the outline stands on the floor; the base centre is one base radius behind
    it along the line of sight; the chair faces the nearest pod's centre (the people sit at the outside of the ring)."""
    n = 0
    fw = view_dir()
    placed = []
    for d in dedupe(dets("office chair", 0.5), 0.45):
        mk = mask_of(d)
        ys, xs = np.nonzero(mk)
        vb = ys.max()
        ub = float(np.median(xs[ys > vb - 6]))
        if vb > H - 30:
            continue
        try:
            x, y = CAM.ground_point(ub, vb, 0.0)
        except ValueError:
            continue
        x, y = x + 300 * fw[0], y + 300 * fw[1]
        if any(math.hypot(x - a, y - b) < 550 for a, b in placed):
            continue
        p = nearest_pod(x, y)
        if p and math.hypot(x - p[0], y - p[1]) < p[2] + 900:
            yaw = math.degrees(math.atan2(p[1] - y, p[0] - x)) + 90       # front (local -y) toward the pod centre
        else:
            yaw = math.degrees(math.atan2(fw[1], fw[0])) + 90
        parts = O.office_chair(back_h=460, back_w=470)
        x, y, yaw, iou, iou0 = fit(parts, mk, CAM, x, y, yaw)            # place and turn fitted to the outline
        if p:
            r = math.hypot(x - p[0], y - p[1])
            if r < p[2] + 120:                                         # the seat may tuck under the top, not more
                k = (p[2] + 120) / r
                x, y = p[0] + (x - p[0]) * k, p[1] + (y - p[1]) * k
        n += 1
        name = f"Chair {n}"
        IOU[name] = (iou0, iou)
        m.extend(name, parts, x=x, y=y, yaw_deg=yaw)
        placed.append((x, y))
        m.evidence(name, "measured", f"place and turn fitted to its SAM 3 outline (overlap {100 * iou:.0f} %, from "
                   f"{100 * iou0:.0f} % at the first guess); backrest top 990 mm (the mean of ten fully seen chairs, all one model)", 120)
    return n


def monitors(m):
    """Monitors: the bottom of the outline is the panel's lower edge, 105 mm above the desk top: the ray there gives
    the place; the width comes from the outline at that depth (24 in class as the hold-out measured)."""
    n = 0
    for d in dedupe(dets("computer monitor", 0.36), 0.4):
        mk = mask_of(d)
        ys, xs = np.nonzero(mk)
        vb, u_l, u_r, vt = ys.max(), np.percentile(xs, 2), np.percentile(xs, 98), ys.min()
        uc = (u_l + u_r) / 2
        try:
            x, y = CAM.ground_point(uc, vb, DESK_Z + 105)
        except ValueError:
            continue
        p = nearest_pod(x, y)
        on_pod = p and (p[3] - 600 < math.hypot(x - p[0], y - p[1]) < p[2] + 600)      # snap onto a pod when near one
        if on_pod:
            r = (p[2] + p[3]) / 2 + 120
            a = math.atan2(y - p[1], x - p[0])
            x, y = p[0] + r * math.cos(a), p[1] + r * math.sin(a)
        else:
            fw = view_dir()
            a = math.atan2(-fw[1], -fw[0])                              # screen toward the camera
            LOOSE.append((x, y))
        depth = (np.array([x, y, DESK_Z]) - CAM.pos) @ CAM.R[2]
        w = (u_r - u_l) * depth / CAM.f
        hgt = (vb - vt) * depth / CAM.f
        w = float(np.clip(w, 480, 640)); hgt = float(np.clip(hgt, 280, 380))
        yaw = math.degrees(a) - 90 + 180                               # screen (-y) outward, toward the chairs
        n += 1
        m.extend(f"Monitor {n}", O.monitor(w, hgt), x=x, y=y, z=DESK_Z, yaw_deg=yaw)
        m.evidence(f"Monitor {n}", "measured", f"place from the panel's lower edge; {w:.0f} x {hgt:.0f} mm from its outline", 80)
    # desks implied by monitors standing where no desk top was outlined: one straight desk under each group
    groups = []
    for x, y in LOOSE:
        for g in groups:
            if any(math.hypot(x - a, y - b) < 1400 for a, b in g):
                g.append((x, y)); break
        else:
            groups.append([(x, y)])
    for i, g in enumerate(groups):
        P = np.array(g)
        fw = view_dir(); side = np.array([fw[1], -fw[0]])
        s = P @ side; c = P.mean(0)
        L = max(1400.0, np.ptp(s) + 900)
        yaw = math.degrees(math.atan2(side[1], side[0]))
        cxy = (c[0] + 250 * fw[0], c[1] + 250 * fw[1])
        if any(math.hypot(cxy[0] - p[0], cxy[1] - p[1]) < p[2] + L / 2 + 450 for p in PODS) or \
                any(math.hypot(cxy[0] - x, cxy[1] - y) < L / 2 + 450 for x, y, _ in COLUMNS):
            continue                                                   # would cut into a pod or a column: leave it out
        name = f"Desk {i + 1}"
        top = S.bx(-L / 2, L / 2, -400, 400, DESK_Z - 25, DESK_Z)
        parts = [("top", top, "desk_top")]
        for lx in (-L / 2 + 80, L / 2 - 80):
            parts.append(("leg", S.bx(lx - 30, lx + 30, -350, 350, 0, DESK_Z - 25), "leg_green"))
        m.extend(name, parts, x=c[0] + 250 * fw[0], y=c[1] + 250 * fw[1], yaw_deg=yaw)
        m.evidence(name, "guessed", f"implied by {len(g)} monitor(s) standing on it; its top is hidden; 800 mm deep, 740 mm high typical", 500)
        for j, (mx, my) in enumerate(g):                               # a chair at each implied place, on the camera side
            cx_, cy_ = mx - 750 * fw[0], my - 750 * fw[1]
            if any(math.hypot(cx_ - q.shape.BoundingBox().center.x, cy_ - q.shape.BoundingBox().center.y) < 600
                   for q in m.parts if q.label.startswith("Chair") and q.label.endswith("| hub")):
                continue
            cname = f"Chair {name.split()[1]}{chr(97 + j)}"
            m.extend(cname, O.office_chair(back_h=460, back_w=470), x=cx_, y=cy_, yaw_deg=math.degrees(math.atan2(fw[1], fw[0])) + 90)
            m.evidence(cname, "guessed", "implied by the monitor in front of it (its own outline was not found)", 400)
    return n


def lights(m, yw):
    """Pendants: all hang at one height, guessed 3.0 m to the light's underside (0.9 m below the beams); along x."""
    z = 3000.0
    n = 0
    for d in dedupe(dets("linear light", 0.6), 0.3):
        mk = mask_of(d)
        ys, xs = np.nonzero(mk)
        try:
            a = CAM.ground_point(np.percentile(xs, 3), ys[xs <= np.percentile(xs, 3)].mean(), z)
            b = CAM.ground_point(np.percentile(xs, 97), ys[xs >= np.percentile(xs, 97)].mean(), z)
        except ValueError:
            continue
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if not 600 < L < 4000 or max(a[1], b[1]) > yw:
            continue
        n += 1
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m.extend(f"Pendant {n}", O.linear_pendant(L, hang=BEAM_Z - z - 45), x=(a[0] + b[0]) / 2, y=(a[1] + b[1]) / 2, z=z, yaw_deg=ang)
    for d in dedupe(dets("lamp shade", 0.5), 0.3):
        u0, v0, u1, v1 = d["box"]
        try:
            x, y = CAM.ground_point((u0 + u1) / 2, v1, z)
        except ValueError:
            continue
        dep = (np.array([x, y, z]) - CAM.pos) @ CAM.R[2]
        r = (u1 - u0) / 2 * dep / CAM.f
        n += 1
        m.extend(f"Pendant {n}", O.drum_pendant(min(max(r, 150), 400), 280, hang=BEAM_Z - z - 280), x=x, y=y, z=z)
    m.evidence("Pendant", "guessed", "along their outlines at one hanging height, guessed 3.0 m", 800)
    return n


def ducts(m, yw):
    """Round ducts along x under the joists: axis guessed 3.65 m high; each from its outline's middle row."""
    n = 0
    for d in dedupe(dets("air duct", 0.6), 0.3):
        mk = mask_of(d)
        ys, xs = np.nonzero(mk)
        if np.ptp(xs) < 2 * np.ptp(ys):
            continue
        z = 3650.0
        try:
            a = CAM.ground_point(np.percentile(xs, 2), np.median(ys[xs < np.percentile(xs, 4)]), z)
            b = CAM.ground_point(np.percentile(xs, 98), np.median(ys[xs > np.percentile(xs, 96)]), z)
        except ValueError:
            continue
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        if L < 1500 or max(a[1], b[1]) > yw:
            continue
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        dep = (np.array([mid[0], mid[1], z]) - CAM.pos) @ CAM.R[2]
        col = xs.astype(int) == int(np.median(xs))
        r = float(np.clip(np.ptp(ys[col]) / 2 * dep / CAM.f if col.any() else 200, 120, 320))
        n += 1
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        m.extend(f"Duct {n}", O.spiral_duct(L, r), x=mid[0], y=mid[1], z=min(z, BEAM_Z - r - 5), yaw_deg=ang)
    m.evidence("Duct", "guessed", "along their outlines, axis 3.65 m high (guessed); diameter from the outline", 600)
    return n


PLANTS = [  # foliage outline (box), the pot's outline when it is seen, species
    ((4813, 1675, 6048, 3403), (5106, 2995, 5471, 3413), "monstera"),
    ((-4, 1336, 1362, 3405), (656, 3003, 915, 3421), "palm"),
    ((3308, 2002, 3597, 2749), (3347, 2551, 3473, 2764), "palm"),
    ((6547, 1978, 7002, 2537), None, "palm"),
    ((4455, 1926, 4807, 2162), None, "monstera"),
]


def _det_by_box(box, keys):
    best, bo = None, 0
    for k in keys:
        for d in RAW.get(k, []):
            b = d["box"]
            ix = max(0, min(b[2], box[2]) - max(b[0], box[0])); iy = max(0, min(b[3], box[3]) - max(b[1], box[1]))
            o = ix * iy / max(1, (box[2] - box[0]) * (box[3] - box[1]))
            if o > bo:
                best, bo = d, o
    return best


def plants(m, yw):
    """Planters and plants. A pot that is seen is turned from its outline where it stands on the floor; a pot that is
    hidden stands in the centre of the pod below the plant (where the one pot that is seen stands), or else 1.5 m
    in front of the back wall (guessed). The plant is a Monstera (split leaves on stalks) or a palm (fronds of narrow
    leaflets), as the photo shows, as tall and as wide as its outline at the pot's depth."""
    fw = view_dir()
    n = 0
    for fbox, pbox, kind in PLANTS:
        how = []
        if pbox is not None:
            d = _det_by_box(pbox, ("plant pot", "planter"))
            s, info = lathe_standing(CAM, mask_of(d), 0.0)
            x, y = info["axis"]; pot_r, pot_h = info["r_max"], info["height"]
            pot = [("pot", s.intersect(S.bx(x - 2000, x + 2000, y - 2000, y + 2000, 0.5, 5000)).translate((-x, -y, 0)), "pot_terracotta"),
                   ("soil", S.cyl(pot_r * 0.85, 8, at=(0, 0, pot_h - 30)), "soil")]
            how.append(f"pot turned from its outline (r {pot_r:.0f}, h {pot_h:.0f} mm)")
        else:
            uc = (fbox[0] + fbox[2]) / 2
            cand = [p for p in PODS if fbox[0] - 150 < CAM.project(np.array([p[0], p[1], DESK_Z]))[0] < fbox[2] + 150
                    and CAM.project(np.array([p[0], p[1], DESK_Z]))[1] > fbox[3] - 300]
            if cand:
                x, y = cand[0][0], cand[0][1]
                how.append("pot hidden: a planter in the centre of the pod below the plant (guessed)")
            else:
                P = CAM.plane_point(uc, fbox[3], (0, yw - 1500, 0), (0, 1, 0))
                x, y = P[0], P[1]
                how.append("pot hidden: 1.5 m in front of the back wall (guessed)")
            pot_r, pot_h = 300.0, 600.0
            pot = O.planter(pot_r, pot_h)
        dep = (np.array([x, y, pot_h]) - CAM.pos) @ CAM.R[2]
        top = CAM.plane_point((fbox[0] + fbox[2]) / 2, fbox[1], (x, y, 0), fw)[2]
        spread = float(np.clip((fbox[2] - fbox[0]) * dep / CAM.f, 600, 2600))
        height = float(max(top, pot_h + 300))
        n += 1
        name = f"Plant {n}"
        body = O.monstera(height, spread, pot_h, n=20, seed=n) if kind == "monstera" else \
            O.palm(height, spread, pot_h, n=13, seed=n)
        m.extend(name, pot + body, x=x, y=y)
        m.evidence(name, "estimated" if pbox is None else "measured",
                   "; ".join(how) + f"; a {kind} {height:.0f} mm tall and {spread:.0f} mm across, from its outline at the pot's depth "
                   "(the leaves themselves are modelled, not traced)", 150 if pbox else 500)
    return n


def whiteboard(m, yw):
    for d in dets("whiteboard", 0.85):
        u0, v0, u1, v1 = d["box"]
        z0 = 850.0                                                  # board bottom: typical 850
        x, y = CAM.ground_point((u0 + u1) / 2, v1, z0)
        dep = (np.array([x, y, z0]) - CAM.pos) @ CAM.R[2]
        w = (u1 - u0) * dep / CAM.f; h = (v1 - v0) * dep / CAM.f
        yaw = 0.0
        m.extend("Whiteboard", O.mobile_whiteboard(w, h, z0), x=x, y=min(y, yw - 400), yaw_deg=yaw)
        m.evidence("Whiteboard", "estimated", f"its outline with the board's bottom at a typical 850 mm: {w:.0f} x {h:.0f} mm", 300)
        return


def build():
    materials()
    m = Model("Open office")
    columns(m)
    yw = room(m)
    windows(m, yw)
    pods(m)
    print("pods", len(PODS), [tuple(round(v) for v in p) for p in PODS])
    print("chairs", chairs(m), "monitors", monitors(m), "lights", lights(m, yw), "ducts", ducts(m, yw), "plants", plants(m, yw))
    whiteboard(m, yw)
    return m


DRAWINGS = {"Pod desk 1": ("OO-001", None), "Chair 1": ("OO-002", None), "Monitor 1": ("OO-003", None)}


def outputs(m, out):
    from cadanything.check import check
    from cadanything.mesh import export
    from cadanything.drawing import draw
    out.mkdir(exist_ok=True)
    (out / "evidence.md").write_text(m.evidence_markdown(), encoding="utf-8")
    allow = [(f"Plant {i}", f"Pod desk {j}") for i in range(1, 10) for j in range(1, 6)]    # leaves resting on a desk top
    # the room shell, the floor boards and the ceiling are laid edge to edge by construction: left out of the sampling (it would take
    # tens of millions of samples); things stand on the floor plane z = 0
    rep = check(m, skip=r"^(Pendant|Duct|Ceiling|Window|Floor|Room)", wall_mounted=r"^(Column)", allow=allow)
    (out / "check.txt").write_text(rep["text"] + "\n", encoding="utf-8")
    print(rep["text"][:3000])
    export(m, out / "open-office.glb"); export(m, out / "open-office.step")
    d = out / "drawings"; d.mkdir(exist_ok=True)
    for obj, (num, cfg) in DRAWINGS.items():
        if obj in m.local:
            for ext in ("pdf", "png"):
                draw(m.object_model(obj), d / f"{num}_{obj.lower().replace(' ', '-')}.{ext}", title=obj, number=num, cfg=cfg)


if __name__ == "__main__":
    import time
    t = time.time()
    m = build()
    print(f"{len(m.parts)} parts, {len(m.objects())} objects in {time.time() - t:.1f} s")
    if "--quick" not in sys.argv:
        outputs(m, HERE / "out")
    print(f"done in {time.time() - t:.0f} s")
