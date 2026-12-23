"""Living room: the CAD model, built from measurements.json (made by measure.py) and the object library.

    python examples/living-room/build.py            # -> out/ : STEP, GLB, evidence.md, check.txt, sheet.png

Every size and place comes from the measurements unless its evidence says otherwise ("typical", "guessed").
Coordinates: mm, camera at the origin 1404 mm above the floor, looking along +y at the wall; x to the right.
"""
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATE = "2026-12-23"                      # title-block date of the drawings (SOURCE_DATE_EPOCH wins when set)
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
from cadanything import shapes as S                                   # noqa: E402
from cadanything.camera import Camera                                 # noqa: E402
from cadanything.library import furniture as F, plants as PL          # noqa: E402
from cadanything.materials import define                              # noqa: E402
from cadanything.model import Model, Evidence, place                  # noqa: E402

MEAS = json.loads((HERE / "measurements.json").read_text(encoding="utf-8"))
C = MEAS["camera"]
CAM = Camera.look((0, 0, C["height_mm"]), 0, C["pitch_deg"], C["f_px"], *MEAS["image"])
WALL_Y = MEAS["wall_y"]
RUG_T = max(MEAS["rug"]["thickness"], 10)          # furniture stands on the rug, not in it
MK = MEAS["marks"]
WIDEN = {"leaves_dieff": 1.9, "leaves_banana": 1.55, "leaves_shelf": 1.4}       # traced widths are of the visible part; these leaves overlap, widen to the full blade


def P3(u, v, y):
    """A pixel of the photo on the vertical plane at depth y (mm)."""
    return tuple(CAM.plane_point(u, v, (0, y, 0), (0, 1, 0)).tolist())


def traced(key, y, soil=None, mat="leaf", kind="broad", label="leaf"):
    """Leaves traced in the photo (marks[key]: base, tip, width px, tilt, depth offset) at a plant's depth y."""
    out = []
    for b, tp, wpx, tilt, dy in MK[key]:
        yy = y + dy
        out.append((P3(*b, yy), P3(*tp, yy), wpx * yy / CAM.f * WIDEN.get(key, 1.0), tilt))
    sf = P3(*MK[soil], y) if soil else None
    return PL.traced_plant(out, stalk_from=sf, leaf_mat=mat, kind=kind, label=label,
                           rib_mat="rib" if mat in ("leaf_banana", "leaf_variegated") else None)


