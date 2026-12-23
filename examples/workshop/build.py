"""Workshop: the CAD model, built from measurements.json (made by measure.py) and the SAM 3 outlines.

    python examples/workshop/build.py            # -> out/ : STEP, GLB, evidence.md, check.txt, drawings

Every hole of the pegboards sits on the fitted grid; every tool on them is its own outline back-projected onto the
board and extruded; cans and bottles are turned from their outline at the depth where they stand. What the photo
cannot give (thicknesses, depths of boxes, the floor, the ceiling) is typical or guessed, and the evidence says so.
Coordinates: mm, camera at the origin of x and y, 1.64 m above the floor, looking along +y at the wall; x right.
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
from cadanything.camera import Camera                                       # noqa: E402
from cadanything.frommask import (rasterise, colour_split, extrude_on_plane, lathe_standing, lathe_at_depth,  # noqa: E402
                                  box_standing, plane_coords, rounded_extrusion, crop_of)
from cadanything.materials import define, get as get_mat                    # noqa: E402
from cadanything.model import Model, Evidence, place                        # noqa: E402

MEAS = json.loads((HERE / "measurements.json").read_text(encoding="utf-8"))
W, H = MEAS["size"]
C = MEAS["camera"]
CAM = Camera.look(C["pos"], C["heading"], C["pitch"], C["f"], W, H, C["roll"])
PITCH = MEAS["pitch_mm"]
WALL_Y = MEAS["wall_y"]
B = MEAS["bench"]
PAN = MEAS["panels"]
MK = MEAS["marks"]
PHOTO = HERE / "source" / MEAS["photo"]
IMG = cv2.cvtColor(cv2.imread(str(PHOTO)), cv2.COLOR_BGR2RGB)
INST = MEAS["instances"]
ROOM = {"x_left": -1634, "x_right": 1150, "ceiling": 2500}      # left: corner seen on the back wall; right: guessed
                                                                # (the shelf runs out past the corner seen at u 4174)
BOARD_T = 12.0
HOLES = {}                       # panel -> number of holes drilled
BOARD_EXT = {}                   # board -> (x left, x right, z bottom, z top), filled by pegboards()

# outline-to-solid rules for things on the boards: thickness (mm), distance in front of the board (hook), colours
FLAT = {"pliers": (14, 10, 2), "wrench": (6, 10, 1), "screwdriver": (26, 8, 2), "tool": (12, 10, 2), "clamp": (16, 12, 2),
        "c-clamp": (16, 12, 2), "chainring": (5, 30, 2), "cardboard box": (28, 6, 1), "box": (28, 6, 1),
        "product package": (24, 6, 1), "sheet of paper": (0.4, 0.5, 1), "padlock": (20, 10, 1), "plastic crate": (70, 1, 1),
        "spray can": (55, 8, 1), "tape roll": (48, 10, 1), "electronic device": (30, 6, 1), "metal rod": (12, 10, 1),
        "radio": (60, 6, 1), "fire extinguisher": (70, 8, 2), "cup": (60, 6, 1), "bottle": (60, 6, 1), "can": (55, 6, 1),
        "pipe": (30, 12, 1)}
ROUND = {"spray can", "bottle", "cup", "can", "tape roll", "jar"}
STAND_BOX_DEPTH = {"cardboard box": 90, "box": 90, "radio": 220, "electronic device": 120, "product package": 60,
                   "plastic crate": 160, "padlock": 30, "electric drill": 220, "power strip": 60, "towel": 30}


def panel_frame(p):
    r = math.radians(p["rot_deg"])
    return (np.array([p["x0"], p["y"], p["z0"]]), np.array([math.cos(r), 0, math.sin(r)]),
            np.array([-math.sin(r), 0, math.cos(r)]))


def board_of(u, v):
    b = "left" if u < 2300 else "right"
    return f"{b}_{'top' if v < MK['seam_v'][b] else 'bottom'}"


def materials():
    define("concrete_wall", "concrete", (124, 116, 106), rgb2=(84, 78, 72), rough=0.9, scale_mm=420)
    define("birch_ply", "wood", (206, 166, 118), rgb2=(190, 146, 100), rough=0.6, scale_mm=420, grain_dir="x", ring_scale=2.0,
           distortion=3.0, board_var=0.06)
    define("ply_edge", "wood", (196, 146, 92), rgb2=(170, 120, 72), rough=0.6, scale_mm=80, grain_dir="x")
    define("bench_steel", "brushed", (150, 150, 148), rough=0.42)
    define("drawer_ply", "wood", (186, 132, 82), rgb2=(160, 110, 66), rough=0.55, scale_mm=380, grain_dir="x", board_var=0.08)
    define("frame_black", "metal", (30, 30, 32), rough=0.5)
    define("tv_body", "plastic", (22, 22, 24), rough=0.35)
    define("receiver_body", "brushed", (52, 52, 56), rough=0.35)
    define("floor_concrete", "concrete", (70, 66, 62), rgb2=(56, 52, 50), rough=0.85, scale_mm=900)
    define("cloth_black", "fabric", (14, 14, 16), rough=0.95, scale_mm=3)
    define("bulb", "emit", (255, 214, 150), strength=18.0)
    define("cord", "rubber", (34, 32, 30), rough=0.7)
    define("sink_steel", "brushed", (120, 120, 122), rough=0.3)


NEUTRAL = [(500, 60, 900, 250), (50, 1800, 250, 2100), (2050, 1850, 2250, 2000), (1000, 2400, 1200, 2500),
           (4300, 2000, 4450, 2200)]       # concrete in four places and the bench's steel top: grey in reality
PAL = None                                # cadanything.colour.Palette, made in make_palette()
BOARD_CHROMA = None


def make_palette():
    """One colour per part: the bulbs' warm cast measured on the grey surfaces above and removed; how strongly each
    place is lit measured on the pegboards (one plywood) and divided out (cadanything.phototex.light_field)."""
    global PAL, BOARD_CHROMA
    from cadanything.colour import Palette, to_linear
    from cadanything.phototex import light_field
    raw = json.loads((HERE / "data" / "sam3_outlines.json").read_text())
    board = np.zeros((H, W), bool)
    for d in raw["pegboard"]:
        board |= rasterise(d["contours"], (H, W))
    items = np.zeros((H, W), bool)
    for o in INST:
        items |= rasterise(o["contours"], (H, W))
    g = cv2.cvtColor(IMG, cv2.COLOR_RGB2GRAY)
    holes = cv2.dilate((g < 60).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    lin = to_linear(IMG)
    field = light_field(lin, board, items | holes)
    PAL = Palette(IMG, NEUTRAL, field)
    free = board & ~items & ~holes
    px = lin[free]
    BOARD_CHROMA = (np.median(px / (px.sum(1, keepdims=True) + 1e-6), 0), float(np.median(px.sum(1))))
    PAL.board_mask = free
    return PAL


def see_through(mask, field_k=0.55, chroma_tol=0.03, min_px=500):
    """The mask with the places removed where the pegboard shows through (the spider of a chainring, the ring of a
    wrench): pixels of the board's own colour, at least field_k as bright as the board is lit there."""
    from cadanything.colour import to_linear
    ys, xs = np.nonzero(mask)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    sub = to_linear(IMG[y0:y1, x0:x1])
    s = sub.sum(2)
    ch = sub / (s[..., None] + 1e-6)
    lit = PAL.field[y0:y1, x0:x1] * BOARD_CHROMA[1]
    like = (np.linalg.norm(ch - BOARD_CHROMA[0], axis=2) < chroma_tol) & (s > field_k * lit) & mask[y0:y1, x0:x1]
    like = cv2.morphologyEx(like.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(like, 8)
    out = mask.copy()
    for k in range(1, n):
        if st[k, 4] >= min_px:
            comp = lab == k
            sl = out[y0:y1, x0:x1]
            sl[comp] = False
    return out


def add_turned(m, name, solid, info, mask, label):
    """A turned thing in colour bands (cap, label, body), each band its own part and material."""
    from cadanything.frommask import bands
    import cadquery as cq
    bb = (solid.val() if hasattr(solid, "val") else solid).BoundingBox()
    shape = solid.val() if hasattr(solid, "val") else solid
    bl = bands(PAL.of, mask, info)
    for i, (z0, z1, rgb) in enumerate(bl):
        cut = shape if len(bl) == 1 else shape.intersect(S.bx(bb.xmin - 5, bb.xmax + 5, bb.ymin - 5, bb.ymax + 5, z0, z1).val())
        m.add(f"{name} | band {i}", cut, tool_material(label, rgb, i))


def tool_material(label, rgb, k=0, kind=None):
    """A physically based material per part, colour from the palette: grey and bright on a tool = steel; very dark =
    black plastic or rubber; cards and boxes = matt card; the rest plastic."""
    r, g, b = [c / 255 for c in rgb]
    mx, mn = max(r, g, b), min(r, g, b)
    sat = 0 if mx == 0 else (mx - mn) / mx
    name = f"m_{label.replace(' ', '_')}_{rgb[0]}_{rgb[1]}_{rgb[2]}"
    metalish = label in ("wrench", "chainring", "clamp", "c-clamp", "tool", "pliers", "screwdriver", "metal rod", "padlock",
                         "spray can", "can", "drawer handle")
    if kind:
        return define(name, kind, rgb, rough=0.45)
    if label in ("sheet of paper",):
        return define(name, "paper", rgb, rough=0.9)
    if label in ("cardboard box", "product package", "box"):
        return define(name, "paper", rgb, rough=0.6)
    if metalish and sat < 0.22 and mx > 0.30:
        return define(name, "metal", rgb, rough=0.28)
    if mx < 0.14:
        return define(name, "rubber" if label in ("pliers", "screwdriver", "tool") else "plastic", rgb, rough=0.5)
    return define(name, "plastic", rgb, rough=0.38)


def room(m):
    x0, x1, zc = ROOM["x_left"], ROOM["x_right"], ROOM["ceiling"]
    m.add("Room | back wall", S.bx(x0 - 150, x1 + 150, WALL_Y, WALL_Y + 150, 0, zc), "concrete_wall")
    m.add("Room | left wall", S.bx(x0 - 150, x0, -300, WALL_Y, 0, zc), "concrete_wall")
    m.add("Room | right wall", S.bx(x1, x1 + 150, -300, WALL_Y, 0, zc), "concrete_wall")
    m.add("Room | floor", S.bx(x0 - 150, x1 + 150, -300, WALL_Y + 150, -100, 0), "floor_concrete")
    m.evidence("Room", "measured", "back wall: 32 mm behind the right board (12 mm board on battens, typical); side walls "
               "through the corners seen on the back wall; floor one typical bench height below the bench top; "
               "ceiling guessed (2.5 m)", 40)


def pegboards(m):
    """Four plywood panels with every hole on its fitted grid, extended over the whole panel."""
    raw = json.loads((HERE / "data" / "sam3_outlines.json").read_text())["pegboard"]
    for b in ("left", "right"):
        det = [d for d in raw if (d["box"][0] < 2300) == (b == "left")][0]
        u0, v0, u1, v1 = det["box"]
        top, bot = PAN[f"{b}_top"], PAN[f"{b}_bottom"]
        o, ex, ez = panel_frame(top)
        corners = plane_coords(CAM, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], o, (0, -1, 0), ex)
        a0, a1 = corners[:, 0].min(), corners[:, 0].max()
        btop, bbot = corners[:, 1].max(), corners[:, 1].min()
        # seam: halfway between the last row of the top panel and the first row of the bottom panel (world z)
        z_last_top = top["z0"] - top["rows"][1] * PITCH
        z_first_bot = bot["z0"]
        z_seam = (z_last_top + z_first_bot) / 2
        BOARD_EXT[b] = (o[0] + a0, o[0] + a1, o[2] + bbot, o[2] + btop)
        for part, p, za, zb in (("top", top, z_seam, o[2] + btop), ("bottom", bot, o[2] + bbot, z_seam)):
            po, pex, pez = panel_frame(p)
            # panel rectangle in its own frame: a along the rows from the first hole, c up from the first hole
            la0, la1 = (o[0] + a0) - po[0], (o[0] + a1) - po[0]
            lc0, lc1 = za - po[2], zb - po[2]
            panel = S.bx(la0, la1, 0, BOARD_T, lc0 + 1.5, lc1 - 1.5)
            holes = [(i * PITCH, -j * PITCH) for i in range(-40, 60) for j in range(-30, 40)
                     if la0 + 14 < i * PITCH < la1 - 14 and lc0 + 14 < -j * PITCH < lc1 - 14]
            import cadquery as cq
            HOLES[f"{b}_{part}"] = len(holes)
            drill = cq.Workplane(cq.Plane(origin=(0, -1, 0), xDir=(1, 0, 0), normal=(0, -1, 0))).pushPoints(holes) \
                .circle(3.0).extrude(-(BOARD_T + 2))
            panel = panel.cut(drill)
            m.add(f"Pegboard {b} | panel {part}", place(panel, po[0], po[1], po[2], pitch_deg=-p["rot_deg"]), "birch_ply")
            m.evidence(f"Pegboard {b}", "measured", f"{p['holes']} holes fitted per panel (rms {p['rms_px']:.1f} px), "
                       f"pitch {PITCH:.1f} mm from A4 + chainring; outline from the SAM 3 mask; 12 mm thickness typical", 6)
        # battens behind (hidden, they carry the board off the wall)
        for zz in (o[2] + bbot + 60, z_seam, o[2] + btop - 60):
            m.add(f"Pegboard {b} | batten", S.bx(o[0] + a0 + 30, o[0] + a1 - 30, p["y"] + BOARD_T, WALL_Y, zz - 25, zz + 25), "ply_edge")


