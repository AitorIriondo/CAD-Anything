"""Living room: every measurement taken from the photo, with how it was taken. Writes measurements.json for build.py.

    python examples/living-room/measure.py

The photo (Spacejoy on Unsplash) is a straight-on view of a wall: verticals stay vertical, the floor boards run across
the picture. So:
1. The horizon comes from the board rows: equally wide boards at depths d0 + k w appear at v = v_h + f H / (d0 + k w).
2. The vanishing point of the boards' end joints lies at the image centre column: the camera faces the wall squarely.
3. Every width and height that faces the camera is known in units of the camera height H without knowing the focal
   length, once the row where it meets a surface of known height is read. Known sizes then give H in mm.
4. The focal length f comes from things seen at an angle: two circles and a square top give their aspect directly,
   typical depths (boards, sideboard) give it through H.
5. With f and H, the camera is complete and every mark becomes a point in mm.
Marks are full-image pixels (u right, v down) read from ruler crops (cadanything.imaging.ruler_crop).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
from cadanything.camera import Camera                         # noqa: E402
from cadanything.knownsize import Ref, scale_from             # noqa: E402

PHOTO = HERE / "source" / "living-room_photo-by-Spacejoy_Unsplash-IH7wPsjwomc.jpg"
W, Hpx = 4500, 8000
CX = W / 2

# ------------------------------------------------------------------ 1. horizon from the floor boards
BOARD_ROWS = [6599, 6739, 6893, 7067, 7260, 7484, 7735]      # dark joints between board rows (row profile minima)


def horizon(rows):
    v = np.array(rows, float); k = np.arange(len(v))
    s = min((least_squares(lambda p: p[0] + p[1] / (k + p[2]) - v, [v0, -5e4, -20]) for v0 in (3500, 4000, 4500)),
            key=lambda r: r.cost)
    J = s.jac; cov = np.linalg.inv(J.T @ J) * (np.sum(s.fun ** 2) / (len(v) - 3))
    return s.x, np.sqrt(np.diag(cov)), float(np.sqrt(np.mean(s.fun ** 2)))


(VH, A_BOARD, C_BOARD), (VH_SD, *_), BOARD_RMS = horizon(BOARD_ROWS)
VP_JOINTS_U = 2246.5                                           # RANSAC vanishing point of the boards' end joints (LSD)

# ------------------------------------------------------------------ marks (full-image pixels)
M = {
    # sideboard: brass frame on four legs, black top slab
    "sb_left": 1185, "sb_right": 3295, "sb_top_front": 4563, "sb_top_back": 4536,
    "sb_rail_bottom": 5285, "sb_leg_front_foot": 5478, "sb_leg_back_foot": 5405,
    "sb_leg_front_u": (1300, 1320), "sb_leg_back_u": (1340, 1370),
    "sb_stiles_u": [1700, 2225, 2755],                         # the three inner stiles between the doors
    "wall_floor": 5402,
    # side table (marble and brass cube), seen from the left-front and above
    "st_front_left": 3835, "st_front_right": 4310, "st_top_front": 5238, "st_top_back": 5163, "st_foot": 5885,
    "st_left_face_u": 3800,
    # pouf: brass base ring, lower arc (its bottom circle lies on the floor)
    "pouf_ring_left": 1822, "pouf_ring_right": 2340, "pouf_ring_low": 5750, "pouf_ring_at1900": 5735,
    "pouf_body": (1722, 2391), "pouf_top": 5005, "pouf_body_bottom": 5690,
    # tray, glasses, shaker on the sideboard
    "glass_rim": 4300, "glass_foot": 4482, "glass_left_u": (2110, 2190), "glass_right_u": (2265, 2345),
    "tray_u": (2035, 2585), "tray_top": 4480, "tray_bottom": 4580, "tray_contact": 4553,
    "shaker_u": (2195, 2265), "shaker_top": 4180,
    # table lamp on the sideboard
    "lamp_shade_u": (1420, 1630), "lamp_shade_v": (3875, 4160), "lamp_base_u": (1433, 1543), "lamp_base_v": (4210, 4556),
    "lamp_black_v": (4210, 4325),
    # vase with pampas grass
    "vase_u": (2770, 2985), "vase_v": (4180, 4553), "pampas_u": (2580, 3300), "pampas_v": (3640, 4250),
    # stone knot
    "knot_u": (1555, 1790), "knot_v": (4370, 4556),
    # mirror on the wall and its brass half-moon shelf
    "mirror_u": (1755, 2845), "mirror_top": 3118, "shelf_u": (1655, 2960), "shelf_v": (3940, 3956),
    "bowl_u": (1950, 2650), "bowl_bottom": 4135,
    # armchair (turned about z), seat front face and arm fronts
    "seat_front_bl": (2600, 5645), "seat_front_br": (3240, 5712), "seat_front_tl": (2600, 5195), "seat_front_tr": (3240, 5215),
    "arm_r_front_u": (3245, 3555), "arm_r_top": 4930, "arm_r_bottom": 5815, "arm_l_u": (2510, 2600), "arm_l_top": 4885,
    "chair_back_top": 4700, "chair_base_low": 5735, "chair_u": (2510, 3800),
    # floor lamp: two dome shades on a brass stem
    "dome_up_u": (3505, 3790), "dome_up_v": (3590, 3735), "dome_low_u": (3195, 3520), "dome_low_v": (4005, 4190),
    "stem_u": 3736, "collar_v": (4250, 4470),
    # pots and plants
    "goldpot_u": (430, 950), "goldpot_v": (4937, 5498), "snakepot_u": (61, 458), "snakepot_v": (5498, 5772),
    "rug_front_top": 6475, "rug_front_floor": 6499,
    # traced leaves: (blade base u, v), (tip u, v), blade width px, tilt deg (turn about its own axis), depth offset mm
    "leaves_banana": [((350, 3920), (25, 3515), 230, 25, -60), ((560, 4050), (230, 3400), 180, -15, 40),
                      ((560, 4420), (10, 4235), 140, 35, -120), ((650, 4230), (775, 3520), 230, 0, 80),
                      ((780, 4150), (1060, 3325), 220, -20, 20), ((1000, 4100), (1240, 3490), 140, 30, 120),
                      ((880, 4250), (1190, 3990), 150, 40, -40), ((800, 4520), (1310, 4175), 210, -25, -150),
                      ((900, 4650), (1330, 4880), 160, 45, -220), ((620, 4700), (390, 4720), 150, 30, -180),
                      ((700, 4150), (580, 3700), 180, -35, 140)],
    "banana_soil": (690, 4950),
    "leaves_dieff": [((3990, 4650), (4100, 3940), 140, 0, 0), ((3900, 4700), (3850, 4010), 120, 20, 60),
                     ((3900, 4560), (3650, 4100), 90, -25, -40), ((3850, 4560), (3420, 4370), 110, 30, -90),
                     ((3850, 4650), (3520, 4625), 100, 40, -150), ((4100, 4600), (4350, 4180), 120, -20, 50),
                     ((4100, 4550), (4400, 4200), 90, 15, 120), ((4150, 4600), (4500, 4420), 120, 30, -60),
                     ((4150, 4800), (4400, 5150), 110, 45, -120), ((4100, 4750), (4500, 4700), 100, 35, -30),
                     ((3950, 4750), (3800, 4300), 120, -10, -100), ((4050, 4700), (4200, 4300), 130, 10, -160)],
    "dieff_soil": (3985, 5150),
    "blades_snake": [((140, 5500), (90, 4230), 55, 0, 0), ((190, 5500), (175, 4390), 50, 30, 30), ((230, 5500), (230, 4380), 55, 60, -20),
                     ((280, 5500), (310, 4230), 55, 10, 40), ((330, 5500), (465, 4360), 50, 70, -40), ((260, 5500), (270, 4700), 50, 20, -60),
                     ((360, 5500), (450, 4900), 45, 50, 60), ((380, 5500), (590, 4880), 45, 80, -30), ((300, 5500), (330, 4800), 45, 35, 70),
                     ((160, 5500), (130, 4790), 50, 60, -70), ((400, 5500), (420, 4820), 45, 20, 20), ((210, 5500), (205, 4580), 50, 45, 80)],
    "leaves_shelf": [((2000, 3900), (1800, 3500), 75, 20, -20), ((2020, 3900), (1850, 3450), 70, -20, 10),
                     ((2040, 3890), (1950, 3560), 80, 10, 30), ((2060, 3880), (2160, 3530), 70, -10, -10),
                     ((2080, 3880), (2320, 3620), 65, 30, 20), ((2100, 3900), (2340, 3870), 70, 40, -30),
                     ((2050, 3900), (2120, 3600), 60, 0, 40)],
    "shelf_soil": (2060, 3930),
    "plumes": [((2860, 4170), (2640, 3770), 60), ((2870, 4160), (2760, 3700), 70), ((2880, 4160), (2900, 3640), 70),
               ((2890, 4160), (3010, 3690), 75), ((2900, 4170), (3130, 3640), 70), ((2900, 4180), (3250, 3720), 65),
               ((2900, 4190), (3300, 3860), 60), ((2860, 4190), (2600, 3910), 55), ((2870, 4180), (2700, 3800), 60)],
}


def k_floor(v):
    """Size per pixel at the depth of a floor row, in units of H: s = px * H / (v - VH)."""
    return 1.0 / (v - VH)


def k_on(v, z_over_H):
    """Size per pixel at a row v on a horizontal plane at height z = z_over_H * H."""
    return (1 - z_over_H) / (v - VH)


# ------------------------------------------------------------------ 3. camera height from frontal known sizes
sb_h = (M["sb_leg_front_foot"] - M["sb_top_front"]) * k_floor(M["sb_leg_front_foot"])           # in H
st_h = (M["st_foot"] - M["st_top_front"]) * k_floor(M["st_foot"])
z_top = sb_h                                                                                   # sideboard top, in H
glass_h = (M["glass_foot"] - M["glass_rim"]) * k_on(M["tray_contact"], z_top)
lamp_h = (M["lamp_base_v"][1] - M["lamp_shade_v"][0]) * k_on(M["lamp_base_v"][1], z_top)
mirror_d = (M["mirror_u"][1] - M["mirror_u"][0]) * k_floor(M["wall_floor"])
H_REFS = [Ref("sideboard_height", sb_h, "sideboard top"),
          Ref("side_table_height", st_h, "cube side table"),
          Ref("wine_glass_height", glass_h, "wine glasses on the tray"),
          Ref("table_lamp_height", lamp_h, "table lamp"),
          Ref("round_mirror_diameter", mirror_d, "round mirror", holdout=True)]
HS = scale_from(H_REFS)
H = HS.scale                                                                                    # mm

# ------------------------------------------------------------------ 4. focal length
# pouf base ring (circle on the floor): ellipse centre and semi-axes from its lower arc
a_px = (M["pouf_ring_right"] - M["pouf_ring_left"]) / 2
xc = (M["pouf_ring_right"] + M["pouf_ring_left"]) / 2
t = math.sqrt(1 - ((1900 - xc) / a_px) ** 2)
b_px = (M["pouf_ring_low"] - M["pouf_ring_at1900"]) / (1 - t)
vc = M["pouf_ring_low"] - b_px
ring_ratio = b_px / ((vc - VH) * a_px)                    # = 1 / f for a circle
# side table top (square): depth extent over width over the row offset of its front top edge
st_w_px = M["st_front_right"] - M["st_front_left"]
st_ratio = (M["st_top_front"] - M["st_top_back"]) / st_w_px / (M["st_top_front"] - VH)   # = (D / W) / f
board_w = H / abs(A_BOARD)                                 # board width per pixel of f (mm/px)
sb_depth = H * (1 / (M["sb_leg_back_foot"] - VH) - 1 / (M["sb_leg_front_foot"] - VH))
F_REFS = [Ref("circle", ring_ratio, "pouf base ring is a circle", value=1.0, value_rel_sigma=0.001, rel_err=0.10),
          Ref("square", st_ratio, "side table top is square", value=1.0, value_rel_sigma=0.08, rel_err=0.06),
          Ref("laminate_plank_width", board_w, "floor boards"),
          Ref("sideboard_depth", sb_depth, "sideboard depth from its feet", holdout=True)]
FS = scale_from(F_REFS)
F = FS.scale

PITCH = math.degrees(math.atan((VH - Hpx / 2) / F))
CAM = Camera.look((0.0, 0.0, H), 0.0, PITCH, F, W, Hpx)


# ------------------------------------------------------------------ 5. everything in mm
def floor(u, v, z=0.0):
    x, y = CAM.ground_point(u, v, z)
    return [x, y]


def at_depth(u, v, y):
    """3D point of pixel (u, v) on the vertical plane at depth y (facing the camera)."""
    return CAM.plane_point(u, v, (0, y, 0), (0, 1, 0)).tolist()


Y_WALL = floor(CX, M["wall_floor"])[1]
sb_front = floor(np.mean(M["sb_leg_front_u"]), M["sb_leg_front_foot"])[1]
sb_back_leg = floor(np.mean(M["sb_leg_back_u"]), M["sb_leg_back_foot"])[1]
sb_z = at_depth(CX, M["sb_top_front"], sb_front)[2]
sbl, sbr = at_depth(M["sb_left"], M["sb_top_front"], sb_front)[0], at_depth(M["sb_right"], M["sb_top_front"], sb_front)[0]
rail_z = at_depth(CX, M["sb_rail_bottom"], sb_front)[2]
stiles = [at_depth(u, 5000, sb_front)[0] for u in M["sb_stiles_u"]]
leg_x_front = at_depth(np.mean(M["sb_leg_front_u"]), 5400, sb_front)[0]
top_on = lambda u, v: floor(u, v, sb_z)


def span(u0, u1, v, y):
    return at_depth(u0, v, y)[0], at_depth(u1, v, y)[0]


meas = {"photo": PHOTO.name, "image": [W, Hpx],
        "camera": {"f_px": F, "height_mm": H, "pitch_deg": PITCH, "heading_deg": 0.0, "horizon_v": VH,
                   "horizon_sd_px": VH_SD, "board_fit_rms_px": BOARD_RMS, "vp_joints_u": VP_JOINTS_U,
                   "f_rel_sigma": FS.rel_sigma, "H_rel_sigma": HS.rel_sigma},
        "scale_H": HS.markdown(), "scale_f": FS.markdown().replace("mm per model unit", "px (focal length)"),
        "wall_y": Y_WALL, "board_width_mm": board_w * F, "board_rows_d0_boards": -C_BOARD}

meas["sideboard"] = {"x0": sbl, "x1": sbr, "y_front": sb_front, "y_back": Y_WALL - 25, "height": sb_z,
                     "rail_bottom_z": rail_z, "stiles_x": stiles, "leg_inset_x": leg_x_front - sbl,
                     "depth_from_feet": sb_back_leg - sb_front}
sty = floor(np.mean([M["st_front_left"], M["st_front_right"]]), M["st_foot"])[1]
st_x0, st_x1 = span(M["st_front_left"], M["st_front_right"], M["st_foot"] - 5, sty)
st_back = floor(M["st_front_left"], M["st_top_back"], at_depth(CX, M["st_top_front"], sty)[2])[1]
meas["side_table"] = {"x0": st_x0, "x1": st_x1, "y_front": sty, "y_back": st_back,
                      "height": at_depth(CX, M["st_top_front"], sty)[2]}
# pouf: ring centre on the floor, body width at the depth of the ring centre
pc = floor(xc, vc)
pr = at_depth(M["pouf_ring_right"], vc, pc[1])[0] - pc[0]
pb0, pb1 = span(*M["pouf_body"], 5300, pc[1])
meas["pouf"] = {"centre": pc, "ring_r": pr, "body_r": (pb1 - pb0) / 2,
                "height": None}
# pouf height: the silhouette top is the far edge of a dome; solve the height that puts the dome's top contour at v
body_r = (pb1 - pb0) / 2
ring_h = at_depth(CX, M["pouf_body_bottom"], pc[1] - pr)[2]
best = None
for h in np.linspace(300, 600, 301):
    zs = np.linspace(h - 0.35 * body_r, h, 40)                 # the upper cap of a rounded top
    v_min = min(CAM.project((pc[0], pc[1] + body_r * math.sqrt(max(0, 1 - ((z - (h - 0.35 * body_r)) / (0.35 * body_r)) ** 2)), z))[1] for z in zs)
    if best is None or abs(v_min - M["pouf_top"]) < best[1]:
        best = (h, abs(v_min - M["pouf_top"]))
meas["pouf"]["height"] = float(best[0]); meas["pouf"]["ring_top_z"] = float(ring_h)
# tray, glasses, shaker, lamp, vase, knot on the sideboard top
for name, u0, u1, v_contact, v_top in (("tray", *M["tray_u"], M["tray_contact"], M["tray_top"]),
                                       ("lamp_base", *M["lamp_base_u"], M["lamp_base_v"][1], M["lamp_base_v"][0]),
                                       ("vase", *M["vase_u"], M["vase_v"][1], M["vase_v"][0]),
                                       ("knot", *M["knot_u"], M["knot_v"][1], M["knot_v"][0])):
    c = top_on((u0 + u1) / 2, v_contact)
    x0, x1 = span(u0, u1, v_contact, c[1])
    meas[name] = {"centre": c, "width": x1 - x0, "top_z": at_depth((u0 + u1) / 2, v_top, c[1])[2]}
lamp_y = meas["lamp_base"]["centre"][1]
meas["lamp_shade"] = {"x": span(*M["lamp_shade_u"], 4000, lamp_y), "z": [at_depth(CX, v, lamp_y)[2] for v in M["lamp_shade_v"][::-1]],
                      "black_z": [at_depth(CX, v, lamp_y)[2] for v in M["lamp_black_v"][::-1]]}
tray_y = meas["tray"]["centre"][1]
meas["glasses"] = {"left": span(*M["glass_left_u"], 4400, tray_y), "right": span(*M["glass_right_u"], 4400, tray_y),
                   "rim_z": at_depth(CX, M["glass_rim"], tray_y)[2], "foot_z": at_depth(CX, M["glass_foot"], tray_y)[2]}
meas["shaker"] = {"x": span(*M["shaker_u"], 4300, tray_y), "top_z": at_depth(CX, M["shaker_top"], tray_y)[2]}
meas["pampas"] = {"x": span(*M["pampas_u"], 4000, meas["vase"]["centre"][1]),
                  "z": [at_depth(CX, v, meas["vase"]["centre"][1])[2] for v in M["pampas_v"][::-1]]}
# mirror and shelf on the wall
mx0, mx1 = span(*M["mirror_u"], 3600, Y_WALL)
mtop = at_depth(CX, M["mirror_top"], Y_WALL)[2]
meas["mirror"] = {"centre_x": (mx0 + mx1) / 2, "r": (mx1 - mx0) / 2, "centre_z": mtop - (mx1 - mx0) / 2}
sx0, sx1 = span(*M["shelf_u"], 3950, Y_WALL - 60)
bx0, bx1 = span(*M["bowl_u"], 3950, Y_WALL - 120)
meas["shelf"] = {"x0": sx0, "x1": sx1, "z": at_depth(CX, M["shelf_v"][0], Y_WALL - 60)[2], "bowl_x": [bx0, bx1],
                 "bowl_bottom_z": at_depth(CX, M["bowl_bottom"], Y_WALL - 120)[2]}
# armchair: seat front face corners at the base height, yaw from the bottom edge
base_z = 80.0                                                                 # seat box bottom above the floor (estimated)
bl = floor(*M["seat_front_bl"], base_z); br = floor(*M["seat_front_br"], base_z)
yaw = math.degrees(math.atan2(br[1] - bl[1], br[0] - bl[0]))
tl = CAM.plane_point(*M["seat_front_tl"], (*bl, base_z), (-math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0))
meas["armchair"] = {"seat_front_left": bl, "seat_front_right": br, "yaw_deg": yaw,
                    "seat_front_width": math.dist(bl, br), "seat_top_z": float(tl[2]), "base_z": base_z}
# side elements
meas["floor_lamp"] = {}
fl_y = Y_WALL - 380
meas["floor_lamp"]["stem_x"] = at_depth(M["stem_u"], 4000, fl_y)[0]
meas["floor_lamp"]["dome_up"] = {"x": span(*M["dome_up_u"], 3650, fl_y), "z": [at_depth(CX, v, fl_y)[2] for v in M["dome_up_v"][::-1]]}
meas["floor_lamp"]["dome_low"] = {"x": span(*M["dome_low_u"], 4100, fl_y - 250), "z": [at_depth(CX, v, fl_y - 250)[2] for v in M["dome_low_v"][::-1]]}
meas["floor_lamp"]["collar_z"] = [at_depth(CX, v, fl_y)[2] for v in M["collar_v"][::-1]]
meas["floor_lamp"]["y"] = fl_y
gp = floor(np.mean(M["goldpot_u"]), M["goldpot_v"][1])
meas["goldpot"] = {"centre": gp, "width": (lambda a: a[1] - a[0])(span(*M["goldpot_u"], 5200, gp[1])),
                   "top_z": at_depth(CX, M["goldpot_v"][0], gp[1])[2]}
sp = floor(np.mean(M["snakepot_u"]), M["snakepot_v"][1])
meas["snakepot"] = {"centre": sp, "width": (lambda a: a[1] - a[0])(span(*M["snakepot_u"], 5650, sp[1])),
                    "top_z": at_depth(CX, M["snakepot_v"][0], sp[1])[2]}
rf = floor(CX, M["rug_front_floor"])
meas["rug"] = {"y_front": rf[1], "thickness": at_depth(CX, M["rug_front_top"], rf[1])[2]}
# floor boards: row boundaries (depths) and the end joints seen in the photo, as floor points
def board_joints():
    import cv2
    g = cv2.imread(str(PHOTO), cv2.IMREAD_GRAYSCALE)
    v0 = M["rug_front_floor"] + 6
    segs = cv2.createLineSegmentDetector().detect(g[v0:, :])[0].reshape(-1, 4)
    out = []
    for x1, y1, x2, y2 in segs:
        L = math.hypot(x2 - x1, y2 - y1); ang = abs(math.degrees(math.atan2(y2 - y1, x2 - x1)))
        if L > 45 and 50 < ang < 130:
            u, v = (x1 + x2) / 2, (y1 + y2) / 2 + v0
            out.append(floor(u, v))
    return out


meas["floor_boards"] = {"row_y": [floor(CX, v)[1] for v in BOARD_ROWS], "width": board_w * F, "joints": board_joints()}
meas["marks"] = M

(HERE / "measurements.json").write_text(json.dumps(meas, indent=1, default=float), encoding="utf-8")
if __name__ == "__main__":
    print(f"horizon v = {VH:.1f} +/- {VH_SD:.1f} px (board rows, rms {BOARD_RMS:.2f} px); joints VP u = {VP_JOINTS_U}")
    print(HS.markdown()); print(); print(FS.markdown())
    print(f"\ncamera: H = {H:.0f} mm, f = {F:.0f} px ({36 * F / W:.0f} mm on a 36 mm wide sensor), pitch {PITCH:.2f} deg")
    print(f"wall at y = {Y_WALL:.0f} mm, boards {board_w * F:.0f} mm wide")
    for k in ("sideboard", "side_table", "pouf", "tray", "lamp_base", "vase", "mirror", "shelf", "armchair", "goldpot", "snakepot", "rug"):
        print(k, json.dumps(meas[k], default=lambda x: round(float(x), 1)))