def materials():
    """Colours sampled from matt patches of the photo (cadanything.imaging.sample_rgb)."""
    define("plaster_warm", "plaster", (214, 206, 198), rough=0.92)
    define("oak_floor", "wood", (194, 170, 138), rgb2=(170, 144, 112), rough=0.55, scale_mm=700, coat=0.06, ring_scale=4.0,
           distortion=4.0, ramp_lo=0.25, ramp_hi=1.0, board_var=0.12)
    define("rug_speckle", "rug", (238, 236, 234), rgb2=(22, 22, 24), scale_mm=29, pattern="grid_dashes", cell_x_mm=29, cell_y_mm=71,
           dash_w=0.56, dash_l=0.62, jitter=0.030, jitter_scale=9.0)
    define("rug_binding", "fabric", (88, 86, 84), rough=0.9, scale_mm=4)
    define("brass", "metal", (238, 198, 92), rough=0.22)
    define("brass_satin", "metal", (214, 176, 92), rough=0.35)
    define("brass_dark", "metal", (176, 122, 50), rough=0.3)
    define("gold", "metal", (226, 170, 72), rough=0.18)
    define("hammered_gold", "metal", (196, 134, 50), rough=0.2, hammer=28, hammer_strength=0.5)
    define("cane", "rattan", (170, 116, 44), rgb2=(30, 18, 6), scale_mm=7)
    define("black_top", "plain", (40, 38, 38), rough=0.35)
    define("dark", "plain", (30, 22, 16), rough=0.8)
    define("white_frame", "plastic", (226, 222, 214), rough=0.5)
    define("lamp_linen", "fabric", (238, 232, 220), rough=0.9, scale_mm=2)
    define("bulb", "emit", (255, 226, 180), strength=40.0)
    define("black_ceramic", "ceramic", (40, 44, 40), rough=0.35)
    define("grey_ceramic", "concrete", (196, 188, 178), rgb2=(170, 162, 152), rough=0.7, scale_mm=80)
    define("crackle_white", "terrazzo", (238, 236, 232), rgb2=(220, 214, 206), chip=(170, 130, 90), rough=0.4, scale_mm=300)
    define("travertine", "concrete", (214, 204, 192), rgb2=(178, 166, 152), rough=0.75, scale_mm=60)
    define("glass", "glass", (240, 244, 244))
    define("red_wine", "glass", (110, 8, 20))
    define("dark_wood", "wood", (66, 44, 30), rgb2=(40, 26, 18), scale_mm=120, rough=0.4)
    define("boucle_white", "fabric", (230, 226, 220), rough=0.95, scale_mm=3)
    define("velvet_orange", "velvet", (222, 116, 38))
    define("linen_white", "fabric", (240, 234, 226), rough=0.95, scale_mm=2)
    define("ink", "plain", (20, 18, 18), rough=0.6)
    define("marble_gold", "terrazzo", (236, 232, 224), rgb2=(226, 220, 210), chip=(196, 152, 96), rough=0.3, scale_mm=900,
           chip_mm=170, chip_share=0.72, warp=0.25, chip_metal=False)
    define("clay_pink", "ceramic", (212, 150, 132), rough=0.5)
    define("white_dome", "plastic", (236, 234, 230), rough=0.35)
    define("lamp_glow", "emit", (255, 240, 220), strength=6.0)
    define("copper", "metal", (196, 110, 60), rough=0.3)
    define("black_metal", "metal", (30, 30, 32), rough=0.5)
    define("leaf", "leaf", (28, 56, 34), rgb2=(48, 84, 50), rough=0.35)
    define("leaf_banana", "leaf", (30, 62, 40), rgb2=(56, 94, 62), rough=0.32)
    define("leaf_variegated", "leaf", (24, 52, 28), rgb2=(70, 106, 56), rough=0.3)
    define("leaf_snake", "leaf", (22, 50, 30), rgb2=(54, 84, 44), rough=0.35)
    define("pearl_leaf", "leaf", (70, 110, 66), rgb2=(120, 70, 90), rough=0.3)
    define("stem", "leaf", (90, 110, 60), rgb2=(70, 90, 50))
    define("rib", "leaf", (150, 168, 120), rgb2=(170, 184, 140), rough=0.4)
    define("pampas", "velvet", (170, 126, 80))
    define("dry_stalk", "wood", (150, 116, 80), rgb2=(120, 90, 60), scale_mm=40)
    define("ceramic_white", "ceramic", (232, 228, 224), rough=0.25)
    define("rope", "fabric", (176, 128, 78), rough=0.9, scale_mm=4)
    define("soil", "concrete", (52, 40, 30), rgb2=(36, 28, 22), rough=0.95, scale_mm=40)
    define("cabinet_grey", "plain", (182, 170, 160), rough=0.6)
    define("mirror", "mirror", (232, 234, 236), rough=0.01)


def room(m):
    m.add("Room | back wall", S.bx(-6000, 6000, WALL_Y, WALL_Y + 120, 0, 5600), "plaster_warm",
          Evidence("measured", "wall plane from the wall/floor line (row 5402)", 40))
    for sx in (-1, 1):
        m.add(f"Room | side wall {sx}", S.bx(sx * 3600, sx * 3600 + sx * 120, -2500, WALL_Y + 120, 0, 5600), "plaster_warm")
    m.add("Room | wall behind the camera", S.bx(-3600, 3600, -2620, -2500, 0, 5600), "plaster_warm")
    m.evidence("Room", "estimated", "back wall measured; side walls and the wall behind the camera are not in the photo", None)