TURNED_ON_BOARD = {"screwdriver", "spray can", "bottle", "cup", "can"}
HUNG = {"pliers", "wrench", "screwdriver", "tool", "clamp", "c-clamp", "chainring", "padlock", "metal rod", "pipe", "spray can",
        "tape roll", "fire extinguisher", "cup", "bottle", "can"}
BOARD_BOXES = [d["box"] for d in json.loads((HERE / "data" / "sam3_outlines.json").read_text())["pegboard"]]
PLACED = {}                      # instance id -> (panel, back offset from the board front, thickness)


def flat_items(m):
    """Every instance on a board (or the wall between them): its outline extruded in front of the board. Hung things
    stand off the board on a peg; cards, boxes and sheets lie on it. Where two outlines overlap, the later one is
    put in front of the earlier one (bigger first: what hangs in front is the smaller, visible whole)."""
    cand = []
    for o in INST:
        lab = o["label"]
        u0, v0, u1, v1 = o["box"]
        uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
        on_wall = v1 < 2250 and 330 < uc < 4300 and lab not in ("television", "workbench", "sink", "shelf", "light bulb",
                                                                 "towel", "cloth", "power strip", "cable")
        if not on_wall or lab not in FLAT:
            continue
        if lab == "radio" and v0 < 450:
            continue                                     # the receiver is built on its own
        if lab == "fire extinguisher" and u0 > 1700:
            continue                                     # the big extinguisher is turned, not flat
        if lab == "pipe" and not (2550 < uc < 4150 and v1 < 1850):
            continue                                     # only the frame tube hung on the right board
        if lab in ("spray can", "bottle", "can") and 3950 < uc < 4560 and 1800 < v1 < 1900:
            continue                                     # these stand on the shelf
        cand.append(o)
    cand.sort(key=lambda o: -(o["box"][2] - o["box"][0]) * (o["box"][3] - o["box"][1]))
    # a picture printed on a card (SAM also finds the tool drawn on a blister card) is part of the card, not a thing
    cards = [(o, rasterise(o["contours"], (H // 4, W // 4), 0.25)) for o in cand
             if o["label"] in ("cardboard box", "product package", "box", "sheet of paper")]
    keep = []
    for o in cand:
        mo = rasterise(o["contours"], (H // 4, W // 4), 0.25)
        inside = any(c is not o and cm.sum() > mo.sum() and (cm & mo).sum() > 0.75 * mo.sum() for c, cm in cards)
        if not inside:
            keep.append(o)
    cand = keep
    S4 = 4
    front = np.full((H // S4, W // S4), -1.0)            # front offset (mm from the board) already taken per pixel
    for o in INST:                                        # the wall pipe is fixed to the wall: things hang in front of it
        if o["label"] == "pipe" and o["box"][2] - o["box"][0] > 6 * (o["box"][3] - o["box"][1]) and o["box"][3] < 2300:
            pm = cv2.resize(rasterise(o["contours"], (H, W)).astype(np.uint8), (W // S4, H // S4), interpolation=cv2.INTER_NEAREST) > 0
            pm = cv2.dilate(pm.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
            front[pm] = 40.0
    n = 0
    for o in cand:
        lab = o["label"]
        u0, v0, u1, v1 = o["box"]
        uc, vc = (u0 + u1) / 2, (v0 + v1) / 2
        t, off, k = FLAT[lab]
        if lab not in HUNG:
            off = 0.5
        pn = board_of(uc, vc)
        p = PAN[pn]
        po, pex, _ = panel_frame(p)
        between = not any(b[0] < uc < b[2] and (b[1] < vc < b[3] or b[1] < v0 + 40 < b[3]) for b in BOARD_BOXES)   # on a board: its centre or its top
        mask = rasterise(o["contours"], (H, W))
        small = cv2.resize(mask.astype(np.uint8), (W // S4, H // S4), interpolation=cv2.INTER_NEAREST).astype(bool)
        if small.any():
            taken = front[small].max()
            if taken >= off:
                off = taken + 1.0
        full = mask
        mask = see_through(mask) if lab in ("chainring", "wrench", "clamp", "c-clamp", "tool", "pliers") else mask
        hole_mask = full & ~mask
        regions = [(mm, PAL.of(mm)) for mm, _ in parts_of(mask, k)] if k > 1 else [(mask, PAL.of(mask))]
        origin = np.array([po[0], (WALL_Y if between else p["y"]), po[2]])
        made = False
        ys_, xs_ = np.nonzero(mask)
        tall = np.ptp(ys_) > 2.2 * np.ptp(xs_)
        if lab in TURNED_ON_BOARD and (tall or lab != "screwdriver"):
            # round things hung upright (screwdrivers, cans, bottles, tape): turned from the outline at their depth
            try:
                _, info = lathe_at_depth(CAM, mask, origin[1] - off - 20)
                r_ = info["r_max"]
                solid, info = lathe_at_depth(CAM, mask, origin[1] - off - r_)
                add_turned(m, f"{lab.capitalize()} {o['id']}", solid, info, mask, lab)
                made, t = True, 2 * r_
            except Exception as e:                                    # noqa: BLE001
                print("lathe failed", o["id"], lab, e)
        if not made:
            for ri, (mm, rgb) in enumerate(regions):
                mat = tool_material(lab, rgb, ri)
                steel = get_mat(mat)["kind"] == "metal"
                # a tool's steel head is thinner than its handles; both share one mid-plane
                tr = t * (0.7 if steel and len(regions) > 1 else (1.15 if len(regions) > 1 else 1.0))
                rr = 1.2 if lab in ("cardboard box", "product package", "box", "sheet of paper") else (0.25 * tr if steel else None)
                crop, hcrop, x0, y0 = crop_of(mm, hole_mask)
                JOBS.append(((CAM, crop, x0, y0, (H, W), hcrop if hcrop.any() else None, tuple(origin), (0, -1, 0), tuple(pex),
                              tr, off + (t - tr) / 2, rr if tr > 1 else 0.0),
                             (f"{lab.capitalize()} {o['id']} | part {ri}", mat, mm, origin, pex, tr, off + (t - tr) / 2)))
            made = True
        if small.any():
            front[small] = np.maximum(front[small], off + t)
        PLACED[o["id"]] = (pn, off, t, between, small)
        m.evidence(f"{lab.capitalize()} {o['id']}", "measured", f"outline of the SAM 3 mask '{lab}' ({o['score']:.2f}) on the "
                   f"{'wall' if between else 'board'} plane, rounded edges; {t} mm thick and {off:.0f} mm off the board typical", 5)
        n += 1
    build_jobs(m)
    return n


def parts_of(mask, k):
    """Colour regions that are parts (a red handle, a steel head), not print: a second region must be a fifth of the
    thing and come in at most three pieces; otherwise the thing is one part."""
    regs = colour_split(IMG, mask, k=k)
    if len(regs) < 2:
        return regs
    total = mask.sum()
    keep = [regs[0]]
    for mm, rgb in regs[1:]:
        n, lab, st, _ = cv2.connectedComponentsWithStats(mm.astype(np.uint8), 8)
        pieces = int((st[1:, 4] > 0.02 * total).sum())
        if mm.sum() >= 0.2 * total and pieces <= 3:
            keep.append((mm, rgb))
        else:
            keep[0] = (keep[0][0] | mm, keep[0][1])
    return keep


JOBS = []                        # (arguments of rounded_job, (label, material, mask, origin, x dir, thick, offset))


def build_jobs(m):
    """The rounded bodies, on all cores with a time limit each and a cache; a plain extrusion where one fails."""
    from cadanything.parallel import pmap
    from cadanything.frommask import rounded_job
    res = pmap(rounded_job, [a for a, _ in JOBS], workers=12, timeout=45, cache_dir=HERE / ".cache")
    flat = 0
    for r, (a, (label, mat, mm, origin, pex, tr, off)) in zip(res, JOBS):
        solid = r[0] if r else None
        if solid is None:
            solid, _ = extrude_on_plane(CAM, mm, origin, (0, -1, 0), pex, tr, offset=off)
            flat += 1
        if solid is not None:
            m.add(label, solid, mat)
    print(f"rounded bodies: {len(JOBS) - flat} of {len(JOBS)}; plain extrusions where rounding failed: {flat}")
    JOBS.clear()


def pegs(m):
    """A peg out of the hole nearest the top of each hung tool, from the board to the tool's back (what carries it)."""
    for o in INST:
        if o["id"] not in PLACED or o["label"] not in HUNG:
            continue
        pn, off, t, between, own = PLACED[o["id"]]
        if between:
            continue
        u0, v0, u1, v1 = o["box"]
        uc = (u0 + u1) / 2
        p = PAN[pn]
        po, pex, pez = panel_frame(p)
        mask = rasterise(o["contours"], (H, W))
        ys, xs = np.nonzero(mask)
        top = ys.min() + 0.12 * (ys.max() - ys.min())
        row = xs[np.abs(ys - top) < 3]
        q = plane_coords(CAM, [(float(np.median(row)) if len(row) else uc, top)], po, (0, -1, 0), pex)[0]
        i, j = round(q[0] / PITCH), round(-q[1] / PITCH)
        P = po + i * PITCH * pex - j * PITCH * pez
        uv = CAM.project(P - np.array([0, off / 2, 0]))
        iu, iv = int(uv[0] / 4), int(uv[1] / 4)
        if any(k != o["id"] and q[1] < off and q[4][max(0, iv - 2):iv + 3, max(0, iu - 2):iu + 3].any()
               for k, q in PLACED.items()):
            continue                                   # a card or box behind the tool: the tool rests on it
        m.add(f"Pegs | peg {o['id']}", S.bx(P[0] - 2.6, P[0] + 2.6, P[1] - off, P[1] + BOARD_T, P[2] - 2.6, P[2] + 2.6), "frame_black")
    m.evidence("Pegs", "guessed", "one peg in the hole nearest the top of each hung tool (pegs are hidden by the tools)", None)


def tv_and_receiver(m):
    u0, v0, u1, v1 = MK["tv"]
    y_front = WALL_Y - 75
    pl = CAM.plane_point(u0, v1, (0, y_front, 0), (0, 1, 0)); pr = CAM.plane_point(u1, v1, (0, y_front, 0), (0, 1, 0))
    h = 1118 * 9 / 16 + 16
    m.add("TV | body", S.bx(pl[0], pr[0], y_front + 8, WALL_Y - 15, pl[2], pl[2] + h), "tv_body")
    m.add("TV | screen", S.bx(pl[0] + 6, pr[0] - 6, y_front, y_front + 8, pl[2] + 8, pl[2] + h - 8), "screen")
    m.add("TV | wall mount", S.bx((pl[0] + pr[0]) / 2 - 200, (pl[0] + pr[0]) / 2 + 200, WALL_Y - 15, WALL_Y, pl[2] + 150, pl[2] + 450), "frame_black")
    m.evidence("TV", "measured", f"width and bottom edge from the photo ({pr[0] - pl[0]:.0f} mm, a 50 in set); "
               "height from the 16:9 panel (the top is outside the picture); 75 mm off the wall typical", 15)
    # receiver: a 430 mm hi-fi component; its front lies where 430 mm fits the outline
    u0, v0, u1, v1 = MK["receiver"]
    yf = WALL_Y - 400
    for _ in range(4):                               # width grows with the distance from the camera
        a = CAM.plane_point(u0, v1, (0, yf, 0), (0, 1, 0)); b = CAM.plane_point(u1, v1, (0, yf, 0), (0, 1, 0))
        yf = CAM.pos[1] + (yf - CAM.pos[1]) * 430 / (b[0] - a[0])
    a = CAM.plane_point(u0, v1, (0, yf, 0), (0, 1, 0)); b = CAM.plane_point(u1, v1, (0, yf, 0), (0, 1, 0))
    top = CAM.plane_point((u0 + u1) / 2, v0 + 12, (0, yf, 0), (0, 1, 0))
    d = min(330, WALL_Y - yf - 5)
    m.add("Receiver | body", S.rounded_box(b[0] - a[0], d, top[2] - a[2], r_v=2, at=((a[0] + b[0]) / 2, yf + d / 2, a[2])),
          tool_material("receiver", (52, 52, 56), 0))
    m.add("Receiver | shelf", S.bx(a[0] - 20, b[0] + 20, yf - 10, min(PAN["left_top"]["y"], PAN["right_top"]["y"]), a[2] - 18, a[2]), "birch_ply")
    m.evidence("Receiver", "typical", "430 mm wide (hi-fi component standard) sets its depth; height from the photo; "
               "shelf under it guessed", 25)


def bench(m):
    x0, x1, yf, yb = B["x0"], B["x1"], B["y_front"], B["y_back"]
    zt, zb, zd = B["top_z"], B["band_z"], B["drawer_bottom_z"]
    m.add("Workbench | steel top", S.bx(x0, x1, yf, yb, zt - 2, zt), "bench_steel")
    m.add("Workbench | top board", S.bx(x0, x1, yf, yb, zb, zt - 2), "ply_edge")
    xs = [x0] + B["splits_x"] + [x1]
    n0, n1, nz0, nz1 = B["niche"]
    for i in range(len(xs) - 1):
        a, b = xs[i] + 2, xs[i + 1] - 2
        if i == len(xs) - 2:
            m.add("Workbench | niche box", S.bx(a, b, yf, yb - 20, zd, zb - 2).cut(S.bx(n0, n1, yf - 1, yb - 40, nz0, nz1)), "drawer_ply")
        else:
            m.add(f"Workbench | drawer {i + 1}", S.bx(a, b, yf, yb - 20, zd, zb - 2), tool_material("drawer", (186, 132, 82), 0))
    legs_x = []
    for o in INST:                                    # the two front legs are seen as dark tubes below the drawers
        if o["label"] == "pipe" and o["box"][3] > 3400 and 1000 < o["box"][0] < 2700:
            uc = (o["box"][0] + o["box"][2]) / 2
            legs_x.append(CAM.plane_point(uc, 3200, (0, yf + 40, 0), (0, 1, 0))[0])
    legs_x = sorted(legs_x) or [x0 + 30, x1 - 30]
    lx = [x0 + 30] + legs_x + [x1 - 30] if len(legs_x) == 2 else legs_x
    for x in lx:
        for y in (yf + 40, yb - 40):
            m.add("Workbench | leg", S.bx(x - 20, x + 20, y - 20, y + 20, 0, zd), "frame_black")
    m.add("Workbench | rail", S.bx(x0 + 5, x1 - 5, yb - 65, yb - 15, 120, 170), "frame_black")
    m.evidence("Workbench", "measured", "top where it meets the wall and its front edge; drawer joints and the niche read "
               "on the front; two inner legs from their SAM 3 masks; height above the floor typical (900 mm), outer legs guessed", 25)


def _foot_px(mask):
    ys, xs = np.nonzero(mask)
    return float(np.median(xs[ys >= ys.max() - 2])), float(ys.max())


def standing(m, prefix, z, pick, y_lo, y_hi):
    """Things standing on a horizontal top at height z: turned when round, boxes otherwise, a tool lying flat as its
    outline on the top. pick(o) says which instances belong to this top. A thing whose plan overlaps one already
    placed is moved back (away from the camera): its foot is hidden by the one in front, so it stands further back."""
    placed, n = [], 0
    cands = [o for o in INST if pick(o)]
    cands.sort(key=lambda o: -o["box"][3])                       # nearest (lowest foot in the image) first
    for o in cands:
        lab = o["label"]
        mask = rasterise(o["contours"], (H, W))
        rgb = PAL.of(mask)
        try:
            if lab in ROUND:
                s, info = lathe_standing(CAM, mask, z)
                fp = (info["axis"][0] - info["r_max"], info["axis"][0] + info["r_max"], info["axis"][1] - info["r_max"], info["axis"][1] + info["r_max"])
                basis = f"turned from the SAM 3 mask '{lab}' (r max {info['r_max']:.0f} mm, h {info['height']:.0f})"
            elif lab == "tool":
                s, a = extrude_on_plane(CAM, mask, (0, 0, z), (0, 0, 1), (1, 0, 0), 12)
                if s is None:
                    continue
                bb = (s.val() if hasattr(s, "val") else s).BoundingBox(); fp = (bb.xmin, bb.xmax, bb.ymin, bb.ymax)
                if min(bb.xlen, bb.ylen) > 60:
                    continue                                   # seen at a grazing angle the outline smears: not a tool shape
                basis = "outline of a tool lying on the top, on the top's plane; 12 mm thick typical"
            else:
                depth = STAND_BOX_DEPTH.get(lab, 80)
                s, info = box_standing(CAM, mask, z, depth)
                bb = (s.val() if hasattr(s, "val") else s).BoundingBox(); fp = (bb.xmin, bb.xmax, bb.ymin, bb.ymax)
                basis = f"box from the SAM 3 mask '{lab}' ({info['width']:.0f} x {info['height']:.0f} mm), depth {depth} mm typical"
        except Exception as e:                                        # noqa: BLE001
            print("skip", o["id"], lab, e)
            continue
        if (fp[2] + fp[3]) / 2 > y_hi - 10 and lab != "tool":       # its foot is hidden: it stands at the back, on the top
            try:
                if lab in ROUND:
                    r_ = info["r_max"]; ys_, xs_ = np.nonzero(mask)
                    ya = y_hi - r_ - 3
                    xa = CAM.plane_point(float(np.median(xs_)), float(ys_.max()), (0, ya, 0), (0, 1, 0))[0]
                    s, info = lathe_standing(CAM, mask, z, axis=(xa, ya))
                    fp = (xa - r_, xa + r_, ya - r_, ya + r_)
                else:
                    depth = STAND_BOX_DEPTH.get(lab, 80)
                    s, info = box_standing(CAM, mask, z, depth, front_y=y_hi - depth - 3)
                    bb = (s.val() if hasattr(s, "val") else s).BoundingBox(); fp = (bb.xmin, bb.xmax, bb.ymin, bb.ymax)
                basis += "; its foot is hidden, so it stands at the back against the wall (guessed)"
            except Exception as e:                                    # noqa: BLE001
                print("skip", o["id"], lab, e)
                continue
        if not (y_lo - 40 < (fp[2] + fp[3]) / 2 < y_hi):
            continue
        # beyond the left side wall: slide it along its line of sight until it clears the wall
        if fp[0] < ROOM["x_left"] + 2:
            d = CAM.ray(*_foot_px(mask)); d = d / math.hypot(d[0], d[1])
            k = (ROOM["x_left"] + 2 - fp[0]) / max(d[0], 1e-3) if d[0] > 0 else (fp[0] - ROOM["x_left"] - 2) / max(-d[0], 1e-3)
            dy = -abs(k * d[1])
            s = s.translate((ROOM["x_left"] + 2 - fp[0], dy, 0)); fp = (ROOM["x_left"] + 2, fp[1] + ROOM["x_left"] + 2 - fp[0], fp[2] + dy, fp[3] + dy)
            basis += "; slid along its line of sight off the side wall"
        shift, forward = min(0.0, y_hi - fp[3] - 1), False
        for _ in range(8):                                      # behind what it overlaps, or in front when no room
            ov = [q for q in placed if fp[0] < q[1] and q[0] < fp[1] and fp[2] + shift < q[3] and q[2] < fp[3] + shift]
            if not ov:
                break
            back = max(q[3] - fp[2] + 2 for q in ov)
            if not forward and fp[3] + back <= y_hi:
                shift = back
            else:
                forward = True
                shift = min(q[2] - fp[3] - 2 for q in ov)
        if shift:
            s = s.translate((0, shift, 0))
            basis += (f"; moved {shift:.0f} mm back behind the thing in front of it" if shift > 0 else
                      f"; moved {-shift:.0f} mm forward off the wall")
        placed.append((fp[0], fp[1], fp[2] + shift, fp[3] + shift))
        name = f"{prefix} {lab} {o['id']}"
        if lab in ROUND and "rows_z" in info:
            add_turned(m, name, s, info, mask, lab)
        else:
            m.add(f"{name} | body", s, tool_material(lab, rgb, 0))
        m.evidence(name, "measured", basis, 8)
        n += 1
    return n


def bench_items(m):
    skip = ("workbench", "table", "pipe", "cable", "light bulb", "sink", "shelf", "towel", "cloth")
    pick = lambda o: (o["box"][3] > 2250 and 960 < (o["box"][0] + o["box"][2]) / 2 < 3030 and o["box"][3] < 2560
                      and o["label"] not in skip)
    return standing(m, "Bench", B["top_z"], pick, B["y_front"], B["y_back"] - 45)   # 45 mm: the pipe and clips on the wall


SHELF_POLY = []
RIGHT_TABLE = {"top_z": 870.0, "y_front": 3800.0}


def right_table(m):
    """The table under the black cloth right of the bench: its top is not seen; set where its front edge lines up."""
    yf = RIGHT_TABLE["y_front"]
    # the top is hidden under the cloth: the nearest foot (the box at u 3380, v 2838) stands 50 mm behind its front edge
    zt = RIGHT_TABLE["top_z"] = float(CAM.plane_point(3380, 2838, (0, yf + 50, 0), (0, 1, 0))[2])
    x0 = B["x1"] + 15
    m.add("Right table | cloth", S.bx(x0, ROOM["x_right"] - 5, yf, WALL_Y - 5, 0, zt), "cloth_black")
    m.evidence("Right table", "guessed", f"top {zt:.0f} mm: the nearest thing on it stands 50 mm behind a front edge "
               "140 mm behind the bench front (the cloth hides the table)", 60)
    skip = ("workbench", "table", "pipe", "cable", "light bulb", "sink", "shelf", "towel", "cloth")
    pick = lambda o: (o["box"][3] > 2250 and (o["box"][0] + o["box"][2]) / 2 > 3060 and o["box"][3] < 2860
                      and o["label"] not in skip and o["box"][0] < 4400)
    STAND_BOX_DEPTH.update({"cardboard box": 330, "radio": 300})
    n = standing(m, "Right table", zt, pick, yf, WALL_Y - 45)
    STAND_BOX_DEPTH.update({"cardboard box": 90, "radio": 220})
    return n


def sink(m):
    """Steel sink counter left of the bench: front rim read on the photo, in line with the bench front."""
    yf = B["y_front"] - 20
    zt = CAM.plane_point(630, 2632, (0, yf, 0), (0, 1, 0))[2]
    x0, x1 = ROOM["x_left"], B["x0"] - 15
    bowl = [o for o in INST if o["label"] == "sink" and o["box"][1] > 2400]
    top = S.bx(x0, x1, yf, WALL_Y, zt - 40, zt)
    if bowl:
        u0, v0, u1, v1 = bowl[0]["box"]
        a = CAM.ground_point(u0 + 15, v1 - 10, zt); b = CAM.ground_point(u1 - 15, v0 + 10, zt)
        bx0, bx1 = max(x0 + 40, min(a[0], b[0])), min(x1 - 40, max(a[0], b[0]))
        by0, by1 = max(yf + 40, min(a[1], b[1])), min(WALL_Y - 40, max(a[1], b[1]))
        if bx1 - bx0 > 100 and by1 - by0 > 100:
            top = top.cut(S.bx(bx0, bx1, by0, by1, zt - 200, zt + 1))
            m.add("Sink | bowl bottom", S.bx(bx0, bx1, by0, by1, zt - 200, zt - 198), "sink_steel")
    m.add("Sink | counter", top, "sink_steel")
    for x in (x0 + 40, x1 - 40):
        for y in (yf + 40, WALL_Y - 40):
            m.add("Sink | leg", S.bx(x - 20, x + 20, y - 20, y + 20, 0, zt - 40), "frame_black")
    m.evidence("Sink", "measured", "front rim on the photo, front in line with the bench (typical); bowl from its "
               "SAM 3 mask; legs guessed", 40)
    skip = ("sink", "towel", "cloth", "pipe", "cable", "workbench", "table")
    pick = lambda o: ((o["box"][0] + o["box"][2]) / 2 < 990 and 2380 < o["box"][3] < 2600 and o["label"] not in skip)
    print("sink items:", standing(m, "Sink", zt, pick, yf, WALL_Y))
    for o in INST:
        if o["label"] == "towel" and o["score"] > 0.6:
            mask = rasterise(o["contours"], (H, W))
            s, a = extrude_on_plane(CAM, mask, (0, yf, 0), (0, -1, 0), (1, 0, 0), 6, offset=0.5)
            if s is not None:
                rgb = PAL.of(mask)
                m.add("Towel | cloth", s, define("towel_red", "fabric", rgb, rough=0.95, scale_mm=3))
                m.evidence("Towel", "measured", "outline on the plane of the sink front; 6 mm typical", 10)


def wall_pipes(m):
    done = []
    for o in INST:
        if o["label"] != "pipe":
            continue
        u0, v0, u1, v1 = o["box"]
        if v1 - v0 > 3 * (u1 - u0) and v1 < 2500 and (u0 < 1000 or u0 > 4300):      # water pipes down the wall
            if any(u0 < q[2] and q[0] < u1 and v0 < q[3] and q[1] < v1 for q in done):
                continue
            done.append(o["box"])
            uc = (u0 + u1) / 2
            r = max(8.0, (u1 - u0) / 2 * (WALL_Y - CAM.pos[1]) / CAM.f * 0.8)
            y = WALL_Y - r - 3
            a = CAM.plane_point(uc, v0, (0, y, 0), (0, 1, 0)); b = CAM.plane_point(uc, v1, (0, y, 0), (0, 1, 0))
            m.add(f"Wall pipe {o['id']} | pipe", S.tube([tuple(a), tuple(b)], r), define("pipe_grey", "plastic", (150, 152, 156), rough=0.5))
            m.add(f"Wall pipe {o['id']} | clip", S.bx(a[0] - r - 3, a[0] + r + 3, y - r - 2, WALL_Y, (a[2] + b[2]) / 2 - 8, (a[2] + b[2]) / 2 + 8), "frame_black")
            m.evidence(f"Wall pipe {o['id']}", "measured", "along its SAM 3 mask on the wall; diameter from the mask", 6)
            continue
        if u1 - u0 > 6 * (v1 - v0) and v1 < 2300:          # the long horizontal pipe under the right board
            vm = (v0 + v1) / 2
            r = (v1 - v0) / 2 * (WALL_Y - CAM.pos[1]) / CAM.f
            y = WALL_Y - r - 3
            a = CAM.plane_point(u0, vm, (0, y, 0), (0, 1, 0)); b = CAM.plane_point(u1, vm, (0, y, 0), (0, 1, 0))
            m.add(f"Wall pipe {o['id']} | pipe", S.tube([tuple(a), (b[0], y, a[2])], r), define("pipe_grey", "plastic", (150, 152, 156), rough=0.5))
            for x in np.linspace(a[0] + 80, b[0] - 80, 4):
                m.add(f"Wall pipe {o['id']} | clip", S.bx(x - 8, x + 8, y - r - 2, WALL_Y, a[2] - r - 3, a[2] + r + 3), "frame_black")
            m.evidence(f"Wall pipe {o['id']}", "measured", "along its SAM 3 mask on the wall; diameter from the mask", 6)


def extinguisher_and_lights(m):
    for o in INST:
        if o["label"] == "fire extinguisher" and o["box"][0] > 1700:
            mask = rasterise(o["contours"], (H, W))
            regions = colour_split(IMG, mask, k=2)
            red = (IMG[..., 0].astype(int) > IMG[..., 1].astype(int) * 1.6) & mask
            whole = cv2.morphologyEx(red.astype(np.uint8), cv2.MORPH_OPEN, np.ones((15, 15), np.uint8)).astype(bool) if red.sum() > 0.4 * mask.sum() else mask
            _, info = lathe_at_depth(CAM, whole, PAN["left_bottom"]["y"] - 60)
            s, info = lathe_at_depth(CAM, whole, PAN["left_bottom"]["y"] - info["r_max"] - 12)
            add_turned(m, "Fire extinguisher", s, info, whole, "extinguisher")
            m.evidence("Fire extinguisher", "measured", f"turned from its mask, hung just in front of the left board "
                       f"(h {info['height']:.0f} mm, r {info['r_max']:.0f} mm)", 10)
            ax = info["axis"]
            zc = info["z_base"] + 0.55 * info["height"]
            m.add("Fire extinguisher | bracket", S.bx(ax[0] - 30, ax[0] + 30, ax[1] + info["r_max"] - 4, PAN["left_bottom"]["y"],
                                                      zc - 20, zc + 20), "frame_black")
        if o["label"] == "light bulb" and o["box"][3] < 1500:
            mask = rasterise(o["contours"], (H, W))
            u0, v0, u1, v1 = o["box"]
            pn = board_of((u0 + u1) / 2, (v0 + v1) / 2)
            y = PAN[pn]["y"] - 90
            c = CAM.plane_point((u0 + u1) / 2, (v0 + v1) / 2, (0, y, 0), (0, 1, 0))
            r = max(18.0, min(32.0, (u1 - u0) / 2 * (y - CAM.pos[1]) / CAM.f * 0.8))
            m.add(f"String lights | bulb {o['id']}", S.sphere(r, at=tuple(c)) if hasattr(S, "sphere") else
                  S.lathe([(r * math.sin(a), r - r * math.cos(a)) for a in np.linspace(0.05, math.pi - 0.05, 12)], at=(c[0], c[1], c[2] - r)), "bulb")
            m.add(f"String lights | socket {o['id']}", S.cyl(9, 30, at=(c[0], c[1], c[2] + r - 4)), "cord")
    m.evidence("String lights", "measured", "bulb centres from the SAM 3 masks, 90 mm in front of the boards (typical)", 30)


def shelf_and_right(m):
    """The shelf in the right corner: its back corner on the back wall and its front edge read on the photo. The front
    edge runs out toward the camera at an angle, so the shelf is a polygon on its top plane."""
    # the shelf is seen almost edge on (5 deg below the eye), so its height is set by the tall can standing against the
    # right board (foot at u 4045, v 1840, 10 mm in front of the board): a few mm of height move its edge by 100 mm
    zt = CAM.plane_point(4045, 1840, (0, PAN["right_bottom"]["y"] - 48, 0), (0, 1, 0))[2]
    back = CAM.plane_point(3950, 1848, (0, WALL_Y, 0), (0, 1, 0))
    back[0] = CAM.ground_point(3950, 1848, zt)[0]
    edge = [CAM.ground_point(u, v, zt) for u, v in ((4000, 1856), (4200, 1878), (4400, 1900), (4560, 1925))]
    xr = ROOM["x_right"]
    yb = PAN["right_bottom"]["y"] - 0.5                    # in front of the board where it passes under its corner
    bx1 = BOARD_EXT["right"][1] + 5
    poly = [(back[0], yb)] + [tuple(p) for p in edge] + [(xr - 0.5, edge[-1][1]), (xr - 0.5, WALL_Y - 0.5),
                                                         (bx1, WALL_Y - 0.5), (bx1, yb)]
    import cadquery as cq
    board = cq.Workplane("XY").workplane(offset=zt - 22).polyline(poly).close().extrude(22)
    m.add("Shelf | board", board, "birch_ply")
    m.add("Shelf | bracket", S.bx(xr - 60, xr, edge[-1][1] + 40, edge[-1][1] + 80, zt - 140, zt - 22), "frame_black")
    yf = min(p[1] for p in edge)
    SHELF_POLY[:] = poly
    m.evidence("Shelf", "estimated", "height from the can standing against the right board (seen almost edge on, so the "
               "depth of its front edge is uncertain by about 100 mm); front edge read on the photo; 22 mm board typical; "
               "the right wall behind it guessed", 100)
    pick = lambda o: (o["label"] not in ("shelf", "pipe", "cable", "light bulb") and 3950 < (o["box"][0] + o["box"][2]) / 2 < 4560
                      and 1800 < o["box"][3] < 1920 and o["box"][1] > 1400)
    return standing(m, "Shelf", zt, pick, yf, PAN["right_bottom"]["y"] - 2)


SADDLE_PLAN = [(0.00, 30), (0.08, 38), (0.30, 44), (0.50, 62), (0.66, 105), (0.80, 138), (0.90, 145), (0.97, 128),
               (1.00, 90)]          # width (mm) along the length, nose to tail: a typical road saddle plan


def saddle_from_side(mask, y):
    """A saddle seen from the side: its length axis and its thickness, station by station, come from the outline;
    its width across (along the view) from a typical saddle plan. Ellipse-like sections are lofted from nose to tail,
    with two rails under it. Returns [(label, shape, material)]."""
    import cadquery as cq
    ys, xs = np.nonzero(mask)
    P = np.array([CAM.plane_point(u, v, (0, y, 0), (0, 1, 0)) for u, v in zip(xs[::25], ys[::25])])
    xz = P[:, [0, 2]]
    c = xz.mean(0)
    _, _, vt = np.linalg.svd(xz - c, full_matrices=False)
    ax, pe = vt[0], vt[1]
    s_ = (xz - c) @ ax; p_ = (xz - c) @ pe
    lo, hi = np.percentile(s_, [0.5, 99.5])
    st = np.linspace(lo + 4, hi - 4, 17)
    thick, mid = [], []
    for s0 in st:
        sel = np.abs(s_ - s0) < (hi - lo) / 40
        a, b = np.percentile(p_[sel], [3, 97]) if sel.sum() > 5 else (-10, 10)
        thick.append(max(12.0, b - a)); mid.append((a + b) / 2)
    thick = np.array(thick)
    # the nose is the thin end
    if thick[:4].mean() > thick[-4:].mean():
        st, thick, mid = st[::-1], thick[::-1], mid[::-1]
    L = abs(st[-1] - st[0])
    fr = np.abs(st - st[0]) / L
    width = np.interp(fr, [f for f, _ in SADDLE_PLAN], [w for _, w in SADDLE_PLAN])
    wires = []
    dirv = np.array([ax[0], 0, ax[1]]) * np.sign(st[-1] - st[0])
    pev = np.array([pe[0], 0, pe[1]])
    for s0, h, mdl, w in zip(st, thick, mid, width):
        ctr = np.array([c[0], y, c[1]]) + (s0 * np.array([ax[0], 0, ax[1]])) + mdl * pev
        h_ = min(h, 70.0)
        e = cq.Edge.makeEllipse(max(w, h_) / 2, min(w, h_) / 2, cq.Vector(*ctr), cq.Vector(*dirv),
                                cq.Vector(0, 1, 0) if w >= h_ else cq.Vector(*pev))
        wires.append(cq.Wire.assembleEdges([e]))
    body = cq.Solid.makeLoft(wires, ruled=False)
    leather = define("saddle_leather", "leather", PAL.of(mask), rough=0.42)
    out = [("saddle", body, leather)]
    # rails: under the middle third, on the side away from the dome (the thinner side of the outline)
    a0 = np.array([c[0], y, c[1]]) + st[5] * np.array([ax[0], 0, ax[1]]) + (mid[5] - thick[5] / 2 - 6) * pev
    a1 = np.array([c[0], y, c[1]]) + st[12] * np.array([ax[0], 0, ax[1]]) + (mid[12] - thick[12] / 2 - 6) * pev
    for dy in (-22, 22):
        out.append(("rail", S.tube([tuple(a0 + (0, dy, 0)), tuple(a1 + (0, dy, 0))], 3.5), "steel"))
    return out


def foreground_saddle(m):
    """The black saddle in the left foreground, on the arm of a repair stand. Its depth comes from a typical saddle
    length (270 mm, 250-290): it spans 900 px nose to tail, seen from the side."""
    raw = json.loads((HERE / "data" / "sam3_outlines.json").read_text())
    seat = max(raw["seat"], key=lambda d: d["score"])
    arm = max([d for d in raw["metal rod"] if d["box"][0] < 50 and d["box"][3] < 1800], key=lambda d: d["score"])
    mask = rasterise(seat["contours"], (H, W))
    ys, xs = np.nonzero(mask)
    y = CAM.pos[1] + CAM.f * 270.0 / (ys.max() - ys.min())
    for lb, part, mat in saddle_from_side(mask, y):
        m.add(f"Repair stand | {lb}", part, mat)
    am = rasterise(arm["contours"], (H, W))
    ys2, xs2 = np.nonzero(am)
    left = xs2 < xs2.min() + 30; right = xs2 > xs2.max() - 30
    pl = (float(xs2[left].mean()), float(ys2[left].mean())); pr = (float(xs2[right].mean()), float(ys2[right].mean()))
    r = 0.5 * (np.ptp(ys2[np.abs(xs2 - (pl[0] + pr[0]) / 2) < 5]) if np.any(np.abs(xs2 - (pl[0] + pr[0]) / 2) < 5) else 40) * (y - CAM.pos[1]) / CAM.f
    A = CAM.plane_point(*pl, (0, y, 0), (0, 1, 0)); Bp = CAM.plane_point(*pr, (0, y, 0), (0, 1, 0))
    m.add("Repair stand | arm", S.tube([tuple(A - (Bp - A) * 0.4), tuple(Bp)], max(8.0, r)), "aluminium")
    foot = A - (Bp - A) * 0.4
    m.add("Repair stand | post", S.tube([tuple(foot), (foot[0], foot[1], 0.0)], 18), "frame_black")
    m.add("Repair stand | base", S.bx(foot[0] - 250, foot[0] + 250, foot[1] - 30, foot[1] + 30, 0, 25), "frame_black")
    m.evidence("Repair stand", "typical", f"saddle depth {y:.0f} mm from a typical saddle length (270 mm, 250-290); arm along "
               "its SAM 3 mask; the stand's post and foot are outside the picture (guessed)", 200)


def build():
    materials()
    make_palette()
    m = Model("Workshop")
    room(m)
    pegboards(m)
    print(f"pegboard holes drilled on the fitted grids: {sum(HOLES.values())} ("
          + ", ".join(f"{k} {v}" for k, v in HOLES.items()) + ")")
    print("flat items:", flat_items(m))
    pegs(m)
    tv_and_receiver(m)
    bench(m)
    print("bench items:", bench_items(m))
    print("right table items:", right_table(m))
    sink(m)
    wall_pipes(m)
    extinguisher_and_lights(m)
    print("shelf items:", shelf_and_right(m))
    foreground_saddle(m)
    return m


DRAWINGS = {"Workbench": ("WS-001", None), "Pegboard right": ("WS-002", None), "Shelf": ("WS-003", None),
            "Fire extinguisher": ("WS-004", None)}


def outputs(m, out):
    from cadanything.check import check
    from cadanything.mesh import export
    out.mkdir(exist_ok=True)
    (out / "evidence.md").write_text(m.evidence_markdown(), encoding="utf-8")
    kw = dict(skip=r"^(String lights)", wall_mounted=r"^(Pegs|Pegboard|TV|Receiver|Shelf|Fire|Wall pipe|Towel|[A-Z][a-z -]+ \d+$)")
    rep = check(m, **kw)
    bad = {lb for pen in rep["penetrations"] for lb in pen[4:6] if lb.startswith("Pegs | ")}
    if bad:                                           # a peg that runs through a card hung behind its tool: the tool rests on the card
        m.parts = [p for p in m.parts if p.label not in bad]
        print("removed pegs:", sorted(bad))
        rep = check(m, **kw)
    (out / "check.txt").write_text(rep["text"] + "\n", encoding="utf-8")
    print(rep["text"][:3000])
    export(m, out / "workshop.glb"); export(m, out / "workshop.step")
    from cadanything.drawing import draw
    d = out / "drawings"; d.mkdir(exist_ok=True)
    for obj, (num, cfg) in DRAWINGS.items():
        for ext in ("pdf", "png"):
            draw(m.object_model(obj), d / f"{num}_{obj.lower().replace(' ', '-')}.{ext}", title=obj, number=num, cfg=cfg, date=DATE)
    print("drawings:", len(DRAWINGS))


if __name__ == "__main__":                 # (the guard also keeps the process pool's workers from building)
    import time
    t = time.time()
    m = build()
    print(f"{len(m.parts)} parts, {len(m.objects())} objects in {time.time() - t:.1f} s")
    outputs(m, HERE / "out")
    print(f"done in {time.time() - t:.0f} s")
