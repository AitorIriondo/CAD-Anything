"""Tiny house: the CAD model, from measurements.json (made by measure.py from the video) and library.interior.

    python examples/tiny-house/build.py          # -> out/ : STEP, GLB, evidence.md, check.txt, drawings

Coordinates (mm): x along the house from the entrance end toward the kitchen end, y across from the right wall to
the shelf wall, z up from the floor. Places and sizes come from the 3D points of each object (measured), unless the
evidence says typical (a standard size) or guessed (not seen well enough).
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
sys.path.insert(0, str(HERE))
from cadanything import shapes as S                                   # noqa: E402
from cadanything.camera import Camera                                 # noqa: E402
from cadanything.colour import Palette                                # noqa: E402
from cadanything.library import interior as I, plants as PL           # noqa: E402
from cadanything.materials import define                              # noqa: E402
from cadanything.model import Model, place                            # noqa: E402

MEAS = json.loads((HERE / "measurements.json").read_text(encoding="utf-8"))
OBJ = MEAS["objects"]
W_IN = MEAS["width"]                      # interior width, right wall (y = 0) to shelf wall
L_END = 3790.0                            # the kitchen end wall's inner face (points on the end wall: median x 3783 at 28.5 mm/unit)
EAVE, RIDGE = 2300.0, 3200.0              # wall top (top of the wall cabinets' points) and ridge (above the gable window's top)
H_TOP = MEAS["counter_height"]           # counter and dining top, measured on their 3D points
FRAMES = HERE.parents[1] / "work" / "tiny-house" / "frames"


def cam_of(frame):
    c = next(c for c in MEAS["cameras"] if c["frame"] == frame)
    w, h = MEAS["frame_size"]
    return Camera(np.array(c["pos"]), np.array(c["R"]), MEAS["f_px"], w, h, MEAS["cx"], MEAS["cy"])


TALL_X, TALL_W = 2450, 600                  # the tall white unit on the right side: centre x and width, mm
LAMP_SPREAD, LAMP_LEG_R, LAMP_CLEAR = 330, 11, 20   # floor lamp: leg spread and radius; its clearance to the tall unit


def box(lab, k=0):
    o = OBJ[lab][k]
    return np.array(o["lo"]), np.array(o["hi"])


PAL = None


def palette():
    """Colours from frame 129 with the light's cast removed: the white plates and the white column are the grey
    references (their colour in the frame is the light's colour)."""
    global PAL
    from cadanything.sfm import sam3_masks
    img = cv2.cvtColor(cv2.imread(str(FRAMES / "f0129.jpg")), cv2.COLOR_BGR2RGB)
    M = sam3_masks(HERE / "data" / "sam3_f0129.json", (720, 1280))
    neutral = []
    for sc, m, b in M.get("plate", []):
        if sc > 0.7:
            x0, y0, x1, y1 = [int(v) for v in b]
            cx_, cy_ = (x0 + x1) // 2, (y0 + y1) // 2
            neutral.append((cx_ - 6, cy_ - 4, cx_ + 6, cy_ + 4))
    PAL = Palette(img, neutral[:4])
    # exposure: the plates, white china, as a whole (their median between shadow and highlight) are about 228
    from cadanything.colour import to_linear
    pm = max(M["plate"], key=lambda t_: t_[1].sum() * t_[0])[1]
    v = np.array(PAL.of(pm)); PAL.exposure = float(to_linear(np.array([228.0]))[0] / to_linear(v).mean())
    col = {}
    for lab in ("dining table", "chair", "kitchen cabinet", "wall", "floor", "placemat", "plate", "wine glass", "vase", "plant",
                "towel", "shelf", "candle", "bowl", "window", "picture frame", "kitchen counter"):
        best = max(M.get(lab, []), key=lambda t: t[1].sum() * t[0], default=None)
        if best is not None:
            col[lab] = PAL.of(best[1])
    return col


def materials(col):
    g = lambda k, d: col.get(k, d)
    define("pine_wall", "wood", g("wall", (205, 160, 110)), rgb2=tuple(int(c * 0.82) for c in g("wall", (205, 160, 110))), rough=0.6,
           scale_mm=300, grain_dir="x", ring_scale=3.0, distortion=4.0, board_var=0.10)
    define("pine_ceiling", "wood", g("wall", (205, 160, 110)), rgb2=tuple(int(c * 0.8) for c in g("wall", (205, 160, 110))), rough=0.6,
           scale_mm=300, grain_dir="x", ring_scale=3.0, distortion=4.0, board_var=0.12)
    define("oak_floor", "wood", g("floor", (170, 120, 80)), rgb2=tuple(int(c * 0.78) for c in g("floor", (170, 120, 80))), rough=0.45,
           scale_mm=500, grain_dir="x", board_var=0.12, coat=0.08)
    define("worktop", "wood", g("dining table", (215, 170, 115)), rgb2=tuple(int(c * 0.85) for c in g("dining table", (215, 170, 115))),
           rough=0.4, scale_mm=250, grain_dir="x", coat=0.1)
    define("sage", "plastic", g("kitchen cabinet", (150, 165, 145)), rough=0.55)
    define("carcass", "plastic", g("kitchen cabinet", (150, 165, 145)), rough=0.55)   # the visible ends match the doors
    define("plinth", "plastic", (60, 62, 60), rough=0.6)
    define("chair_wood", "wood", g("chair", (190, 140, 80)), rgb2=tuple(int(c * 0.8) for c in g("chair", (190, 140, 80))), rough=0.45,
           scale_mm=120, grain_dir="z", coat=0.1)
    define("black_frame", "metal", (28, 28, 30), rough=0.45)
    define("glass", "glass", (235, 240, 242), rough=0.0)
    define("ceramic_white", "ceramic", (238, 236, 232), rough=0.12)
    define("amber_glass", "glass", (214, 140, 60), rough=0.02)
    define("woven", "rattan", g("placemat", (150, 120, 90)), rough=0.8, scale_mm=8)
    define("wax", "plastic", (245, 242, 232), rough=0.6)
    define("brass", "metal", (212, 168, 82), rough=0.25)
    define("shelf_white", "plastic", (240, 238, 234), rough=0.5)
    define("column_white", "plastic", (238, 234, 226), rough=0.5)
    define("lamp_linen", "fabric", (245, 238, 222), rough=0.9, scale_mm=2)
    define("lamp_glow", "emit", (255, 214, 160), strength=12.0)
    define("pale_wood", "wood", (220, 190, 150), rgb2=(196, 164, 124), rough=0.5, scale_mm=80, grain_dir="z")
    define("crystal", "frosted", (245, 245, 240), rough=0.1)
    define("chrome", "metal", (225, 228, 232), rough=0.08)
    define("towel_check", "fabric", g("towel", (220, 215, 205)), rough=0.9, scale_mm=3)
    define("leaf", "leaf", (62, 98, 52), rgb2=(92, 130, 70), rough=0.45)
    define("pot_white", "ceramic", (236, 232, 224), rough=0.3)
    define("terracotta", "ceramic", (190, 110, 70), rough=0.7)
    define("frame_wood", "wood", (180, 140, 95), rgb2=(150, 110, 70), rough=0.5, scale_mm=60)
    define("art", "paper", (225, 218, 200), rough=0.9)
    define("switch_black", "plastic", (24, 24, 26), rough=0.35)
    define("appliance", "plastic", (30, 30, 32), rough=0.3)
    define("beam_white", "plastic", (240, 238, 232), rough=0.6)


def shell(m):
    """Floor, four clad walls with the openings, and the gabled ceiling."""
    m.extend("Floor", I.floor_boards(L_END, W_IN, board=140, mat="oak_floor"), x=0, y=0, z=0)
    m.evidence("Floor", "measured", "plane of the points on the floor boards; board width typical (140 mm)", 15)
    # long walls: shelf wall (front toward -y) and right wall (front toward +y)
    sw = [(lb, s.cut(S.bx(2800, 3500, -40, 30, 1150, 1670)), mt) for lb, s, mt in I.plank_wall(L_END, EAVE, mat="pine_wall")]
    m.extend("Shelf wall", sw, x=0, y=W_IN + 14, z=0)           # planks y W_IN..W_IN+14, backing behind them           # with the opening of the window over the wall run
    m.extend("Right wall", I.plank_wall(L_END, EAVE, mat="pine_wall"), x=L_END, y=-14, yaw_deg=180)
    m.evidence("Shelf wall", "measured", "plane of 880 points on the planks; plank height typical (120 mm)", 15)
    m.evidence("Right wall", "measured", "plane of 320 points; interior width 2413 mm, a check on the scale (2200-2450)", 25)
    # end wall (kitchen, front toward -x) with the window over the sink; gable above it
    end = I.plank_wall(W_IN, EAVE, mat="pine_wall")
    win_y0, win_y1, win_z0, win_z1 = 650.0, 1750.0, 1060.0, 1650.0
    end = [(lb, s.cut(S.bx(W_IN - win_y1, W_IN - win_y0, -40, 30, win_z0, win_z1)), mt) for lb, s, mt in end]
    m.extend("End wall", end, x=L_END + 14, y=W_IN, yaw_deg=-90)
    m.extend("End window", I.window_frame(win_y1 - win_y0, win_z1 - win_z0, mullions=(0,)), x=L_END - 10, y=(win_y0 + win_y1) / 2,
             z=win_z0, yaw_deg=-90)
    m.evidence("End wall", "measured", "the kitchen end: points on the planks around the window (median x 3783 mm at the first scale)", 40)
    m.evidence("End window", "estimated", "its frame read in frames 96 to 160 against the counter and the wall cabinets", 60)
    # gable: triangle boards above the eave and the triangular window
    yc = W_IN / 2
    import cadquery as cq
    tri = cq.Workplane("YZ").polyline([(0, EAVE), (W_IN, EAVE), (yc, RIDGE)]).close().extrude(20).translate((L_END, 0, 0))
    gw_base, gw_z0, gw_h = 1100.0, 2750.0, 330.0
    hole = cq.Workplane("YZ").polyline([(yc - gw_base / 2, gw_z0), (yc + gw_base / 2, gw_z0), (yc, gw_z0 + gw_h)]).close().extrude(40).translate((L_END - 10, 0, 0))
    m.add("End wall | gable", tri.cut(hole), "pine_wall")
    m.extend("Gable window", I.gable_window(gw_base, gw_h), x=L_END - 10, y=yc, z=gw_z0, yaw_deg=-90)
    m.evidence("Gable window", "measured", "points on its frame at z 2750-3080 mm", 40)
    # entrance end: a wall with the door opening the camera came through (guessed)
    near = I.plank_wall(W_IN, EAVE, mat="pine_wall")
    near = [(lb, s.cut(S.bx(500, 1400, -40, 30, 0, 2050)), mt) for lb, s, mt in near]
    m.extend("Entrance wall", near, x=-14, y=0, yaw_deg=90)
    m.evidence("Entrance wall", "guessed", "behind the camera; the door opening (900 x 2050 mm) is where the camera came in", 150)
    # ceiling: boards along the ridge on two slopes, a ridge beam and white rafters
    run = yc
    rise = RIDGE - EAVE
    L_sl = math.hypot(run, rise)
    ang = math.degrees(math.atan2(rise, run))
    n = int(L_sl // 120)
    for side, sgn in (("right", 1), ("shelf", -1)):
        for k in range(n):
            s0 = k * L_sl / n
            bd = S.bx(0, L_END, s0 + 1.5, s0 + L_sl / n - 1.5, 0, 14)
            # tilt about x, then place: the board starts at the eave and climbs to the ridge
            bd = bd.rotate((0, 0, 0), (1, 0, 0), ang)
            y_e = 0 if sgn == 1 else W_IN
            bd = bd.translate((0, y_e, EAVE)) if sgn == 1 else bd.mirror("XZ").translate((0, W_IN, EAVE))
            m.add(f"Ceiling | board {side} {k}", bd, "pine_ceiling")
    m.add("Ceiling | ridge beam", S.bx(0, L_END, yc - 40, yc + 40, RIDGE - 160, RIDGE + 10), "beam_white")
    for x in (950, 1900, 2850):
        for sgn in (1, -1):
            r = S.bx(x - 30, x + 30, 420, L_sl - 40, -120, 0).rotate((0, 0, 0), (1, 0, 0), ang)   # clear of the wall cabinets
            r = r.translate((0, 0, EAVE)) if sgn == 1 else r.mirror("XZ").translate((0, W_IN, EAVE))
            m.add(f"Ceiling | rafter {x} {sgn}", r, "beam_white")
    m.evidence("Ceiling", "estimated", f"eave at {EAVE:.0f} mm (top of the wall cabinets' points), ridge at {RIDGE:.0f} mm above the gable "
               "window; rafters guessed", 150)


def kitchen(m):
    d = 600.0
    # leg A along the end wall, its front at x = L_END - d (the doors with the towel are measured at x 3050-3200)
    yA0, yA1 = 560.0, W_IN
    m.extend("Kitchen end run", I.kitchen_run(yA1 - yA0, depth=d, h=H_TOP, doors=4, top_mat="worktop", body_mat="carcass",
                                             door_mat="sage", plinth_mat="plinth"),
             x=L_END - d / 2, y=(yA0 + yA1) / 2, yaw_deg=-90)
    # leg B along the shelf wall, from x 2400 to the corner
    xB0, xB1 = 2400.0, L_END - d - 21                 # up to the end run's worktop overhang
    m.extend("Kitchen wall run", I.kitchen_run(xB1 - xB0, depth=d, h=H_TOP, doors=2, top_mat="worktop", body_mat="carcass",
                                              door_mat="sage", plinth_mat="plinth"),
             x=(xB0 + xB1) / 2, y=W_IN - d / 2)
    m.evidence("Kitchen end run", "measured", f"top at the measured counter height ({H_TOP:.0f} mm); front from the doors' points; "
               "depth typical (600)", 30)
    m.evidence("Kitchen wall run", "measured", "along the shelf wall from x 2400 mm (the counter's points); depth typical", 40)
    # sink and faucet under the end window (the faucet's points: x 3524-3698, y 1093-1189)
    sx, sy = L_END - 300, 1145.0
    m.extend("Sink", I.undermount_sink(w=420, d=380) + [("rim", S.rounded_box(470, 430, 4, r_v=40).cut(S.rounded_box(396, 356, 6, r_v=50, at=(0, 0, -1))), "ceramic_white")],
             x=sx, y=sy, z=H_TOP + 0.5, yaw_deg=-90)
    m.extend("Faucet", I.gooseneck_faucet(h=330, reach=210), x=L_END - 70, y=sy, z=H_TOP, yaw_deg=-90)
    m.evidence("Sink", "measured", "at the faucet's points, under the window; bowl size typical", 40)
    m.evidence("Faucet", "measured", "its points; shape typical (a tall swan neck)", 30)
    # coffee machine on the corner (points x 3429-3717, y 2105-2409, z 968-1263)
    m.add("Coffee machine | body", S.rounded_box(200, 260, 290, r_v=20, at=(3570, 2260, H_TOP)), "appliance")
    m.add("Coffee machine | jug", S.cyl(70, 130, at=(3510, 2190, H_TOP)), "glass")
    m.evidence("Coffee machine", "measured", "its 36 points: 290 mm tall", 25)
    # wall cabinets above both runs
    m.extend("Wall cabinets end", I.wall_cabinets(W_IN - 640, depth=330, h=620, doors=4, door_mat="sage"), x=L_END - 165,
             y=(640 + W_IN) / 2, z=EAVE - 620, yaw_deg=-90)
    m.extend("Wall cabinets wall", I.wall_cabinets(L_END - 330 - 2650, depth=330, h=620, doors=2, door_mat="sage"),
             x=(2650 + L_END - 330) / 2, y=W_IN - 165, z=EAVE - 620)
    m.evidence("Wall cabinets end", "estimated", "seen in frames 32-160 above the counter, up to the eave", 80)
    m.evidence("Wall cabinets wall", "estimated", "seen in frames 32-160 above the counter, up to the eave", 80)
    # window over the wall run (points x 3007-3305, z 1271-1629)
    m.extend("Side window", I.window_frame(700, 520, mullions=()), x=3150, y=W_IN - 10, z=1150)
    m.evidence("Side window", "measured", "points on its frame and glass on the shelf wall", 60)
    # towel on the end run's door
    m.add("Towel | cloth", S.bx(L_END - d - 8, L_END - d - 2, 760, 970, 560, 880), "towel_check")
    m.evidence("Towel", "measured", "its 181 points on the door", 15)
    # tall white unit on the right side
    m.add("Tall unit | body", S.rounded_box(TALL_W, 620, EAVE - 10, r_v=4, at=(TALL_X, 310, 0)), "column_white")
    m.evidence("Tall unit", "estimated", "28 points on its face (x 1920-2976, y up to 588 mm); its depth typical", 120)


def dining(m):
    lo, hi = box("dining table", 0)
    lo2, hi2 = box("dining table", 1)
    x0, x1 = min(lo[0], lo2[0]), max(hi[0], hi2[0])
    y0 = min(lo[1], lo2[1])
    m.extend("Peninsula", I.peninsula(x1 - x0, W_IN - y0, h=H_TOP, top_t=40, end_r=200, base_inset=(420, 60, 120, 0),
                                      top_mat="worktop", base_mat="sage"),
             x=(x0 + x1) / 2, y=(y0 + W_IN) / 2)
    m.evidence("Peninsula", "measured", f"top from its 443 points: {x1 - x0:.0f} x {W_IN - y0:.0f} mm at the counter height; base inset "
               "guessed", 30)
    clo, chi = box("chair", 0)
    back_h = chi[2]
    yc_ = (clo[1] + chi[1]) / 2
    ys = (yc_ - 250, yc_ + 250)                       # two chairs side by side across the chairs' points
    for k, y in enumerate(ys):
        m.extend(f"Chair {k + 1}", I.x_back_chair(seat_h=650, back_h=back_h, mat="chair_wood"), x=clo[0] + 230, y=y, yaw_deg=90)
        m.evidence(f"Chair {k + 1}", "measured", f"place from the chairs' 1458 points; back top {back_h:.0f} mm measured; seat height "
                   "typical for a counter chair (650)", 40)
    # table settings at the placemats' points
    for k, o in enumerate(OBJ["placemat"][:3]):
        cx_, cy_ = o["median"][0], o["median"][1]
        z = H_TOP
        m.extend(f"Setting {k + 1}", I.placemat(r=185, mat="woven") + [(lb, s.translate((0, 0, 4)), mt) for lb, s, mt in I.plate(d=270)] +
                 [(lb, s.translate((0, 0, 13)), mt) for lb, s, mt in I.bowl(d=160, h=60)], x=cx_, y=cy_, z=z)
        m.evidence(f"Setting {k + 1}", "measured", "at a placemat's points; plate 270 (typical, a scale reference), bowl typical", 20)
    for k, o in enumerate(OBJ["wine glass"][:1]):
        lo_, hi_ = np.array(o["lo"]), np.array(o["hi"])
        for j, (fx, fy) in enumerate(((0.25, 0.3), (0.75, 0.7))):
            gx, gy = lo_[0] + fx * (hi_[0] - lo_[0]), lo_[1] + fy * (hi_[1] - lo_[1])
            for so in OBJ["placemat"][:3]:                # a glass stands beside a plate, not on it
                dx, dy = gx - so["median"][0], gy - so["median"][1]
                dd = math.hypot(dx, dy)
                if dd < 190:
                    k_ = 190 / max(dd, 1e-3)
                    gx, gy = so["median"][0] + dx * k_, so["median"][1] + dy * k_
            from cadanything.library import furniture as F
            m.extend(f"Wine glass {j + 1}", [p for p in F.wine_glass(h=MEAS["glass_h"], glass="amber_glass") if p[0] == "glass"],
                     x=gx, y=gy, z=H_TOP)
            m.evidence(f"Wine glass {j + 1}", "measured", f"in the glasses' points; height {MEAS['glass_h']:.0f} mm measured", 25)
    o = OBJ["candle"][0]
    for j, f in enumerate((0.2, 0.5, 0.8)):
        lo_, hi_ = np.array(o["lo"]), np.array(o["hi"])
        m.extend(f"Candle {j + 1}", I.candle(h=180 + 40 * j), x=lo_[0] + f * (hi_[0] - lo_[0]), y=lo_[1] + f * (hi_[1] - lo_[1]), z=H_TOP)
        m.evidence(f"Candle {j + 1}", "measured", "in the candles' points; heights typical", 30)


def walls_decor(m):
    # shelves on the shelf wall (three clusters of points)
    for k, o in enumerate(OBJ["shelf"][:3]):
        lo, hi = np.array(o["lo"]), np.array(o["hi"])
        top = lo[2] + 30
        m.extend(f"Shelf {k + 1}", I.floating_shelf(hi[0] - lo[0], depth=220, mat="shelf_white"), x=(lo[0] + hi[0]) / 2,
                 y=W_IN - 110, z=top)
        m.evidence(f"Shelf {k + 1}", "measured", f"its points: {hi[0] - lo[0]:.0f} mm long, top at {top:.0f} mm; depth typical", 25)
        # a plant pot or a vase on each, from the decor clusters above it
        px = lo[0] + 0.3 * (hi[0] - lo[0])
        pot = PL.cylinder_pot(r=55, h=95, mat="pot_white" if k != 1 else "terracotta")
        leaves = [PL.Leaf(110 + 20 * (i % 3), 38, az=360 / 7 * i, el=35 + 10 * (i % 3), at=(0, 0, 90), petiole=30) for i in range(7)]
        m.extend(f"Shelf plant {k + 1}", PL.potted(pot, leaves, soil_z=88), x=px, y=W_IN - 120, z=top)
        m.evidence(f"Shelf plant {k + 1}", "estimated", "a plant and pot seen on this shelf; sizes typical", 60)
        m.extend(f"Shelf vase {k + 1}", [("vase", S.spline_lathe([(40, 0), (55, 60), (35, 160), (28, 200)]), "pot_white")],
                 x=lo[0] + 0.72 * (hi[0] - lo[0]), y=W_IN - 120, z=top)
        m.evidence(f"Shelf vase {k + 1}", "estimated", "a vase seen on this shelf; size typical", 60)
    m.add("Light switch | plate", S.bx(650, 736, W_IN - 10, W_IN, 1170, 1256), "switch_black")
    m.evidence("Light switch", "measured", "its points on the shelf wall; plate 86 mm (typical)", 15)
    # right wall: two picture frames and a hanging plant ring (their points)
    for k, (oi, name) in enumerate(((0, "Picture 1"), (2, "Picture 2"))):
        lo, hi = box("picture frame", oi)
        m.extend(name, I.picture_frame(hi[0] - lo[0], hi[2] - lo[2]), x=(lo[0] + hi[0]) / 2, y=0.0, z=lo[2], yaw_deg=180)
        m.evidence(name, "measured", f"its points on the right wall: {hi[0] - lo[0]:.0f} x {hi[2] - lo[2]:.0f} mm", 25)
    lo, hi = box("plant", 1)
    cx_, cz = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
    ring = S.cyl(130, 12, axis="y").cut(S.cyl(118, 14, axis="y", at=(0, -1, 0)))
    m.add("Wall planter | ring", place(ring, cx_, 30, cz + 60, pitch_deg=0), "pale_wood")
    leaves = [PL.Leaf(160 + 25 * (i % 3), 34, az=360 / 9 * i, el=-20 - 15 * (i % 2), droop=0.35, at=(0, 0, 85), petiole=25) for i in range(9)]
    m.extend("Wall planter", PL.potted(PL.cylinder_pot(r=70, h=90, mat="pot_white"), leaves, soil_z=85),
             x=cx_, y=95, z=cz - 60)
    m.evidence("Wall planter", "measured", "its points on the right wall; plant typical", 40)


def lights(m):
    lo, hi = box("floor lamp", 0)
    # x from its shade's points, but no further than leaves its nearest leg (at 30 deg, spread x cos 30) LAMP_CLEAR mm
    # short of the tall unit: the legs are typical, and a new SfM solution (another scale) must not push one into it
    x_max = TALL_X - TALL_W / 2 - LAMP_SPREAD * np.cos(np.radians(30)) - LAMP_LEG_R - LAMP_CLEAR
    lx, ly = min((lo[0] + hi[0]) / 2, x_max), 330.0
    m.extend("Floor lamp", I.tripod_floor_lamp(h=1600, shade_r=210, shade_h=300, spread=LAMP_SPREAD, leg_r=LAMP_LEG_R,
                                               bulb_mat="lamp_glow"), x=lx, y=ly)
    m.evidence("Floor lamp", "measured", f"its shade's points (x {lo[0]:.0f}-{hi[0]:.0f} mm), placed at x {lx:.0f} mm "
               f"to keep its legs {LAMP_CLEAR} mm clear of the tall unit; size typical", 60)
    lo, hi = box("lamp shade", 0)
    px, py = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
    m.add("Pendant | crystal drum", S.cyl(150, 140, at=(px, py, lo[2] - 60)), "crystal")
    m.add("Pendant | bulb", S.cyl(40, 60, at=(px, py, lo[2] - 20)), "lamp_glow")
    z_ceil = RIDGE - abs(py - W_IN / 2) * (RIDGE - EAVE) / (W_IN / 2)
    m.add("Pendant | cord", S.cyl(4, z_ceil + 5 - (lo[2] + 80), at=(px, py, lo[2] + 80)), "black_frame")
    m.evidence("Pendant", "measured", "its points under the ridge; size typical", 50)


def build():
    col = palette()
    materials(col)
    m = Model("Tiny house")
    shell(m)
    kitchen(m)
    dining(m)
    walls_decor(m)
    lights(m)
    return m


DRAWINGS = {"Chair 1": ("TH-001", None), "Peninsula": ("TH-002", None), "Kitchen end run": ("TH-003", None)}


def outputs(m, out):
    from cadanything.check import check
    from cadanything.drawing import draw
    from cadanything.mesh import export
    out.mkdir(exist_ok=True)
    (out / "evidence.md").write_text(m.evidence_markdown(), encoding="utf-8")
    rep = check(m, skip=r"^(Floor)$", wall_mounted=r"^(Shelf|Picture|Wall|Light switch|Towel|End window|Side window|Gable|Pendant|Faucet|Coffee|Sink|Ceiling)",
                allow=[(f"Shelf plant {k}", f"Shelf {k}") for k in (1, 2, 3)] + [("Kitchen end run", "Sink"), ("Ceiling", "Pendant"), ("Picture 1", "Right wall"), ("Picture 2", "Right wall")])
    (out / "check.txt").write_text(rep["text"] + "\n", encoding="utf-8")
    print(rep["text"][:2500])
    export(m, out / "tiny-house.step"); export(m, out / "tiny-house.glb")
    d = out / "drawings"; d.mkdir(exist_ok=True)
    for obj, (num, cfg) in DRAWINGS.items():
        for ext in ("pdf", "png"):
            draw(m.object_model(obj), d / f"{num}_{obj.lower().replace(' ', '-')}.{ext}", title=obj, number=num, cfg=cfg, date=DATE)


if __name__ == "__main__":
    import time
    t = time.time()
    m = build()
    print(f"{len(m.parts)} parts, {len(m.objects())} objects in {time.time() - t:.1f} s")
    outputs(m, HERE / "out")
    print(f"done in {time.time() - t:.0f} s")