def floor_boards(m):
    """Boards 218 mm wide (measured), rows at the depths of the photo's joints, end joints where the photo shows them."""
    fb = MEAS["floor_boards"]
    w = fb["width"]
    y_ref = min(fb["row_y"])
    rows = sorted(set([round(y_ref - k * w, 1) for k in range(0, 8)] + [round(y_ref + k * w, 1) for k in range(1, 22)]))
    joints = fb["joints"]
    rng = random.Random(3)
    x0, x1 = -3600, 3600
    shapes = []
    for ya, yb in zip(rows[:-1], rows[1:]):
        if yb > WALL_Y:
            yb = WALL_Y
        if ya >= WALL_Y:
            break
        js = sorted(j[0] for j in joints if ya + 10 < j[1] < yb - 10)
        if not js:                                                       # not seen (under the rug): staggered
            off = rng.uniform(0, 1800)
            js = [x0 + off + k * 1830 for k in range(-1, 5)]
        cuts = [x for x in js if x0 < x < x1]
        edges = [x0] + cuts + [x1]
        for a, b in zip(edges[:-1], edges[1:]):
            if b - a < 40:
                continue
            shapes.append(S.bx(a + 1, b - 1, ya + 1, yb - 1, -14, 0).edges(">Z").chamfer(0.8))
    for i, s in enumerate(shapes):
        m.add(f"Floor | board {i}", s, "oak_floor")
    m.evidence("Floor", "measured", f"{len(rows) - 1} rows of {w:.0f} mm boards; joints in the visible strip read from the photo", 15)


def rug(m):
    r = MEAS["rug"]
    t = max(r["thickness"], 10)
    y0, y1, x0, x1 = r["y_front"], WALL_Y - 40, -2300, 2500
    m.add("Rug | pile", S.rounded_box(x1 - x0 - 30, y1 - y0 - 30, t, r_v=20, r_top=4, at=((x0 + x1) / 2, (y0 + y1) / 2, 0)), "rug_speckle")
    band = S.rounded_box(x1 - x0, y1 - y0, t - 1, r_v=24, r_top=5, at=((x0 + x1) / 2, (y0 + y1) / 2, 0)).cut(
        S.box(x1 - x0 - 30, y1 - y0 - 30, t + 10, at=((x0 + x1) / 2, (y0 + y1) / 2, -2)))
    m.add("Rug | binding", band, "rug_binding")
    m.evidence("Rug", "estimated", f"front edge measured (y {y0:.0f}, {t:.0f} mm thick); sides and back edge not visible", None)


def sideboard(m):
    sb = MEAS["sideboard"]
    w = sb["x1"] - sb["x0"]; cx = (sb["x0"] + sb["x1"]) / 2
    y_front = sb["y_front"] - 12
    d = WALL_Y - 25 - y_front
    parts = F.sideboard(w=w, d=d, h=sb["height"], legs_h=sb["rail_bottom_z"], stiles_x=[x - cx for x in sb["stiles_x"]],
                        leg_inset=sb["leg_inset_x"] - 10, top_mat="black_top", frame_mat="brass", panel_mat="cane", body_mat="dark")
    m.extend("Sideboard", parts, x=cx, y=y_front + d / 2, z=RUG_T,
             evidence=Evidence("measured", f"width, height, stiles and leg rows from the photo; depth {d:.0f} from its feet", 25))
    return sb["height"] + RUG_T, y_front, d


