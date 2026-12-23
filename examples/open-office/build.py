"""Open office: the CAD model, built from measurements.json (made by measure.py), the SAM 3 outlines and the
parametric pieces of cadanything.library.office and .plants.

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
DATE = "2026-12-23"                      # title-block date of the drawings (SOURCE_DATE_EPOCH wins when set)
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
from cadanything import shapes as S                                         # noqa: E402
from cadanything.fit import fit_pose, iou_at, mesh_of, silhouette, caster_points, base_centre, fit_star  # noqa: E402
from cadanything.library import office as O, plants as PL                  # noqa: E402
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
    define("window_frame", "metal", (58, 70, 68), rough=0.5)              # the steel frames' grey green
    define("reveal_stone", "plaster", col((1720, 1700, 1780, 1950)), rough=0.85)    # the stone reveals beside the windows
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
    boards = O.random_boards(FLOOR_X, 600, yw, BOARD_W, lengths=(2100, 4200), seed=7)
    for lb, s, mat in boards:
        m.add(f"Floor | {lb}", s, mat)
    n = len(boards)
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
        rv = [("reveal", S.bx(-w / 2 - 2, w / 2 + 2, 0, 250, -2, 2), "reveal_stone"),
              ("reveal", S.bx(-w / 2 - 2, w / 2 + 2, 0, 250, z1 - z0 - 2, z1 - z0 + 2), "reveal_stone"),
              ("reveal", S.bx(-w / 2 - 2, -w / 2 + 2, 0, 250, 0, z1 - z0), "reveal_stone"),
              ("reveal", S.bx(w / 2 - 2, w / 2 + 2, 0, 250, 0, z1 - z0), "reveal_stone")]
        m.extend(f"Window {i + 1}", O.steel_window(w, z1 - z0, bars_v=1, bars_h=4) + rv, x=x, y=yw - 1, z=z0)
        m.evidence(f"Window {i + 1}", "estimated" if how == "measured" else "guessed",
                   "width and head from its outline on the back wall; sill typical 900 mm" if how == "measured" else
                   f"repeats the seen windows ({w_med:.0f} mm wide, every {step:.0f} mm) where the wall continues", 300)


# ---------------------------------------------------------------------------------------------- furniture
PODS = []             # (cx, cy, r_out, r_in)
LOOSE = []            # monitors on desks that are not seen: (x, y)
MON_XY = []           # monitors placed: (x, y)
IOU = {}              # object -> (overlap with its outline at the first guess, after fitting)


def pods(m):
    """Round pod desks: the front edge of each desk top (its 25 mm edge band's lower edge, at 715 mm; the desk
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
                P.append(CAM.ground_point(u, col.max(), DESK_Z - 25))   # the outline's lower edge is the bottom of the 25 mm edge band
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


CHAIR_ROWS = []        # the per-chair table for the README
# Solid silhouettes (cadanything.fit, fill="union"). The first round filled the model's triangles even-odd, so
# overlapping front and back faces cancelled and about 14k of 31k chair pixels were missing: its overlaps were
# measured against holed silhouettes. With solid ones a free search finds wrong minima (a chair 5 to 9 m away), so
# every search is held near the chair's own estimate (SEARCH) and a fit that puts a chair into a column or under
# a desk top's ring is refused.
FILL = "union"
SEARCH = {"base": (150, 30), "other": (400, 60)}   # (mm around the estimate, deg around the turn)


def _size_ok(VF, mk, x, y, yaw):
    """The whole projected chair against its outline: hidden parts may make the outline narrower than the model, never
    wider, and the top of the outline is the top of the backrest (no desk hides a chair from above). Without this, a
    chair placed far too near scores well because most of it falls on the desk tops that are ignored as occluders."""
    k = 1 / 5
    s = silhouette(VF[0], VF[1], CAM, x, y, 0.0, yaw, (int(H * k) + 1, int(W * k) + 1), k, fill=FILL)
    if not s.any():
        return False
    sy, sx = np.nonzero(s)
    my, mx = np.nonzero(mk)
    w_m, w_o = (sx.max() - sx.min()) / k, mx.max() - mx.min()
    h_o = my.max() - my.min()
    return 0.75 * w_o <= w_m <= 2.6 * w_o + 60 and abs(sy.min() / k - my.min()) < 0.2 * h_o + 25


def _plausible(x, y, yaw):
    """A chair's base centre may not stand in a column, and its backrest (local y 262-300 mm, |x| < 274 mm) may not
    stand inside a desk top's ring."""
    if any(math.hypot(x - cx, y - cy) < 330 for cx, cy, *_ in COLUMNS):
        return False
    a = math.radians(yaw)
    for p in PODS:
        for sx in (-1, 0, 1):
            px, py = x + sx * 274 * math.cos(a) - 280 * math.sin(a), y + sx * 274 * math.sin(a) + 280 * math.cos(a)
            if p[3] + 40 < math.hypot(px - p[0], py - p[1]) < p[2] - 40:
                return False
    return True


def _union(keys, min_score=0.4, scale=1.0):
    u = np.zeros((H, W), bool)
    for k in keys:
        for d in RAW.get(k, []):
            if d["score"] >= min_score:
                u |= mask_of(d)
    return u


def as_shape_(s):
    from cadanything.model import as_shape
    return as_shape(s)


def chairs(m):
    """Every chair: its base centre from the casters it shows (each caster's floor point, a circle of the caster
    radius through them); its turn tried from eight starts; then place and turn refined by projecting the chair model
    with the solved camera and maximising its overlap with the SAM 3 outline. Pixels where an outlined desk, monitor,
    plant, column or another chair stands in front are not counted against the model (a chair partly hidden is fitted
    on its visible part). The backrest is kept clear of the desk tops."""
    fw = view_dir()
    fw3 = np.array([fw[0], fw[1], 0.0])
    # what can stand in front of a chair: every outlined thing whose own lowest row is lower in the picture (nearer on
    # the floor) than the chair's lowest row
    occl = []
    for k in ("computer monitor", "table top", "desk", "wooden column", "potted plant", "plant", "person", "table leg",
              "office chair", "planter", "plant pot"):
        for d in RAW.get(k, []):
            if d["score"] >= 0.4:
                occl.append((d["box"][3], d))
    cands = dedupe(dets("office chair", 0.4), 0.45)
    chair_masks = [mask_of(d) for d in cands]
    parts = O.office_chair(back_h=490, back_w=520, seat_d=450, tilt_deg=6, back_gap=30)
    VF = mesh_of(parts)
    n = 0
    placed = []
    for d, mk in zip(cands, chair_masks):
        ys, xs = np.nonzero(mk)
        if ys.max() > H - 30 and ys.min() > H * 0.55:
            continue
        pts = caster_points(mk)
        try:
            if pts:
                c, how = base_centre(pts, CAM, fw)
            else:
                ub = float(np.median(xs[ys > ys.max() - 6]))
                c = np.array(CAM.ground_point(ub, ys.max(), 0.0)) + fw[:2] * 320; how = "no caster seen: lowest point"
        except ValueError:
            continue
        star_turn, star_rms, top_err = None, None, None
        if len(pts) >= 3:                                   # the five-star base fitted to the casters it shows
            c2, star_turn, rms = fit_star(pts, CAM, c)
            if rms < 45 and math.hypot(*(c2 - c)) < 700:
                c = c2; star_rms = rms; how = f"five-star base fitted to {len(pts)} casters (rms {rms:.0f} px)"
            else:
                star_turn = None
        x, y = float(c[0]), float(c[1])
        if any(math.hypot(x - a, y - b) < 450 for a, b in placed):
            continue
        ign = np.zeros((H, W), bool)
        for vb_, d_ in occl:
            if vb_ > ys.max() + 15 and d_ is not d:
                ign |= mask_of(d_)
        p = nearest_pod(x, y)
        # turn from the backrest: its top edge (the outline's top band, ends back-projected onto the 990 mm plane of the
        # backrest tops) is the backrest's width axis; the chair faces its desk (the photo shows the chairs' backs)
        band = ys < ys.min() + max(6, 0.05 * (ys.max() - ys.min()))
        bx, by = xs[band], ys[band]
        A = CAM.ground_point(float(bx.min()), float(by[bx == bx.min()].mean()), 990.0)
        Bp = CAM.ground_point(float(bx.max()), float(by[bx == bx.max()].mean()), 990.0)
        back_w = math.hypot(Bp[0] - A[0], Bp[1] - A[1])
        psi = math.degrees(math.atan2(Bp[1] - A[1], Bp[0] - A[0]))
        front = np.array([math.sin(math.radians(psi)), -math.cos(math.radians(psi))])
        want = (np.array([p[0] - x, p[1] - y]) if p and math.hypot(x - p[0], y - p[1]) < p[2] + 1200 else fw[:2])
        if front @ want < 0:
            psi += 180
        if 250 < back_w < 700:
            yaw0 = psi
            if len(pts) < 3:                                    # place from the backrest's top centre instead
                mid = (np.array(A) + np.array(Bp)) / 2
                a_ = math.radians(psi)
                x, y = mid[0] + 300 * math.sin(a_), mid[1] - 300 * math.cos(a_)
                how += "; place from the backrest top"
            how += f"; turn from the backrest's top edge ({back_w:.0f} mm wide)"
        else:
            yaw0 = (math.degrees(math.atan2(want[1], want[0])) + 90)

        iou0 = iou_at(VF, mk, CAM, x, y, yaw0, ignore=ign, fill=FILL)
        # refinement: small moves only, the measured place and turn are the start
        want_yaw = math.degrees(math.atan2(want[1], want[0])) + 90
        if star_turn is not None:
            # the base is fixed by its casters; the seat's turn is scanned over the half circle facing the desk
            # (front and back of a chair cannot be told from its outline alone)
            # the backrest's top centre sits 300 mm behind the base centre at 1000 mm: the turn that puts it on the top of
            # the outline (two solutions, front and back; the chair faces its desk)
            topband = ys < ys.min() + max(6, 0.03 * (ys.max() - ys.min()))
            ut, vt = float(np.median(xs[topband])), float(ys.min())
            errs = []
            for a_ in np.arange(0, 360, 1.0):
                ar = math.radians(a_)
                w3 = np.array([x - 305 * math.sin(ar), y + 305 * math.cos(ar), 988.0])
                uv = CAM.project(w3)
                fr = np.array([math.sin(ar), -math.cos(ar)])
                errs.append((abs(uv[0] - ut) + 0.5 * abs(uv[1] - vt) + (0 if fr @ want >= 0 else 1e5), a_))
            yaw0 = min(errs)[1]; top_err = min(errs)[0]
            how += f"; seat turned so its backrest top meets the outline's top ({min(errs)[0]:.0f} px)"
            r_, a_r = SEARCH["base"]
            x1, y1, yaw1, iou1, _ = fit_pose(parts, mk, CAM, x, y, yaw0, k=1 / 5, ignore=ign, V_F=VF,
                                             yaw_range=(yaw0 - a_r, yaw0 + a_r), xy_box=(x - r_, x + r_, y - r_, y + r_),
                                             steps=((60, 8), (20, 3), (6, 1)), fill=FILL)
            if not _plausible(x1, y1, yaw1):
                x1, y1, yaw1 = x, y, yaw0; how += "; the fit was refused (column or desk), the measured place kept"
        else:
            # no base fit: the outline's bottom may be a desk edge in front, not the floor. Candidate places: the lowest
            # point on the floor, the outline's top as the backrest top (988 mm), the backrest-edge place; each refined,
            # and the one whose whole projected chair overlaps the outline best is kept
            cands_xy = [(x, y, "as above")]
            try:
                topb = ys < ys.min() + max(4, 0.03 * (ys.max() - ys.min()))
                Tq = CAM.ground_point(float(np.median(xs[topb])), float(ys.min()), 988.0)
                ar = math.radians(yaw0)
                cands_xy.append((Tq[0] + 305 * math.sin(ar), Tq[1] - 305 * math.cos(ar), "the outline's top as the backrest top"))
            except ValueError:
                pass
            best = None
            rr, ar_ = SEARCH["other"]
            for cx_, cy_, why in cands_xy:
                r_ = fit_pose(parts, mk, CAM, cx_, cy_, yaw0, k=1 / 5, ignore=ign, V_F=VF, yaw_range=(yaw0 - ar_, yaw0 + ar_),
                              xy_box=(cx_ - rr, cx_ + rr, cy_ - rr, cy_ + rr), steps=((100, 12), (30, 4), (8, 1)), fill=FILL)
                if not _plausible(r_[0], r_[1], r_[2]):
                    r_ = (cx_, cy_, yaw0, iou_at(VF, mk, CAM, cx_, cy_, yaw0, ignore=ign, fill=FILL), None)
                if not _size_ok(VF, mk, r_[0], r_[1], r_[2]):
                    continue                                   # the wrong size in the picture: the wrong depth
                if best is None or r_[3] > best[0][3]:
                    best = (r_, why)
            if best is None:
                best = ((x, y, yaw0, iou0, None), "as above")
                how += "; no candidate had the outline's size, the first estimate kept"
            (x1, y1, yaw1, iou1, _), why = best
            if why != "as above":
                how += f"; place from {why} (it fits the outline better)"
        # keep the backrest clear of a desk top: its plan corners outside the ring
        for p in PODS:                                        # every pod, not only the nearest
            a = math.radians(yaw1)
            # the backrest's footprint at desk-top height (715-740 mm): local y 265-292 with the 6 deg tilt
            corners = [(sx * 274, sy) for sx in (-1, -0.5, 0, 0.5, 1) for sy in (262, 300)]
            moved = 0.0
            for _ in range(60):
                wc = [(x1 + cx * math.cos(a) - cy * math.sin(a), y1 + cx * math.sin(a) + cy * math.cos(a)) for cx, cy in corners]
                if not any(p[3] - 10 < math.hypot(px - p[0], py - p[1]) < p[2] + 6 for px, py in wc):
                    break
                r0 = math.hypot(x1 - p[0], y1 - p[1])
                x1, y1 = p[0] + (x1 - p[0]) * (r0 + 10) / r0, p[1] + (y1 - p[1]) * (r0 + 10) / r0
                moved += 10
            if moved:
                how += f"; moved {moved:.0f} mm out so the backrest clears the desk top"
        if star_turn is not None:                            # the base keeps the turn its casters show
            parts_i = O.office_chair(back_h=490, back_w=520, seat_d=450, tilt_deg=6, back_gap=30, base_rot=star_turn - yaw1 - 90)
            VF_i = mesh_of(parts_i)
        else:
            parts_i, VF_i = parts, VF
        if any(math.hypot(x1 - a_, y1 - b_) < 620 for a_, b_ in placed):
            continue                                       # the same chair seen twice, or two outlines of one chair
        # size within the measured spread of the backrest tops (991 +/- 26 mm): the scale that fits the outline best
        best_s, best_iou = 1.0, iou_at(VF_i, mk, CAM, x1, y1, yaw1, ignore=ign, fill=FILL)
        for s_ in (0.974, 0.987, 1.013, 1.026):
            sc_ = iou_at((VF_i[0] * s_, VF_i[1]), mk, CAM, x1, y1, yaw1, ignore=ign, fill=FILL)
            if sc_ > best_iou + 0.005:
                best_s, best_iou = s_, sc_
        if best_s != 1.0:
            import cadquery as cq
            parts_i = [(lb, cq.Workplane().add(as_shape_(s__).scale(best_s)), mt) for lb, s__, mt in parts_i]
            VF_i = (VF_i[0] * best_s, VF_i[1])
            how += f"; scaled {best_s:.3f} (within the backrest tops' spread)"
        iou2 = iou_at(VF_i, mk, CAM, x1, y1, yaw1, ignore=ign, fill=FILL)
        n += 1
        name = f"Chair {n}"
        placed.append((x1, y1))
        CHAIR_ROWS.append({"id": name, "box": [int(v) for v in d["box"]], "score": d["score"], "casters": len(pts),
                           "base": (round(x), round(y)), "how": how, "place": (round(x1), round(y1)),
                           "turn": round(((yaw1 + 180) % 360) - 180, 1), "iou_before": round(float(iou0), 3),
                           "iou_after": round(float(iou2), 3), "caster_rms_px": None if star_rms is None else round(star_rms, 1),
                           "back_top_px": None if top_err is None else round(top_err, 1)})
        IOU[name] = (iou0, iou2)
        m.extend(name, parts_i, x=x1, y=y1, yaw_deg=yaw1)
        m.evidence(name, "measured", f"base centre {how}; place and turn fitted to its SAM 3 outline (overlap "
                   f"{100 * iou0:.0f} % -> {100 * iou2:.0f} %, the visible part); backrest top 990 mm (ten chairs, one model)", 80)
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
        if any(math.hypot(x - a_, y - b_) < 560 for a_, b_ in MON_XY):
            continue                                                   # two outlines of one monitor, or no room for it
        MON_XY.append((x, y))
        depth = (np.array([x, y, DESK_Z]) - CAM.pos) @ CAM.R[2]
        w = (u_r - u_l) * depth / CAM.f
        hgt = (vb - vt) * depth / CAM.f
        w = float(np.clip(w, 480, 640)); hgt = float(np.clip(hgt, 280, 380))
        yaw = math.degrees(a) - 90 + 180                               # screen (-y) outward, toward the chairs
        n += 1
        m.extend(f"Monitor {n}", O.monitor(w, hgt) + [("webcam", S.bx(-50, 50, -10, 22, 105 + hgt, 105 + hgt + 30), "black_plastic")],
                 x=x, y=y, z=DESK_Z, yaw_deg=yaw)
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
            m.extend(cname, O.office_chair(back_h=490, back_w=520, seat_d=450, tilt_deg=6, back_gap=30), x=cx_, y=cy_, yaw_deg=math.degrees(math.atan2(fw[1], fw[0])) + 90)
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
    ((4455, 1926, 4807, 2162), None, "strelitzia"),
    ((1100, 1880, 1650, 2200), None, "monstera"),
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
            pot = PL.planter(pot_r, pot_h)
        dep = (np.array([x, y, pot_h]) - CAM.pos) @ CAM.R[2]
        top = CAM.plane_point((fbox[0] + fbox[2]) / 2, fbox[1], (x, y, 0), fw)[2]
        spread = float(np.clip((fbox[2] - fbox[0]) * dep / CAM.f, 600, 2600))
        height = float(max(top, pot_h + 300))
        n += 1
        name = f"Plant {n}"
        if kind == "monstera":
            body = PL.monstera(height, spread, pot_h, n=20, seed=n)
        elif kind == "strelitzia":
            body = PL.monstera(height, spread, pot_h, n=12, seed=n, split=False)
        else:
            body = PL.palm(height, spread, pot_h, n=13, seed=n)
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


EXTRAS_MARKS = {
    "exit_sign": (4153, 1389, 4243, 1474),                       # the green running-man sign (box of its outline)
    "red_riser": [(130, 1310), (130, 2000)],                     # the red sprinkler riser at the left edge (top, bottom)
    # white sprinkler pipes under the joists (two points on each, read on the ruler crops)
    "sprinkler_runs": [[(2400, 280), (3070, 385)], [(3300, 60), (4500, 330)], [(4750, 300), (5620, 560)]],
    # wire cable trays below the ducts
    "cable_trays": [[(4800, 1300), (7000, 1110)], [(2150, 1110), (2400, 1135)]],
    "whiteboard_right": (6406, 2051, 6837, 2231),
}


def extras(m, yw):
    """Services and small things the photo shows (EXTRAS_MARKS): the exit sign, the red sprinkler riser, the white
    sprinkler pipes with heads, the wire cable trays, the second whiteboard, hangers of the ducts."""
    fw = view_dir()
    # exit sign: a typical 300 x 150 mm escape sign; its width in the photo gives its depth
    u0, v0, u1, v1 = EXTRAS_MARKS["exit_sign"]
    dep = CAM.f * 300 / (u1 - u0)
    P = CAM.pos + CAM.ray((u0 + u1) / 2, (v0 + v1) / 2) * dep / (CAM.ray((u0 + u1) / 2, (v0 + v1) / 2) @ CAM.R[2])
    yaw = math.degrees(math.atan2(fw[1], fw[0])) + 90
    sign = [("panel", S.bx(-150, 150, -20, 20, -75, 75), define("exit_green", "plastic", (0, 150, 110), rough=0.4)),
            ("pictogram", S.bx(-110, 110, -21, -20, -45, 45), define("exit_white", "emit", (245, 255, 250), strength=2.0))]
    for sx in (-100, 100):
        sign.append(("rod", S.cyl(4, BEAM_Z - P[2] - 75, at=(sx, 0, 75)), "steel"))
    m.extend("Exit sign", sign, x=P[0], y=P[1], z=P[2], yaw_deg=yaw)
    m.evidence("Exit sign", "typical", f"its outline at the depth where a typical 300 mm escape sign fits ({dep:.0f} mm); "
               "the pictogram is a plain light panel (no text)", 800)
    # red riser: on the left wall, from the floor to the beams
    (ut, vt), (ub, vb) = EXTRAS_MARKS["red_riser"]
    x0 = FLOOR_X[0] + 60
    a = CAM.plane_point(ut, vt, (x0, 0, 0), (1, 0, 0)); b = CAM.plane_point(ub, vb, (x0, 0, 0), (1, 0, 0))
    yr = (a[1] + b[1]) / 2
    m.add("Sprinkler riser | pipe", S.cyl(40, BEAM_Z, at=(x0, yr, 0)), define("riser_red", "plastic", (190, 30, 28), rough=0.35))
    m.evidence("Sprinkler riser", "guessed", "seen at the photo's left edge; stood on the (guessed) left wall", 1500)
    # sprinkler pipes: under the joists, along x
    z = BEAM_Z + 300
    for i, run in enumerate(EXTRAS_MARKS["sprinkler_runs"]):
        A = CAM.ground_point(*run[0], z); Bq = CAM.ground_point(*run[1], z)
        yy = (A[1] + Bq[1]) / 2
        xa, xb = FLOOR_X[0], ROOM_X1 - 500
        name = f"Sprinkler pipe {i + 1}"
        m.add(f"{name} | pipe", S.tube([(xa, yy, z), (xb, yy, z)], 25), define("sprinkler_white", "plastic", (232, 232, 230), rough=0.4))
        for x in np.arange(xa + 1500, xb, 3000):
            m.add(f"{name} | head", S.cyl(30, 40, at=(x, yy, z - 65)), "steel")
            m.add(f"{name} | drop", S.cyl(8, 40, at=(x, yy, z - 25)), "sprinkler_white")
        for x in np.arange(xa + 800, xb, 2400):
            m.add(f"{name} | hanger", S.bx(x - 3, x + 3, yy - 3, yy + 3, z + 25, BEAM_Z + 330), "steel")
        m.evidence(name, "measured", "its line read on the photo, at a guessed height under the joists (3.9 + 0.3 m); "
                   "heads every 3 m typical", 300)
    # cable trays: wire mesh trays 300 wide along x, 3.3 m high (guessed)
    z = 3300.0
    for i, run in enumerate(EXTRAS_MARKS["cable_trays"]):
        A = CAM.ground_point(*run[0], z); Bq = CAM.ground_point(*run[1], z)
        yy = (A[1] + Bq[1]) / 2
        xa, xb = min(A[0], Bq[0]) - 2000, max(A[0], Bq[0]) + 2000
        name = f"Cable tray {i + 1}"
        tray = S.bx(xa, xb, yy - 150, yy + 150, z, z + 4)
        for sy in (-150, 146):
            tray = tray.union(S.bx(xa, xb, yy + sy, yy + sy + 4, z, z + 60))
        m.add(f"{name} | tray", tray, "steel")
        for x in np.arange(xa + 300, xb, 1500):
            m.add(f"{name} | hanger", S.bx(x - 4, x + 4, yy - 4, yy + 4, z + 4, BEAM_Z), "steel")
        m.evidence(name, "estimated", "its line read on the photo at a guessed height of 3.3 m; 300 x 60 mm wire tray typical", 400)
    # the second whiteboard
    u0, v0, u1, v1 = EXTRAS_MARKS["whiteboard_right"]
    z0 = 850.0
    x, y = CAM.ground_point((u0 + u1) / 2, v1, z0)
    dep = (np.array([x, y, z0]) - CAM.pos) @ CAM.R[2]
    w = (u1 - u0) * dep / CAM.f; h = (v1 - v0) * dep / CAM.f
    m.extend("Whiteboard 2", O.mobile_whiteboard(w, h, z0), x=x, y=min(y, yw - 400))
    m.evidence("Whiteboard 2", "estimated", f"its outline with the board's bottom at a typical 850 mm: {w:.0f} x {h:.0f} mm", 400)
    # duct hangers: straps every 1.5 m from each duct to the joists
    for p in [q for q in m.parts if q.label.endswith("| duct")]:
        bb = p.shape.BoundingBox()
        n_ = p.object
        for x in np.arange(bb.xmin + 500, bb.xmax - 200, 1500):
            m.add(f"{n_} | hanger", S.bx(x - 15, x + 15, bb.center.y - 2, bb.center.y + 2, bb.zmax, BEAM_Z + 330), "steel")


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
    extras(m, yw)
    return m


DRAWINGS = {"Pod desk 1": ("OO-001", None), "Chair 1": ("OO-002", None), "Monitor 1": ("OO-003", None)}


GROUPS = {"Chair": [("base", ("base leg", "hub", "caster")), ("gas lift", ("gas lift",)), ("seat", ("seat shell", "seat cushion")),
                    ("backrest", ("back frame", "back mesh", "back support")), ("armrest", ("arm post", "arm pad"))],
          "Monitor": [("panel", ("panel", "screen", "back housing", "webcam")), ("stand", ("neck", "foot"))],
          "Pod desk": [("top", ("top",)), ("legs with feet", ("leg", "leg foot"))]}


def drawing_model(dm, obj):
    """The object with its parts gathered into a few assemblies (base, seat, backrest...), so that the drawing's
    running dimensions and balloons stay few and apart."""
    import cadquery as cq
    from cadanything.model import Model, Part
    key = next((k for k in GROUPS if obj.startswith(k)), None)
    if key is None:
        return dm
    out_m = Model(dm.name, sources=dm.sources, scale=dm.scale)
    for gname, labels in GROUPS[key]:
        ps = [p for p in dm.parts if p.label.split(" | ")[-1] in labels]
        if ps:
            out_m.parts.append(Part(f"{obj} | {gname}", cq.Compound.makeCompound([p.shape for p in ps]), ps[0].material))
    out_m.object_evidence = dm.object_evidence
    return out_m


def outputs(m, out):
    from cadanything.check import check
    from cadanything.mesh import export
    from cadanything.drawing import draw
    out.mkdir(exist_ok=True)
    (out / "evidence.md").write_text(m.evidence_markdown(), encoding="utf-8")
    (out / "chairs.json").write_text(json.dumps(CHAIR_ROWS, indent=1), encoding="utf-8")
    allow = [(f"Plant {i}", f"Pod desk {j}") for i in range(1, 10) for j in range(1, 6)]    # leaves resting on a desk top
    # the room shell, the floor boards and the ceiling are laid edge to edge by construction: left out of the sampling (it would take
    # tens of millions of samples); things stand on the floor plane z = 0
    rep = check(m, skip=r"^(Pendant|Duct|Ceiling|Window|Floor|Room|Exit sign|Sprinkler pipe|Cable tray)",
                wall_mounted=r"^(Column|Sprinkler riser)", allow=allow)   # the hung services hang from the ceiling, left out
    (out / "check.txt").write_text(rep["text"] + "\n", encoding="utf-8")
    print(rep["text"][:3000])
    export(m, out / "open-office.glb"); export(m, out / "open-office.step")
    d = out / "drawings"; d.mkdir(exist_ok=True)
    for obj, (num, cfg) in DRAWINGS.items():
        if obj in m.local:
            dm = drawing_model(m.object_model(obj), obj)
            for ext in ("pdf", "png"):
                draw(dm, d / f"{num}_{obj.lower().replace(' ', '-')}.{ext}", title=obj, number=num, cfg=cfg, date=DATE)


if __name__ == "__main__":
    import time
    t = time.time()
    m = build()
    print(f"{len(m.parts)} parts, {len(m.objects())} objects in {time.time() - t:.1f} s")
    if "--quick" not in sys.argv:
        outputs(m, HERE / "out")
    print(f"done in {time.time() - t:.0f} s")
