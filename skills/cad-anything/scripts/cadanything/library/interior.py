"""Parametric interior pieces (CadQuery, mm): cladding, windows, kitchen runs, chairs, shelves, lamps, tableware.
Same convention as library.furniture: each builder returns [(label, shape, material)] in the object's own frame,
x across, y depth with the FRONT facing -y, z up from the floor or the surface it stands on.

    from cadanything.library import interior as I
    model.extend("Chair 1", I.x_back_chair(seat_h=650), x=760, y=1530, yaw_deg=90)
"""
from __future__ import annotations

import math

import cadquery as cq

from .. import shapes as S


# ---------------------------------------------------------------------------------------------- surfaces
def plank_wall(length, height, plank=120, t=14, groove=3, z0=0.0, mat="pine", label="plank"):
    """Horizontal tongue-and-groove cladding: planks `plank` high along x, a V-groove between them (a small gap with
    chamfered edges), facing -y with its back at y = 0, on a 12 mm backing board behind (y 0 to 12)."""
    n = max(1, int(round(height / plank)))
    h = height / n
    P = [(f"{label} backing", S.bx(0, length, 0.0, 12.0, z0, z0 + height), mat)]     # the boards behind the grooves
    for i in range(n):
        za = z0 + i * h
        b = S.bx(0, length, -t, 0, za + groove / 2, za + h - groove / 2)
        b = S.safe_chamfer(b, "|X", min(2.0, groove)) if t > 6 else b
        P.append((f"{label} {i}", b, mat))
    return P


def floor_boards(length, width, board=140, t=14, stagger=0.37, lengths=(1200, 1800, 2400), gap=1.5, mat="oak_floor"):
    """Boards along x, rows across y, end joints staggered; top at z = 0."""
    P = []
    rows = max(1, int(math.ceil(width / board)))
    for r in range(rows):
        y0, y1 = r * board + gap / 2, min(width, (r + 1) * board) - gap / 2
        if y1 - y0 < 10:
            continue
        x = -((r * stagger) % 1.0) * lengths[r % len(lengths)]
        k = 0
        while x < length:
            L = lengths[(r + k) % len(lengths)]
            a, b = max(0.0, x), min(length, x + L)
            if b - a > 40:
                P.append((f"board {r}.{k}", S.bx(a + gap / 2, b - gap / 2, y0, y1, -t, 0), mat))
            x += L
            k += 1
    return P


# ---------------------------------------------------------------------------------------------- openings
def window_frame(w, h, depth=70, frame=55, mullions=(), transoms=(), glass_t=8, frame_mat="black_frame", glass_mat="glass"):
    """A window in its own frame: outer frame `frame` wide, optional mullions (x positions) and transoms (z), glass
    in the middle of the depth. Origin at the bottom centre of the frame's front face."""
    P = []
    outer = S.bx(-w / 2, w / 2, 0, depth, 0, h)
    inner = S.bx(-w / 2 + frame, w / 2 - frame, -1, depth + 1, frame, h - frame)
    P.append(("frame", outer.cut(inner), frame_mat))
    for x in mullions:
        P.append((f"mullion {x:.0f}", S.bx(x - frame / 3, x + frame / 3, 4, depth - 4, frame, h - frame), frame_mat))
    for z in transoms:
        P.append((f"transom {z:.0f}", S.bx(-w / 2 + frame, w / 2 - frame, 4, depth - 4, z - frame / 3, z + frame / 3), frame_mat))
    P.append(("glass", S.bx(-w / 2 + frame, w / 2 - frame, depth / 2 - glass_t / 2, depth / 2 + glass_t / 2, frame, h - frame), glass_mat))
    return P


def gable_window(base, height, depth=70, frame=50, frame_mat="black_frame", glass_mat="glass"):
    """A triangular window for a gable end: base width, apex height; origin at the bottom centre, front at y = 0."""
    import cadquery as cq
    tri = cq.Workplane("XZ").polyline([(-base / 2, 0), (base / 2, 0), (0, height)]).close().extrude(-depth)
    k = frame / math.sin(math.atan2(height, base / 2))
    inner_h = height - frame - k
    inner_b = (base / 2) * inner_h / height
    inner = cq.Workplane("XZ").workplane(offset=1).polyline([(-inner_b, frame), (inner_b, frame), (0, frame + inner_h)]).close().extrude(-depth - 2)
    glass = cq.Workplane("XZ").workplane(offset=-depth / 2 + 4).polyline([(-inner_b, frame), (inner_b, frame), (0, frame + inner_h)]).close().extrude(-8)
    return [("frame", tri.cut(inner), frame_mat), ("glass", glass, glass_mat)]