def on_top(m, top_z, y_front, d):
    def c(name):
        return MEAS[name]["centre"]
    # table lamp
    ls = MEAS["lamp_shade"]; lb = c("lamp_base")
    shade_r = (ls["x"][1] - ls["x"][0]) / 2
    shade_h = ls["z"][1] - ls["z"][0]
    black_h = ls["black_z"][1] - ls["black_z"][0]
    grey_h = ls["black_z"][0] - top_z
    m.extend("Table lamp", F.table_lamp(shade_r=shade_r, shade_h=shade_h, base_r=MEAS["lamp_base"]["width"] / 2,
                                         black_h=black_h, grey_h=grey_h, neck_h=max(ls["z"][0] - ls["black_z"][1], 15)),
             x=lb[0], y=lb[1], z=top_z, evidence=Evidence("measured", "shade and base read at the depth of its foot", 20))
    # stone knot
    kn = MEAS["knot"]
    m.extend("Stone knot", F.knot_sculpture(size=kn["width"] * 0.82, tube_r=kn["width"] * 0.14), x=kn["centre"][0], y=kn["centre"][1],
             z=top_z, yaw_deg=8, evidence=Evidence("estimated", "width and height measured; the knot's shape drawn as a trefoil", 25))
    # tray with a dark block, shaker and two glasses
    tr = MEAS["tray"]; g = MEAS["glasses"]; sh = MEAS["shaker"]
    m.extend("Tray", F.round_tray(r=tr["width"] / 2, h=40), x=tr["centre"][0], y=tr["centre"][1], z=top_z,
             evidence=Evidence("measured", "round tray width measured on the sideboard top", 15))
    block_top = g["foot_z"]
    bx = (g["left"][0] + g["right"][1]) / 2
    m.add("Tray | wooden block", S.rounded_box((g["right"][1] - g["left"][0]) + 40, 150, block_top - top_z - 30, r_v=4, r_top=2,
                                                at=(bx, tr["centre"][1], top_z + 30)), "dark_wood")
    gh = g["rim_z"] - g["foot_z"]
    for side in ("left", "right"):
        x0, x1 = g[side]
        m.extend(f"Wine glass {side}", F.wine_glass(h=gh, bowl_r=(x1 - x0) / 2 * 0.98), x=(x0 + x1) / 2, y=tr["centre"][1] - 20,
                 z=block_top, evidence=Evidence("measured", "rim and foot rows, bowl width", 8))
    m.extend("Shaker", F.cocktail_shaker(h=sh["top_z"] - block_top, r=(sh["x"][1] - sh["x"][0]) / 2), x=(sh["x"][0] + sh["x"][1]) / 2,
             y=tr["centre"][1] + 10, z=block_top, evidence=Evidence("measured", "width and top row on the block", 8))
    # vase with pampas grass
    va = MEAS["vase"]
    vh = va["top_z"] - top_z
    m.extend("Vase", F.ovoid_vase(r=va["width"] / 2, h=vh, mouth_r=va["width"] * 0.28), x=va["centre"][0], y=va["centre"][1], z=top_z,
             evidence=Evidence("measured", "width and height at the depth of its foot", 10))
    pl = []
    for i, (b, tp, wpx) in enumerate(MK["plumes"]):
        yy = va["centre"][1] - (i % 3) * 45 - 20
        pl.append((f"plume {i}", PL.plume_fibres(P3(*b, yy), P3(*tp, yy), wpx * yy / CAM.f * 0.85, n=220, seed=i), "pampas"))
        inner = (va["centre"][0], va["centre"][1], top_z + vh * 0.35 + 2)
        mouth_c = (va["centre"][0], va["centre"][1], top_z + vh - 10)
        pl.append((f"stalk {i}", S.tube([inner, mouth_c, P3(*b, yy)], 3.0), "dry_stalk"))
    m.extend("Pampas grass", pl, evidence=Evidence("measured", "plume bases, tips and widths traced in the photo", 40))


