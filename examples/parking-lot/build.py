"""Parking lot from a text description: every statement of description.md becomes a parameter with its evidence.

    python examples/parking-lot/build.py        # -> out/ : brief.md, evidence.md, check.txt, STEP, GLB, drawings

There is no photo here. A size is "stated" when the brief gives it (with its statement number), "typical" when it
comes from the known-size catalogue (with its range and source), and "guessed" when neither does. Stated sizes are
checked against the catalogue: a brief can ask for something unusual, and the model should say so.
Coordinates: mm; x along the row of bays (east), y from the aisle toward the kerb (north), z up; the bays' front
line is y = 0 and the kerb face y = 5000.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import cadquery as cq                                                  # noqa: E402
from cadanything import shapes as S                                    # noqa: E402
from cadanything.knownsize import Catalogue                            # noqa: E402
from cadanything.materials import define                               # noqa: E402
from cadanything.model import Model                                    # noqa: E402
import scenery as SITE                                                 # noqa: E402

# sizes the catalogue does not hold yet (typical, with their sources); kept here so the example is self-contained
EXTRA = {
    "aisle_two_way_90deg": {"kind": "typical", "value": 6500, "lo": 6000, "hi": 7000,
                            "source": "aisle for 90 deg bays: UK guidance 6.0 m, German EAR 6.5 m for 2.5 m bays"},
    "access_zone_width": {"kind": "typical", "value": 1200, "lo": 1200, "hi": 1500,
                          "source": "hatched transfer zone beside an accessible bay: 1.2 m (BS 8300, many EU codes)"},
    "kerb_upstand": {"kind": "typical", "value": 125, "lo": 100, "hi": 150, "source": "road kerb upstand 100-150 mm"},
    "line_width_bay": {"kind": "typical", "value": 100, "lo": 75, "hi": 150, "source": "bay markings 75-150 mm"},
    "wheel_stop_length": {"kind": "typical", "value": 1800, "lo": 1500, "hi": 1830, "source": "precast wheel stops"},
    "wheel_stop_height": {"kind": "typical", "value": 100, "lo": 90, "hi": 150, "source": "precast wheel stops"},
    "wheel_stop_depth": {"kind": "typical", "value": 150, "lo": 120, "hi": 200, "source": "precast wheel stops"},
    "c_segment_length": {"kind": "typical", "value": 4260, "lo": 4150, "hi": 4400, "source": "five-door C-segment hatchbacks 2015-2025"},
    "c_segment_width": {"kind": "typical", "value": 1800, "lo": 1750, "hi": 1830, "source": "the same, without mirrors"},
    "c_segment_height": {"kind": "typical", "value": 1460, "lo": 1420, "hi": 1520, "source": "the same"},
    "c_segment_front_overhang": {"kind": "typical", "value": 880, "lo": 820, "hi": 950, "source": "the same"},
    "c_segment_track": {"kind": "typical", "value": 1540, "lo": 1480, "hi": 1600, "source": "the same"},
    "pay_machine": {"kind": "typical", "value": 1650, "lo": 1500, "hi": 1800, "source": "pay-and-display machines, height"},
    "thermoplastic_thickness": {"kind": "typical", "value": 3, "lo": 2, "hi": 4, "source": "thermoplastic road markings"},
}
CAT = Catalogue.default(EXTRA)

P = {}          # name -> dict(value, status, basis, error)


def stated(name, value, statement, check=None):
    """A size the brief gives. check: a catalogue key it should agree with (reported, never changed)."""
    row = {"value": value, "status": "stated", "basis": statement, "error": 0}
    if check:
        it = CAT[check]
        ok = it["lo"] <= value <= it["hi"]
        row["check"] = f"{check}: typical {it['value']} ({it['lo']}-{it['hi']}), {'inside' if ok else 'OUTSIDE'} the range"
    P[name] = row
    return value


def typical(name, key):
    it = CAT[key]
    P[name] = {"value": it["value"], "status": "typical", "basis": f"{key} ({it['lo']}-{it['hi']}): {it.get('source', '')}",
               "error": (it["hi"] - it["lo"]) / 2}
    return it["value"]


def guessed(name, value, why, err):
    P[name] = {"value": value, "status": "guessed", "basis": why, "error": err}
    return value


# ------------------------------------------------------------------------------- the brief, statement by statement
N_BAYS = stated("bays", 6, "S1: six bays in one row")
BAY_W = stated("bay_width", 2500, "S2: 2.50 m wide, to line centres", "parking_bay_width")
BAY_L = stated("bay_length", 5000, "S2: 5.00 m long", "parking_bay_length")
ACCESS = stated("access_zone", 1200, "S3: 1.20 m hatched access zone east of bay 1", "access_zone_width")
AISLE = stated("aisle_width", 6000, "S4: aisle 6.00 m, two-way", "aisle_two_way_90deg")
LINE_W = stated("line_width", 100, "S5: white thermoplastic lines 100 mm", "line_width_bay")
LINE_T = typical("line_thickness", "thermoplastic_thickness")
HATCH_DEG = stated("hatch_angle", 45, "S5: diagonal stripes at 45 deg")
KERB_W = stated("kerb_width", 150, "S6: granite kerb 150 mm wide")
KERB_H = stated("kerb_height", 150, "S6: 150 mm high", "kerb_upstand")
STOP_L = stated("wheel_stop_length", 1800, "S7: wheel stops 1.80 m long", "wheel_stop_length")
STOP_GAP = stated("wheel_stop_from_kerb", 800, "S7: kerb-side face 0.80 m from the kerb")
STOP_H = typical("wheel_stop_height", "wheel_stop_height")
STOP_D = typical("wheel_stop_depth", "wheel_stop_depth")
PLANTER = stated("planter_size", 1200, "S8: planters 1.20 m square")
PLANTER_H = stated("planter_height", 600, "S8: 0.60 m high")
LAMP_H = stated("lamp_height", 6000, "S9: lamp post 6.0 m, east end of the row, on the verge")
PAY_H = typical("pay_machine_height", "pay_machine")
TYRE = "205/55 R16"
P["tyre"] = {"value": TYRE, "status": "stated", "basis": "S11: 205/55 R16 tyres (tyre catalogues; 205/50 R17 on some trims)", "error": 0}
CAR_BAY = stated("car_bay", 3, "S11: the car in bay 3, parked backwards against the wheel stop")
# S11 names the car: a 2009 Citroën C4 five-door (first generation, 2008 facelift). Its sizes are manufacturer data
# as listed by CarExpert, Parkers, CarsGuide and autoevolution (URLs in the README); checked against the C-segment ranges.
MAKER = "manufacturer data (CarExpert, Parkers, CarsGuide)"
CAR_L = stated("car_length", 4275, f"S11, {MAKER}; CarsGuide lists 4260 for one variant", "c_segment_length")
CAR_W = stated("car_width", 1773, f"S11, {MAKER}, without mirrors", "c_segment_width")
CAR_H = stated("car_height", 1456, f"S11, {MAKER} (1456-1471 by variant)", "c_segment_height")
CAR_WB = stated("car_wheelbase", 2608, f"S11, {MAKER}: 2608 in every listing", "car_wheelbase_compact")
CAR_TRF = stated("car_track_front", 1500, "S11, listings differ (1497-1505): 1500 used", "c_segment_track")
CAR_TRR = stated("car_track_rear", 1505, "S11, listings differ (1501-1510): 1505 used", "c_segment_track")
P["car_front_overhang"] = {"value": 950, "status": "stated", "error": 0,
                           "basis": "S11, auto-data.net and automoli.com: front overhang 950, rear 717 (C4 I hatchback, phase II)"}
CAR_FO = 950.0
HEDGE_H = stated("hedge_height", 1000, "S13: clipped hedge 1.0 m high")
HEDGE_D = stated("hedge_depth", 800, "S13: 0.8 m deep")
FACADE_Y = stated("facade_from_kerb", 4000, "S14: facade 4.0 m behind the kerb")
FACADE_H = guessed("facade_height", 7600, "S14 says two storeys: 2 x 3.4 m + parapet, guessed", 600)
WIN = guessed("window_size", (1400, 1500), "S14 says a row of windows per floor: size and count guessed", 300)
ASPHALT_T = guessed("asphalt_depth", 60, "not in the brief (surface course only is modelled)", 20)
VERGE_W = guessed("verge_width", 1500, "not in the brief: 'a grass verge' behind the kerb (the hedge stands on its far edge)", 500)
FOOTWAY_W = guessed("footway_width", 2000, "not in the brief: the planters 'across the aisle' need somewhere to stand", 500)
TREE_H = guessed("tree_height", 3600, "not in the brief: 'a small tree'", 800)
CROWN_D = guessed("tree_crown", 2200, "not in the brief", 600)

# derived layout
LINES_X = [0.0, BAY_W, BAY_W + ACCESS] + [BAY_W + ACCESS + k * BAY_W for k in range(1, N_BAYS)]
ROW_LEN = LINES_X[-1]
BAY_X = [(LINES_X[0] + LINES_X[1]) / 2] + [(LINES_X[k] + LINES_X[k + 1]) / 2 for k in range(2, len(LINES_X) - 1)]
X0, X1 = -1000.0, ROW_LEN + 1000.0                   # ends of the paved area (guessed, 1 m past the end lines)
KERB_Y = BAY_L                                       # the kerb face
STOP_FACE = KERB_Y - STOP_GAP                        # the stop's kerb-side face


def materials():
    define("asphalt", "concrete", (62, 62, 64), rgb2=(38, 38, 40), rough=0.93, scale_mm=35)
    define("line_paint", "plastic", (236, 236, 230), rough=0.7)
    define("granite", "terrazzo", (150, 148, 146), rgb2=(96, 94, 92), rough=0.6, chip_mm=6, chip_share=0.35)
    define("grass", "concrete", (88, 118, 58), rgb2=(64, 92, 40), rough=0.95, scale_mm=60)
    define("paving", "concrete", (176, 170, 160), rgb2=(150, 144, 136), rough=0.85, scale_mm=400)
    define("precast", "concrete", (184, 180, 172), rgb2=(160, 156, 150), rough=0.85, scale_mm=200)
    define("planter_concrete", "concrete", (168, 164, 156), rgb2=(140, 136, 130), rough=0.8, scale_mm=500)
    define("soil", "concrete", (70, 52, 38), rgb2=(50, 38, 28), rough=0.95, scale_mm=60)
    define("bark", "wood", (92, 72, 56), rgb2=(66, 50, 38), rough=0.9, scale_mm=60, grain_dir="z")
    for k, rgb in zip("abcd", ((52, 86, 36), (66, 100, 42), (44, 74, 30), (78, 108, 46))):
        define(f"leaf_{k}", "leaf", rgb, rgb2=tuple(min(255, int(c * 1.25)) for c in rgb), rough=0.6)
    define("render_wall", "plaster", (214, 206, 190), rough=0.9)
    define("plinth_stone", "concrete", (128, 124, 118), rgb2=(104, 100, 96), rough=0.8, scale_mm=300)
    define("frame_grey", "metal", (70, 74, 78), rough=0.4)
    define("window_glass", "glass", (150, 170, 180), rough=0.0)
    define("lamp_grey", "metal", (96, 100, 104), rough=0.45)
    define("lamp_inner", "metal", (200, 202, 206), rough=0.3)                # headlamp reflectors behind the clear lens
    define("lamp_lens", "frosted", (240, 240, 236), rough=0.3)
    define("pay_body", "plastic", (36, 74, 120), rough=0.35)
    define("pay_panel", "brushed", (180, 182, 186), rough=0.3)
    define("screen", "screen", (14, 16, 20), rough=0.1)
    define("car_paint", "plastic", (95, 97, 101), rough=0.4)    # mid-grey satin, dielectric (a metallic BSDF read as chrome), no clear coat
    define("lens_headlamp", "glass", (232, 236, 240), rough=0.03)
    define("lens_amber", "glass", (255, 150, 40), rough=0.05)
    define("grille_mesh", "plastic", (16, 16, 18), rough=0.5)
    define("underbody", "plastic", (30, 30, 32), rough=0.8)
    define("glass_tint", "glass", (140, 155, 160), rough=0.03)                 # a grey-green tint: the cabin shows through it, faintly
    define("cabin_dark", "plastic", (16, 16, 18), rough=0.8)
    define("tyre_rubber", "rubber", (26, 26, 28), rough=0.8)
    define("wheel_alloy", "brushed", (196, 198, 202), rough=0.25)
    define("brake_steel", "metal", (120, 120, 124), rough=0.45)
    define("calliper", "plastic", (40, 40, 44), rough=0.4)
    define("chrome", "metal", (230, 232, 236), rough=0.06)
    define("lens_clear", "glass", (240, 244, 248), rough=0.0)
    define("lens_red", "glass", (200, 20, 24), rough=0.02)
    define("lamp_red", "plastic", (150, 10, 14), rough=0.2)
    define("trim_dark", "plastic", (26, 26, 28), rough=0.55)
    define("trim_black_gloss", "plastic", (12, 12, 14), rough=0.08)
    define("gap_dark", "plastic", (8, 8, 8), rough=0.9)
    define("plate_white", "plastic", (238, 238, 234), rough=0.5)


def ev(m, obj, status, basis, err=None):
    m.evidence(obj, status, basis, err)


def pavement(m):
    y_south = -AISLE
    m.add("Lot | asphalt", S.bx(X0, X1, y_south, KERB_Y, -ASPHALT_T, 0), "asphalt")
    ev(m, "Lot", "stated", f"S12 asphalt over bays and aisle; S2 bays {BAY_L:.0f} long, S4 aisle {AISLE:.0f}; "
       f"ends 1 m past the end lines and {ASPHALT_T:.0f} mm depth guessed", 0)
    # lines: bay lines from the front line to the kerb, plus the access zone's hatching
    lines = None
    for x in LINES_X:
        b = S.bx(x - LINE_W / 2, x + LINE_W / 2, 0, KERB_Y, 0, LINE_T)
        lines = b if lines is None else lines.union(b)
    m.add("Markings | bay lines", lines, "line_paint")
    xa, xb = BAY_W + LINE_W / 2, BAY_W + ACCESS - LINE_W / 2
    zone = S.bx(xa, xb, 0, KERB_Y, 0, LINE_T)
    step = 400.0
    hatch = None
    L = math.hypot(ACCESS, KERB_Y) + 400
    for k in range(int((KERB_Y + ACCESS) / step) + 2):
        y0 = -ACCESS + k * step
        bar = (cq.Workplane("XY").box(L, LINE_W, LINE_T, centered=(False, True, False))
               .rotate((0, 0, 0), (0, 0, 1), HATCH_DEG).translate((xa, y0, 0)))
        piece = bar.intersect(zone)
        if piece.val().isValid() and piece.val().Volume() > 1:
            hatch = piece if hatch is None else hatch.union(piece)
    m.add("Markings | access zone hatching", hatch, "line_paint")
    ev(m, "Markings", "stated", f"S5: {LINE_W:.0f} mm white lines to bay centres (S2, S3), hatching at {HATCH_DEG} deg every "
       f"{step:.0f} mm (pitch guessed); {LINE_T} mm thickness typical", 0)
    # kerbs, verge, footway
    m.add("Kerb | north", S.safe_chamfer(S.bx(X0, X1, KERB_Y, KERB_Y + KERB_W, -150, KERB_H), ">Z and <Y", 25), "granite")
    m.add("Kerb | south", S.safe_chamfer(S.bx(X0, X1, y_south - KERB_W, y_south, -150, KERB_H), ">Z and >Y", 25), "granite")
    ev(m, "Kerb", "stated", f"S6: {KERB_W:.0f} wide, {KERB_H:.0f} high (the south kerb: the same, guessed); 150 mm "
       "foundation guessed", 0)
    m.add("Verge | grass", S.bx(X0, X1, KERB_Y + KERB_W, KERB_Y + KERB_W + VERGE_W, -150, KERB_H - 10), "grass")
    ev(m, "Verge", "guessed", f"S6 says a grass verge; its width {VERGE_W:.0f} mm is guessed", 500)
    m.add("Footway | paving", S.bx(X0, X1, y_south - KERB_W - FOOTWAY_W, y_south - KERB_W, -150, KERB_H), "paving")
    ev(m, "Footway", "guessed", f"a {FOOTWAY_W:.0f} mm paved strip for the planters (S8 places them across the aisle)", 500)


def hedge_and_facade(m):
    y0 = KERB_Y + KERB_W + VERGE_W - HEDGE_D
    for lb, s, mat in SITE.hedge(X0 + 300, X1 - 300, y0, HEDGE_D, HEDGE_H, KERB_H - 10, seed=7):
        m.add(f"Hedge | {lb}", s, mat)
    ev(m, "Hedge", "stated", f"S13: {HEDGE_H:.0f} high, {HEDGE_D:.0f} deep, on the verge's far edge; its leaves modelled", 0)
    yf = KERB_Y + FACADE_Y
    m.add("Building | footpath", S.bx(X0 - 2000, X1 + 2000, KERB_Y + KERB_W + VERGE_W, yf, -150, KERB_H - 10), "paving")
    for lb, s, mat in SITE.facade(X0 - 2000, X1 + 2000, yf, FACADE_H, 2, WIN[0], WIN[1], 10, 900, z0=KERB_H - 10):
        m.add(f"Building | {lb}", s, mat)
    ev(m, "Building", "stated", f"S14: rendered facade {FACADE_Y:.0f} behind the kerb; its height ({FACADE_H:.0f}), windows "
       f"({WIN[0]} x {WIN[1]}, ten a floor) and the footpath in front guessed", 600)


def wheel_stops(m):
    for i, xc in enumerate(BAY_X):
        s = S.bx(xc - STOP_L / 2, xc + STOP_L / 2, STOP_FACE - STOP_D, STOP_FACE, 0, STOP_H)
        s = S.safe_chamfer(s, ">Z", 25)
        m.add(f"Wheel stops | bay {i + 1}", s, "precast")
    ev(m, "Wheel stops", "stated", f"S7: {STOP_L:.0f} long, kerb-side face {STOP_GAP:.0f} from the kerb; height {STOP_H} and "
       f"depth {STOP_D} typical", 0)


def planters(m):
    y = -AISLE - KERB_W - FOOTWAY_W / 2
    for i, x in enumerate((ROW_LEN * 0.17, ROW_LEN * 0.5, ROW_LEN * 0.83)):
        z0 = KERB_H
        box = S.bx(x - PLANTER / 2, x + PLANTER / 2, y - PLANTER / 2, y + PLANTER / 2, z0, z0 + PLANTER_H)
        inner = S.bx(x - PLANTER / 2 + 60, x + PLANTER / 2 - 60, y - PLANTER / 2 + 60, y + PLANTER / 2 - 60, z0 + 120, z0 + PLANTER_H + 1)
        coping = S.bx(x - PLANTER / 2 - 25, x + PLANTER / 2 + 25, y - PLANTER / 2 - 25, y + PLANTER / 2 + 25, z0 + PLANTER_H - 60, z0 + PLANTER_H)
        coping = coping.cut(S.bx(x - PLANTER / 2 + 60, x + PLANTER / 2 - 60, y - PLANTER / 2 + 60, y + PLANTER / 2 - 60, z0, z0 + PLANTER_H + 1))
        m.add(f"Planter {i + 1} | box", box.cut(inner), "planter_concrete")
        m.add(f"Planter {i + 1} | coping", coping, "precast")
        m.add(f"Planter {i + 1} | soil", S.bx(x - PLANTER / 2 + 60, x + PLANTER / 2 - 60, y - PLANTER / 2 + 60, y + PLANTER / 2 - 60,
                                            z0 + 120, z0 + PLANTER_H - 50), "soil")
        for lb, s, mat in SITE.tree(x, y, z0 + PLANTER_H - 50, z0 + 120, TREE_H, CROWN_D, seed=i + 3):
            m.add(f"Tree {i + 1} | {lb}", s, mat)
        ev(m, f"Planter {i + 1}", "stated", f"S8: {PLANTER:.0f} square, {PLANTER_H:.0f} high; walls 60 mm and spacing along the "
           "row guessed", 0)
        ev(m, f"Tree {i + 1}", "guessed", f"'a small tree' (S8): {TREE_H:.0f} mm high, crown {CROWN_D:.0f} mm, all guessed", 800)


def lamp_and_pay(m):
    x, y = ROW_LEN + 600, KERB_Y + KERB_W + (VERGE_W - HEDGE_D) / 2      # in front of the hedge
    z0 = KERB_H - 10
    m.add("Lamp post | base plate", S.bx(x - 160, x + 160, y - 160, y + 160, z0, z0 + 20), "lamp_grey")
    m.add("Lamp post | pole", S.lathe([(70, 0), (70, 300), (46, LAMP_H - z0 - 20), (0.1, LAMP_H - z0 - 20)], at=(x, y, z0 + 20)), "lamp_grey")
    top = LAMP_H
    arm = S.tube([(x, y, top - 60), (x, y - 500, top + 60), (x, y - 1100, top + 80)], 30)
    m.add("Lamp post | arm", arm, "lamp_grey")
    m.add("Lamp post | head", S.rounded_box(320, 640, 90, r_v=40, at=(x, y - 1300, top + 30)), "lamp_grey")
    m.add("Lamp post | lens", S.rounded_box(260, 560, 12, r_v=30, at=(x, y - 1300, top + 18)), "lamp_lens")
    ev(m, "Lamp post", "stated", f"S9: {LAMP_H:.0f} high at the east end of the row on the verge; arm, head and pole "
       "taper guessed", 0)
    # pay machine: next to the lamp post, facing the aisle (-y)
    px, py = ROW_LEN - 400, KERB_Y + KERB_W + 450
    m.add("Pay machine | plinth", S.bx(px - 260, px + 260, py - 200, py + 200, z0, z0 + 80), "precast")
    m.add("Pay machine | body", S.rounded_box(460, 340, PAY_H - 80, r_v=40, at=(px, py, z0 + 80)), "pay_body")
    m.add("Pay machine | hood", S.rounded_box(520, 420, 60, r_v=30, at=(px, py - 30, z0 + PAY_H)), "pay_body")
    m.add("Pay machine | panel", S.bx(px - 180, px + 180, py - 176, py - 170, z0 + 700, z0 + 1450), "pay_panel")
    m.add("Pay machine | screen", S.bx(px - 120, px + 120, py - 180, py - 176, z0 + 1150, z0 + 1380), "screen")
    ev(m, "Pay machine", "typical", f"next to the lamp post, facing the aisle (S10); {PAY_H} mm high (typical), "
       "460 x 340 footprint guessed", 100)


def _cached(name, key_src, fn):
    import hashlib
    import pickle
    key = hashlib.sha1(key_src).hexdigest()[:16]
    f = HERE / ".cache" / f"{name}_{key}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    out = fn()
    f.parent.mkdir(exist_ok=True)
    f.write_bytes(pickle.dumps(out))
    return out


def measure_car(parts):
    """Length, width (without and with mirrors), height and body clearance of the built car, from its tessellation."""
    import numpy as np
    from cadanything.mesh import triangles
    V, Vw, Vb = [], [], []
    for lb, s, _ in parts:
        if lb.startswith("interior"):
            continue
        v, _ = triangles(s, 1.0, 0.3)
        if not len(v):
            continue
        V.append(v)
        if "mirror" not in lb:
            Vw.append(v)
        if lb.startswith("body") and "mirror" not in lb:
            Vb.append(v)
    A, Bw, Bb = np.vstack(V), np.vstack(Vw), np.vstack(Vb)
    return {"length": float(np.ptp(A[:, 0])), "width_without_mirrors": float(np.ptp(Bw[:, 1])),
            "width_with_mirrors": float(np.ptp(A[:, 1])), "height": float(A[:, 2].max()),
            "body_bottom": float(Bb[:, 2].min()), "front": float(A[:, 0].max()), "rear": float(A[:, 0].min()),
            "shell_length": float(np.ptp(Bb[:, 0])), "shell_width": float(np.ptp(Bb[:, 1]))}


def car_parts():
    """The car in its own frame (x forward, y left, z up, origin on the ground under the rear axle's centre), as
    [(label, shape, material)] with labels grouped by their first word (body, glass, lamp, trim, underbody, the wheel
    parts with their corner, interior), and info with the sizes. Body, wheels and interior are cached separately.
    Every part is a closed solid (c4solid.py builds the body on the design lines of c4lines.py)."""
    import c4solid as CS                                              # noqa: F401
    import c4_wheels as CW                                            # noqa: F401
    import c4_interior as CI                                          # noqa: F401  (defines the interior materials)
    src = lambda *names: b"".join((HERE / n).read_bytes() for n in names)
    key = src("c4solid.py", "c4lines.py", "c4_wheels.py", "c4_interior.py") + repr((CAR_L, CAR_W, CAR_H, CAR_WB, CAR_FO, CAR_TRF,
                                                                                 CAR_TRR, TYRE, "measure_car v2")).encode()
    parts, meas, binfo, D, trimmed = _cached("c4car", key, _car_parts)       # (materials are not in the key: they are set at render)
    rim_d = 16 * 25.4
    info = {"length": CAR_L, "width": CAR_W, "height": CAR_H, "wheelbase": CAR_WB, "track_front": CAR_TRF, "track_rear": CAR_TRR,
            "track": (CAR_TRF + CAR_TRR) / 2, "tyre": TYRE, "tyre_d": D, "tyre_w": 205.0, "rim_d": rim_d,
            "front_overhang": CAR_FO, "rear_overhang": CAR_L - CAR_WB - CAR_FO, "clearance": round(meas["body_bottom"]),
            "measured": meas, "body": binfo, "mirror_width": meas["width_with_mirrors"], "interior_trimmed": trimmed}
    return parts, info


def _car_parts():
    """Body (cached), wheels and interior (cached), the interior kept inside the body, and the whole car measured."""
    import c4solid as CS
    import c4_wheels as CW
    import c4_interior as CI
    src = lambda *names: b"".join((HERE / n).read_bytes() for n in names)

    def make_body():
        parts, info = CS.body_parts()
        return [(lb, s.val() if hasattr(s, "val") else s, m) for lb, s, m in parts], info
    body, binfo = _cached("c4solid", src("c4solid.py", "c4lines.py"), make_body)
    D = CW.tyre_diameter(TYRE)
    D = D[0] if isinstance(D, tuple) else D
    wheels = []
    for x, tr, front in ((0.0, CAR_TRR, False), (CAR_WB, CAR_TRF, True)):
        for s in (1, -1):
            corner = f"{'front' if front else 'rear'} {'left' if s > 0 else 'right'}"
            for lb, shp, mat in CW.wheel_assembly(side=s, front=front, tyre_code=TYRE, rim_in=16, suspension=True):
                sh = shp.val() if hasattr(shp, "val") else shp
                wheels.append((f"{lb} {corner}", sh.translate(cq.Vector(x, s * tr / 2, D / 2)), mat))
    inner = _cached("c4interior", src("c4_interior.py") + b"300",
                    lambda: [(lb, s.val() if hasattr(s, "val") else s, m) for lb, s, m in
                             CI.interior(wheelbase=CAR_WB, width=CAR_W, height=CAR_H, floor_z=300.0)])
    # the interior's flat roof lining is drawn for a flat roof; the body has a headliner that follows this roof
    interior = [(lb if lb.startswith("interior ") else f"interior {lb}", s, m) for lb, s, m in inner if "roof lining" not in lb]
    interior, trimmed = CS.fit_interior(interior)
    parts = body + wheels + interior
    return parts, measure_car(parts), binfo, D, trimmed


def the_car(m):
    parts, info = car_parts()
    CAR_PARTS[:] = [(parts, info)]
    R = info["tyre_d"] / 2
    # backwards against the stop: the rear tyre touches the stop's aisle-side top edge
    reach = math.sqrt(R ** 2 - (R - STOP_H) ** 2)
    y_axle = STOP_FACE - STOP_D - reach
    x = BAY_X[CAR_BAY - 1]
    m.extend("Car", parts, x=x, y=y_axle, z=0.0, yaw_deg=-90.0)
    rear_bumper = y_axle + info["rear_overhang"]
    front_bumper = y_axle - (CAR_WB + CAR_FO)
    side_gap = (BAY_W - LINE_W - CAR_W) / 2
    INFO.update({"tyre_d": info["tyre_d"], "rim_d": info["rim_d"], "axle_y": y_axle, "rear_clear_of_kerb": KERB_Y - rear_bumper,
                 "front_inside_bay": front_bumper, "door_gap_each_side": side_gap, "rear_overhang": info["rear_overhang"],
                 "stop_reach": reach, "measured": info["measured"]})
    ev(m, "Car", "stated", f"S11: a 2009 Citroën C4 five-door, bay {CAR_BAY}, backwards; length, width, height, wheelbase and "
       f"tracks: {MAKER}; {TYRE} tyres (diameter {info['tyre_d']:.1f} mm computed); overhang split estimated; body shape "
       "built from sourced features (README), no badges", 40)


INFO = {}
CAR_PARTS = []


def build():
    materials()
    m = Model("Parking lot")
    pavement(m)
    hedge_and_facade(m)
    wheel_stops(m)
    planters(m)
    lamp_and_pay(m)
    the_car(m)
    return m


def brief_table():
    L = ["# What the brief fixed, and what it left open", "",
         "| parameter | value | evidence | basis | check against known sizes |", "|---|---|---|---|---|"]
    for k, r in P.items():
        L.append(f"| {k} | {r['value']} | {r['status']} | {r['basis']} | {r.get('check', '')} |")
    L += ["", "## Consequences computed from them", ""]
    L += [f"- tyre {TYRE}: outside diameter **{INFO['tyre_d']:.1f} mm** (rim {INFO['rim_d']:.1f} mm + 2 x 55 % of 205 mm)",
          f"- the rear tyre meets the wheel stop {INFO['stop_reach']:.0f} mm behind its axle, so the rear axle stands at "
          f"y = {INFO['axle_y']:.0f} mm",
          f"- rear bumper to kerb: **{INFO['rear_clear_of_kerb']:.0f} mm** clear (rear overhang {INFO['rear_overhang']:.0f} mm)",
          f"- front bumper {INFO['front_inside_bay']:.0f} mm inside the bay's front line",
          f"- door space beside the car: **{INFO['door_gap_each_side']:.0f} mm** each side, inside the lines",
          f"- row length {LINES_X[-1]:.0f} mm between the outer line centres"]
    return "\n".join(L) + "\n"


DRAWINGS = {"Car": ("PL-002", {"front": "+x"})}


def outputs(m, out):
    from cadanything.check import check
    from cadanything.drawing import draw
    from cadanything.mesh import export
    out.mkdir(exist_ok=True)
    (out / "brief.md").write_text(brief_table(), encoding="utf-8")
    (out / "evidence.md").write_text(m.evidence_markdown(), encoding="utf-8")
    rep = check(m, floor=r"^(Lot|Kerb|Verge|Footway|Building)\b", wall_mounted=r"^$",
                allow=[("Car", "Wheel stops")] + [(f"Planter {i}", f"Tree {i}") for i in (1, 2, 3)], spacing_mm=12)
    (out / "check.txt").write_text(rep["text"] + "\n", encoding="utf-8")
    print(rep["text"])
    export(m, out / "parking-lot.step"); export(m, out / "parking-lot.glb")
    d = out / "drawings"; d.mkdir(exist_ok=True)
    import plan
    plan.main(m, sys.modules[__name__])                # PL-001: the site plan at 1:100 with the brief's sizes
    # the car's drawing set is made by c4_drawings.py
    print("drawings: 2")


if __name__ == "__main__":
    import time
    t = time.time()
    m = build()
    print(f"{len(m.parts)} parts, {len(m.objects())} objects in {time.time() - t:.1f} s")
    print(brief_table())
    outputs(m, HERE / "out")
    print(f"done in {time.time() - t:.0f} s")