# ---------------------------------------------------------------------------------------------- kitchen
def kitchen_run(length, depth=600, h=900, top_t=38, plinth=100, doors=None, door_gap=3, overhang=20,
                top_mat="worktop", body_mat="carcass", door_mat="door", plinth_mat="plinth", handle_mat=None):
    """Base cabinets with a worktop: carcass, plinth recess, doors (count or widths), top with a front overhang.
    Front at y = -depth/2."""
    P = []
    d0, d1 = -depth / 2, depth / 2
    P.append(("worktop", S.rounded_box(length, depth + overhang, top_t, r_v=2, at=(0, -overhang / 2, h - top_t)), top_mat))
    P.append(("carcass", S.bx(-length / 2, length / 2, d0 + 20, d1, plinth, h - top_t), body_mat))
    P.append(("plinth", S.bx(-length / 2 + 2, length / 2 - 2, d0 + 60, d1, 0, plinth), plinth_mat))
    n = doors if isinstance(doors, int) else max(1, round(length / 500))
    widths = doors if isinstance(doors, (list, tuple)) else [length / n] * n
    x = -length / 2
    for i, wd in enumerate(widths):
        a, b = x + door_gap / 2, x + wd - door_gap / 2
        P.append((f"door {i}", S.rounded_box(b - a, 19, h - top_t - plinth - door_gap * 2, r_v=1.5,
                                             at=((a + b) / 2, d0 + 10.5, plinth + door_gap)), door_mat))
        if handle_mat:
            P.append((f"handle {i}", S.bx(a + 30, a + 42, d0 - 22, d0 + 1, h - top_t - 180, h - top_t - 40), handle_mat))
        x += wd
    return P


def wall_cabinets(length, depth=330, h=700, doors=None, door_gap=3, body_mat="carcass", door_mat="door"):
    """Wall cabinets, back at y = depth/2, bottom at z = 0 (place them at their mounting height)."""
    P = [("carcass", S.bx(-length / 2, length / 2, -depth / 2 + 20, depth / 2, 0, h), body_mat)]
    n = doors if isinstance(doors, int) else max(1, round(length / 450))
    w = length / n
    for i in range(n):
        a = -length / 2 + i * w + door_gap / 2
        P.append((f"door {i}", S.rounded_box(w - door_gap, 19, h - door_gap, r_v=1.5, at=(a + (w - door_gap) / 2, -depth / 2 + 10.5, door_gap / 2)), door_mat))
    return P


def undermount_sink(w=500, d=400, depth=180, wall=12, mat="ceramic_white"):
    """A sink bowl hanging under a worktop cut-out: origin at the top centre (the worktop's top)."""
    outer = S.rounded_box(w, d, depth, r_v=60, at=(0, 0, -depth))
    inner = S.rounded_box(w - 2 * wall, d - 2 * wall, depth, r_v=50, at=(0, 0, -depth + wall))
    return [("bowl", outer.cut(inner), mat)]


def gooseneck_faucet(h=330, reach=200, r=13, base_r=26, mat="chrome"):
    """A tall faucet: a base, a column and a swan neck over the bowl (toward -y). Origin on the worktop."""
    pts = [(0, 0, 40), (0, 0, h * 0.7), (0, -reach * 0.25, h), (0, -reach * 0.8, h * 0.95), (0, -reach, h * 0.72)]
    return [("base", S.cyl(base_r, 40), mat), ("neck", S.spline_tube(pts, r), mat)]


# ---------------------------------------------------------------------------------------------- dining
def x_back_chair(seat_h=650, seat_w=420, seat_d=420, back_h=1000, leg=38, rail=28, slats=5, foot_rail_h=280,
                 mat="chair_wood"):
    """A counter-height chair with an X back: four square legs (the back ones run up into the back posts), a slatted
    seat, two top rails and crossed back bars, and foot rails. Front toward -y."""
    P = []
    w2, d2 = seat_w / 2, seat_d / 2
    seat_t = 22
    for sx in (-w2, w2 - leg):
        P.append((f"front leg {sx:.0f}", S.bx(sx, sx + leg, -d2, -d2 + leg, 0, seat_h - seat_t), mat))
        P.append((f"back post {sx:.0f}", S.bx(sx, sx + leg, d2 - leg, d2, 0, back_h), mat))
    gap = 6
    sw = (seat_d - (slats - 1) * gap) / slats
    for i in range(slats):
        y0 = -d2 + i * (sw + gap)
        P.append((f"seat slat {i}", S.rounded_box(seat_w + 20, sw, seat_t, r_v=2, r_top=3, at=(0, y0 + sw / 2, seat_h - seat_t)), mat))
    for z in (seat_h - seat_t - 70, ):
        P.append(("apron front", S.bx(-w2 + leg, w2 - leg, -d2, -d2 + 20, z, z + 60), mat))
        P.append(("apron back", S.bx(-w2 + leg, w2 - leg, d2 - 20, d2, z, z + 60), mat))
        for sx in (-w2, w2 - 20):
            P.append((f"apron side {sx:.0f}", S.bx(sx, sx + 20, -d2 + leg, d2 - leg, z, z + 60), mat))
    zb0, zb1 = seat_h + 40, back_h - 90
    P.append(("top rail", S.bx(-w2 + leg, w2 - leg, d2 - leg + 6, d2 - 6, back_h - 80, back_h - 8), mat))
    P.append(("mid rail", S.bx(-w2 + leg, w2 - leg, d2 - leg + 8, d2 - 8, zb0 - 6, zb0 + rail), mat))
    yb = d2 - leg / 2
    for a, b in (((-w2 + leg, zb0 + rail), (w2 - leg, zb1)), ((w2 - leg, zb0 + rail), (-w2 + leg, zb1))):
        p0, p1 = (a[0], yb, a[1]), (b[0], yb, b[1])
        L = math.dist(p0, p1)
        ang = math.degrees(math.atan2(p1[2] - p0[2], p1[0] - p0[0]))
        bar = S.bx(-L / 2, L / 2, -9, 9, -14, 14).rotate((0, 0, 0), (0, 1, 0), -ang).translate(((p0[0] + p1[0]) / 2, yb, (p0[2] + p1[2]) / 2))
        P.append((f"x bar {ang:.0f}", bar, mat))
    for y in (-d2 + leg / 2, d2 - leg / 2):
        P.append((f"foot rail {y:.0f}", S.bx(-w2 + leg, w2 - leg, y - 12, y + 12, foot_rail_h, foot_rail_h + 24), mat))
    return P