def wall_pieces(m):
    mr = MEAS["mirror"]; sh = MEAS["shelf"]
    m.extend("Mirror", F.round_mirror(r=mr["r"], ring=28, depth=28), x=mr["centre_x"], y=WALL_Y, z=mr["centre_z"],
             evidence=Evidence("measured", "circle on the wall plane: diameter and centre", 20))
    chord = sh["bowl_x"][1] - sh["bowl_x"][0]
    sag = sh["z"] - 16 - sh["bowl_bottom_z"]
    m.extend("Planter shelf", F.planter_shelf(shelf_w=sh["x1"] - sh["x0"], shelf_d=190, bowl_chord=chord, bowl_sag=sag, bowl_d=170, wall_gap=30),
             x=(sh["x0"] + sh["x1"]) / 2, y=WALL_Y, z=sh["z"],
             evidence=Evidence("measured", "shelf ends, half-moon chord and its lowest point; depth typical", 20))
    # plants in the planter: a banana plant (left half, traced leaves) and string of pearls over the left end
    m.extend("Shelf banana plant", traced("leaves_shelf", WALL_Y - 130, "shelf_soil", "leaf_banana"),
             evidence=Evidence("measured", "leaf bases, tips and widths traced in the photo at the planter's depth", 40))
    rng = random.Random(9)
    strands = []
    x0 = sh["bowl_x"][0] - 20
    for k in range(13):
        sx = x0 + rng.uniform(-60, 140); sy = WALL_Y - rng.uniform(60, 180); top = sh["z"] - 16 + 2
        L = rng.uniform(220, 520)
        pts = [(sx, sy, top)]
        for j in range(1, 6):
            pts.append((sx + rng.uniform(-25, 25), sy + rng.uniform(-15, 15), top - L * j / 5))
        strands.append(pts)
    m.extend("String of pearls", PL.string_of_pearls(strands, pearl_r=7.5), evidence=Evidence("estimated", "strand count and lengths by eye", 60))


def floor_objects(m):
    # pouf
    pf = MEAS["pouf"]
    m.extend("Pouf", F.pouf_ribbed(r=pf["body_r"], h=470, base_r=pf["ring_r"], base_h=max(pf["ring_top_z"], 40)), x=pf["centre"][0],
             y=pf["centre"][1], z=RUG_T, evidence=Evidence("measured", "base circle (centre, radius) and body width; height from its silhouette", 25))
    # side table with a U sculpture and a small clay knot
    st = MEAS["side_table"]
    w, d = st["x1"] - st["x0"], st["y_back"] - st["y_front"]
    cx, cy = (st["x0"] + st["x1"]) / 2, (st["y_front"] + st["y_back"]) / 2
    m.extend("Side table", F.side_table_cube(w, d, st["height"]), x=cx, y=cy, z=RUG_T,
             evidence=Evidence("measured", "front width, top depth and height", 15))
    m.extend("U sculpture", F.u_sculpture(w=200, h=210, t=58), x=cx + 30, y=cy + 30, z=st["height"] + RUG_T, yaw_deg=-8,
             evidence=Evidence("estimated", "size read against the side table", 30))
    m.extend("Clay knot", F.pretzel(size=95, tube_r=13), x=cx - 90, y=cy - 70, z=st["height"] + RUG_T, yaw_deg=20,
             evidence=Evidence("estimated", "size read against the side table", 20))
    # armchair
    ac = MEAS["armchair"]
    (xl, yl), (xr, yr) = ac["seat_front_left"], ac["seat_front_right"]
    yaw = ac["yaw_deg"]
    seat_d = 560
    nx, ny = -math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    ox, oy = (xl + xr) / 2 + nx * seat_d / 2, (yl + yr) / 2 + ny * seat_d / 2
    m.extend("Armchair", F.barrel_armchair(seat_w=ac["seat_front_width"], seat_d=seat_d, seat_h=ac["seat_top_z"], base_z=ac["base_z"],
                                           back_h=810, arm_h=690, arm_w=180), x=ox, y=oy, z=RUG_T, yaw_deg=yaw,
             evidence=Evidence("measured", f"seat front corners on the floor plane, turned {yaw:.0f} deg; back and arm heights from their rows", 40))
    m.extend("Throw pillow", F.throw_pillow(w=380, h=400, t=130), x=ox + nx * 55 + 60, y=oy + ny * 55, z=ac["seat_top_z"] + RUG_T + 2,
             yaw_deg=yaw - 12, evidence=Evidence("estimated", "size and lean read from the photo", 40))
    # the pillow leans back on the chair
    p = m.parts[-1]
    # floor lamp
    fl = MEAS["floor_lamp"]
    up, low = fl["dome_up"], fl["dome_low"]
    stem_x = fl["stem_x"]
    m.extend("Floor lamp", F.floor_lamp_two_domes(stem_x=0, stem_h=up["z"][0] + 20, up_r=(up["x"][1] - up["x"][0]) / 2, up_z=up["z"][1],
                                                  low_r=(low["x"][1] - low["x"][0]) / 2, low_z=low["z"][0],
                                                  low_dx=(low["x"][0] + low["x"][1]) / 2 - stem_x, collar=fl["collar_z"]),
             x=stem_x, y=fl["y"], z=RUG_T, evidence=Evidence("estimated", "heights and spreads measured at an assumed depth 380 mm from the wall", 60))


def big_plants(m):
    gp = MEAS["goldpot"]
    m.extend("Banana plant", PL.metal_pot(r=gp["width"] / 2, h=gp["top_z"], mouth_r=gp["width"] / 2 * 0.8), x=gp["centre"][0], y=gp["centre"][1], z=RUG_T)
    m.extend("Banana plant", traced("leaves_banana", gp["centre"][1], "banana_soil", "leaf_banana"))
    m.evidence("Banana plant", "measured", "pot measured; every visible leaf traced (base, tip, width) at the pot's depth", 60)
    sp = MEAS["snakepot"]
    m.extend("Snake plant", PL.cylinder_pot(r=sp["width"] / 2, h=sp["top_z"] + 30, band=0.55), x=sp["centre"][0], y=sp["centre"][1], z=RUG_T)
    m.extend("Snake plant", traced("blades_snake", sp["centre"][1], None, "leaf_snake", kind="sword", label="blade"))
    rng = random.Random(8)
    extra = []
    for b, tp, wpx, tilt, dy in MK["blades_snake"]:                  # a second, shorter ring of blades behind
        yy = sp["centre"][1] + dy + 70
        extra.append((P3(b[0] + rng.uniform(-25, 25), b[1], yy), P3(tp[0] + rng.uniform(-60, 60), tp[1] + rng.uniform(80, 320), yy),
                      wpx * yy / CAM.f, tilt + rng.uniform(-40, 40)))
    m.extend("Snake plant", PL.traced_plant(extra, leaf_mat="leaf_snake", kind="sword", label="blade behind"))
    m.evidence("Snake plant", "measured", "pot measured; blades traced in the photo", 40)
    st = MEAS["side_table"]
    y = WALL_Y - 330
    soil = P3(*MK["dieff_soil"], y)
    m.extend("Dieffenbachia", PL.cylinder_pot(r=170, h=380, mat="ceramic_white"), x=soil[0], y=y, z=RUG_T)
    m.extend("Dieffenbachia", traced("leaves_dieff", y, "dieff_soil", "leaf_variegated"))
    rng = random.Random(21)
    twins = []
    for b, tp, wpx, tilt, dy in MK["leaves_dieff"]:
        sb = (b[0] + rng.uniform(-30, 30), b[1] + rng.uniform(0, 40))
        st_ = (b[0] + (tp[0] - b[0]) * 0.8 + rng.uniform(-90, 90), b[1] + (tp[1] - b[1]) * 0.8 + rng.uniform(-60, 60))
        yy = y + dy + 140
        twins.append((P3(*sb, yy), P3(*st_, yy), wpx * yy / CAM.f * 1.3, tilt + rng.uniform(-30, 30)))
    m.extend("Dieffenbachia", PL.traced_plant(twins, stalk_from=P3(*MK["dieff_soil"], y + 140), leaf_mat="leaf_variegated", label="leaf behind"))
    m.evidence("Dieffenbachia", "estimated", "leaves traced in the photo; pot hidden behind the side table (guessed)", 60)


def kitchen_behind(m):
    """What the mirror shows: kitchen wall cabinets behind the camera (never seen directly)."""
    y = -2490
    for i, x in enumerate((-200, 400, 1000)):
        door = S.rounded_box(560, 330, 760, r_v=4, at=(x, y + 165, 1650))
        m.add(f"Kitchen cabinets | cabinet {i}", door, "cabinet_grey")
    m.add("Kitchen cabinets | microwave", S.rounded_box(520, 380, 300, r_v=6, at=(1650, y + 190, 1400)), "black_metal")
    m.evidence("Kitchen cabinets", "guessed", "only seen in the mirror; placed so the reflection reads like the photo", None)