def peninsula(length, width, h=920, top_t=40, end_r=180, base_inset=(150, 0, 250, 0), top_mat="worktop", base_mat="door"):
    """A dining peninsula: a top with its free end's corners rounded (end at y = -width/2), on a closed base inset
    (front, back, free end, wall end) from the top's edges."""
    top = S.bx(-length / 2, length / 2, -width / 2, width / 2, h - top_t, h)
    try:
        top = top.edges("|Z and <Y").fillet(end_r)
    except Exception:
        pass
    f, bk, e, w = base_inset
    base = S.bx(-length / 2 + f, length / 2 - bk, -width / 2 + e, width / 2 - w, 0, h - top_t)
    return [("top", top, top_mat), ("base", base, base_mat)]


def placemat(r=190, t=4, mat="woven"):
    return [("mat", S.cyl(r, t), mat)]


def plate(d=270, h=24, rim=0.18, mat="ceramic_white"):
    r = d / 2
    prof = [(r * 0.55, 0), (r * 0.62, 2), (r * (1 - rim), 6), (r, h * 0.8), (r, h), (r - 4, h), (r * (1 - rim) - 3, 9), (0, 9)]
    return [("plate", S.lathe([(p[0], p[1]) for p in prof]), mat)]


def bowl(d=160, h=60, wall=5, mat="ceramic_white"):
    r = d / 2
    return [("bowl", S.shell_lathe([(r * 0.45, 0), (r * 0.85, h * 0.45), (r, h)], wall), mat)]


def candle(r=11, h=200, holder_r=24, holder_h=25, mat="wax", holder_mat="brass"):
    return [("holder", S.cyl(holder_r, holder_h), holder_mat), ("candle", S.cyl(r, h, at=(0, 0, holder_h)), mat)]


# ---------------------------------------------------------------------------------------------- walls and light
def floating_shelf(length, depth=220, t=30, bracket=True, mat="shelf_white", bracket_mat="shelf_white"):
    """A wall shelf, back at y = depth/2, top at z = 0, with two triangular brackets under it."""
    P = [("board", S.rounded_box(length, depth, t, r_v=2, at=(0, 0, -t)), mat)]
    if bracket:
        for x in (-length / 2 + 80, length / 2 - 100):
            tri = cq.Workplane("YZ").polyline([(depth / 2, -t), (depth / 2 - depth * 0.8, -t), (depth / 2, -t - depth * 0.8)]).close().extrude(20)
            P.append((f"bracket {x:.0f}", tri.translate((x, 0, 0)), bracket_mat))
    return P


def tripod_floor_lamp(h=1550, shade_r=200, shade_h=300, spread=330, leg_r=11, shade_mat="lamp_linen", leg_mat="pale_wood",
                      bulb_mat=None):
    """A tripod floor lamp: three splayed legs meeting under a drum shade."""
    P = []
    top = (0, 0, h - shade_h - 40)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        P.append((f"leg {k}", S.tube([(spread * math.cos(a), spread * math.sin(a), 0), top], leg_r), leg_mat))
    P.append(("stem", S.cyl(12, 120, at=(0, 0, top[2])), leg_mat))
    shade = S.cyl(shade_r, shade_h, at=(0, 0, h - shade_h)).cut(S.cyl(shade_r - 3, shade_h + 2, at=(0, 0, h - shade_h - 1)))
    P.append(("shade", shade, shade_mat))
    if bulb_mat:
        P.append(("bulb", S.cyl(30, 70, at=(0, 0, h - shade_h * 0.6)), bulb_mat))
    return P


def picture_frame(w, h, depth=25, border=30, frame_mat="frame_wood", art_mat="art"):
    """A frame on a wall, back at y = 0, front toward -y; origin at its bottom centre."""
    outer = S.bx(-w / 2, w / 2, -depth, 0, 0, h)
    inner = S.bx(-w / 2 + border, w / 2 - border, -depth - 1, -depth + 8, border, h - border)
    return [("frame", outer.cut(inner), frame_mat), ("art", S.bx(-w / 2 + border, w / 2 - border, -depth + 8, -depth + 10, border, h - border), art_mat)]