def build():
    materials()
    m = Model("Living room (photo by Spacejoy, Unsplash)")
    m.sources = [{"file": MEAS["photo"], "author": "Spacejoy", "site": "Unsplash", "licence": "Unsplash License",
                  "url": "https://unsplash.com/photos/IH7wPsjwomc"}]
    room(m); floor_boards(m); rug(m)
    top_z, y_front, d = sideboard(m)
    on_top(m, top_z, y_front, d)
    wall_pieces(m); floor_objects(m); big_plants(m); kitchen_behind(m)
    from cadanything.knownsize import ScaleResult  # noqa: F401
    m.notes += [f"Camera {C['height_mm']:.0f} mm above the floor, focal {C['f_px']:.0f} px, pitch {C['pitch_deg']:.2f} deg: see measure.py.",
                "Scale (camera height) from typical sizes: " + MEAS["scale_H"].split("\n")[2],
                "Focal length: " + MEAS["scale_f"].split("\n")[2]]
    return m


DRAWINGS = {
    "Sideboard": ("LR-001", {"notes": ["Width, height, stiles and leg rows measured in the photo.",
                                                                    "Depth from the rows of its front and back feet."],
                             "finish": {"brass": "brass tube", "cane": "cane webbing", "black_top": "black lacquer", "dark": "dark stain"}}),
    "Armchair": ("LR-002", {"notes": ["Seat front corners measured on the floor plane; seat height 435 measured.",
                                      "Back and arm heights from their rows; channel count read from the photo."],
                            "finish": {"velvet_orange": "orange velvet", "black_metal": "black swivel base"}}),
    "Pouf": ("LR-003", {"notes": ["Base ring: a circle fitted to its lower arc (it also gave the focal length)."],
                        "finish": {"boucle_white": "white boucle", "brass": "brass ring"}}),
    "Planter shelf": ("LR-004", {"notes": ["Half-moon planter: chord and lowest point measured; depth typical."],
                                 "finish": {"brass_satin": "satin brass", "soil": "soil"}}),
    "Side table": ("LR-005", {"notes": ["Front width, top depth and height measured."], "finish": {"marble_gold": "marble, gold leaf"}}),
    "Floor lamp": ("LR-006", {"notes": ["Heights measured at an assumed depth 380 mm from the wall."],
                              "finish": {"white_dome": "white metal", "brass": "brass", "copper": "copper", "black_metal": "black"}}),
}


def outputs(m, out):
    """STEP, GLB, evidence table, consistency check and drawings of the main pieces."""
    from cadanything.check import check
    from cadanything.drawing import draw
    from cadanything.mesh import export
    out.mkdir(exist_ok=True)
    (out / "evidence.md").write_text(m.evidence_markdown(), encoding="utf-8")
    rep = check(m, skip=r"^(Room|Floor|Kitchen cabinets)$", wall_mounted=r"(Mirror|Planter shelf|String of pearls|Shelf banana)",
                allow=[("String of pearls", "Planter shelf"), ("Shelf banana plant", "Planter shelf")])
    (out / "check.txt").write_text(rep["text"] + "\n", encoding="utf-8")
    print(rep["text"])
    export(m, out / "living-room.step"); export(m, out / "living-room.glb")
    d = out / "drawings"; d.mkdir(exist_ok=True)
    for obj, (num, cfg) in DRAWINGS.items():
        for ext in ("pdf", "png"):
            draw(m.object_model(obj), d / f"{num}_{obj.lower().replace(' ', '-')}.{ext}", title=obj, number=num, cfg=cfg, date=DATE)
    print("drawings:", len(DRAWINGS))


if __name__ == "__main__":
    import time
    t = time.time()
    m = build()
    print(f"{len(m.parts)} parts, {len(m.objects())} objects in {time.time() - t:.1f} s")
    outputs(m, HERE / "out")
    print(f"done in {time.time() - t:.0f} s")
