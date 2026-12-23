"""Office pieces: a task chair on a five-star base, a monitor on a stand, ring (round) desks, a sit-stand desk, linear and drum
pendants, spiral ducts, steel windows, a mobile whiteboard, and floor boards of random lengths. Every builder returns
[(label, shape, material)] in its own frame: mm, z up, the floor at z = 0, the object's front toward -y.

    from cadanything.library import office as O
    model.extend("Chair 1", O.office_chair(back_h=490, base_rot=12), x=..., y=..., yaw_deg=...)
    model.extend("Desk A", O.ring_desk(1500, 700, legs=[(0, 1300)]), x=..., y=...)
    for lb, s, mat in O.random_boards((-6500, 14000), 600, 9000, 182): model.add(f"Floor | {lb}", s, mat)

Plants for an office (Monstera, palm, planters) are in cadanything.library.plants.
"""
import math

import cadquery as cq
import numpy as np

from .. import shapes as S
from ..model import place


def _rrect_wire_pts(w, h, r, n=6):
    pts = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def office_chair(seat_h=470, seat_w=500, seat_d=480, back_w=480, back_h=560, base_r=330, frame="chair_white",
                 mesh="chair_mesh", cushion="chair_cushion", caster="caster_grey", tilt_deg=10, base_rot=0.0, back_gap=70):
    """A task chair: five-star base on casters, gas lift, cushioned seat, mesh back in a white frame, two armrests.
    Front toward -y."""
    out = []
    hub_z = 95
    for k in range(5):
        a = math.radians(90 + base_rot + 72 * k)
        end = (base_r * math.cos(a), base_r * math.sin(a))
        leg = cq.Workplane("XY").polyline([(0, -26), (base_r - 10, -16), (base_r - 10, 16), (0, 26)]).close().extrude(34) \
            .translate((0, 0, hub_z - 30)).rotate((0, 0, 0), (0, 0, 1), math.degrees(a))
        out.append(("base leg", leg, frame))
        out.append(("caster", S.cyl(28, 44, at=(end[0] * 0.97, end[1] * 0.97, 30), axis="z").translate((0, 0, -30)).union(
            cq.Workplane("YZ").circle(30).extrude(40).translate((end[0] * 0.97 - 20, end[1] * 0.97, 30))), caster))
    out.append(("hub", S.cyl(48, 60, at=(0, 0, hub_z - 30)), frame))
    out.append(("gas lift", S.cyl(25, seat_h - 90 - hub_z, at=(0, 0, hub_z + 30)), "black_plastic"))
    out.append(("seat shell", S.rounded_box(seat_w - 20, seat_d - 20, 40, r_v=60, at=(0, 0, seat_h - 100)), frame))
    out.append(("seat cushion", S.cushion(seat_w, seat_d, 65, r=70, puff=0.10, at=(0, 0, seat_h - 62)), cushion))
    # back: a white frame (rounded rectangle tube) with a mesh panel, tilted back about the seat's rear edge
    zb = seat_h + back_gap
    pts = _rrect_wire_pts(back_w, back_h, 90)
    ring = cq.Workplane("XZ").polyline(pts).close().offset2D(12).extrude(-22).cut(
        cq.Workplane("XZ").polyline(pts).close().offset2D(-4).extrude(-40).translate((0, -8, 0)))
    panel = cq.Workplane("XZ").polyline(pts).close().extrude(-6).translate((0, -10, 0))
    yb = seat_d / 2 + 20
    for lb, s, mat in (("back frame", ring, frame), ("back mesh", panel, mesh)):
        s = s.translate((0, 13, back_h / 2)).rotate((0, 0, 0), (1, 0, 0), -tilt_deg).translate((0, yb, zb))
        out.append((lb, s, mat))
    out.append(("back support", S.bx(-30, 30, seat_d / 2 - 60, yb + 10, seat_h - 110, zb + 60), frame))
    for sx in (-1, 1):
        x = sx * (seat_w / 2 + 25)
        out.append(("arm post", S.bx(x - 14, x + 14, -40, 40, seat_h - 90, seat_h + 190), frame))
        out.append(("arm pad", S.rounded_box(70, 250, 28, r_v=30, at=(x, 0, seat_h + 190)), "black_plastic"))
    return out


def monitor(w=540, h=330, panel_t=22, bottom=105, frame="monitor_black", screen="screen"):
    """A desktop monitor on a stand: panel bottom `bottom` above the desk, screen toward -y."""
    return [("panel", S.rounded_box(w, panel_t, h, r_v=6, at=(0, 0, bottom)), frame),
            ("screen", S.bx(-w / 2 + 8, w / 2 - 8, -panel_t / 2 - 0.5, -panel_t / 2 + 0.5, bottom + 14, bottom + h - 8), screen),
            ("back housing", S.rounded_box(w * 0.55, 30, h * 0.5, r_v=20, at=(0, panel_t / 2 + 14, bottom + h * 0.2)), frame),
            ("neck", S.bx(-28, 28, panel_t / 2 + 20, panel_t / 2 + 50, 0, bottom + h * 0.45), frame),
            ("foot", S.cyl(110, 10, at=(0, panel_t / 2 + 40, 0)), frame)]


def ring_desk(r_out, r_in, a0_deg=0.0, a1_deg=360.0, top_z=740, t=25, legs=(), column_holes=(), top="desk_top",
              edge="desk_edge", leg_mat="leg_green"):
    """A round pod desk: an annulus (or a sector of one) at top_z, its edge band, and sled legs at the given plan
    points (x, y) with feet pointing outward. column_holes: (x, y, half side) cut through the top. Centre at the
    origin."""
    disc = cq.Workplane("XY").circle(r_out).circle(r_in).extrude(t).translate((0, 0, top_z - t))
    if (a1_deg - a0_deg) < 359:
        R = r_out + 50
        pts = [(0, 0)] + [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a))) for a in np.linspace(a0_deg, a1_deg, 24)]
        disc = disc.intersect(cq.Workplane("XY").polyline(pts).close().extrude(top_z + 10))
    for x, y, h in column_holes:
        disc = disc.cut(S.bx(x - h - 15, x + h + 15, y - h - 15, y + h + 15, 0, top_z + 5))
    out = [("top", disc, top)]
    for x, y in legs:
        a = math.atan2(y, x)
        ux, uy = math.cos(a), math.sin(a)
        post = S.bx(-30, 30, -40, 40, 0, top_z - t)
        out.append(("leg", place(post, x, y, 0, math.degrees(a) + 90), leg_mat))
        foot = S.bx(-25, 25, -260, 260, 0, 35)
        out.append(("leg foot", place(foot, x, y, 0, math.degrees(a)), leg_mat))

    return out


def sit_stand_desk(width=1600, depth=800, height=740, t=25, column=(50, 77), inset=130, foot_len=660, foot_w=80,
                   foot_h=28, bracket_len=560, bracket_h=40, crossbar_h=130, crossbar_t=20, r_corner=10, panel=True,
                   top="desk_top", frame="desk_frame"):
    """A sit-stand desk: the top (its upper face at `height`), two lifting columns `column` = (x, y) mm on feet along
    y, a bracket under the top on each column, a crossbar between the columns under the brackets, and a control
    panel under the front right edge. Nine parts with `panel`, eight without. Centre of the top at x = y = 0, the
    floor at z = 0, the front toward -y; columns `inset` mm in from the ends. Defaults: a 1600 x 800 mm desk."""
    if foot_len > depth or bracket_len > depth:
        raise ValueError("the feet and the brackets must not be longer than the desk is deep")
    cw, cd = column
    xc = width / 2 - inset
    z_top0 = height - t                         # underside of the top
    z_br0 = z_top0 - bracket_h                  # underside of the brackets
    out = [("top", S.rounded_box(width, depth, t, r_v=r_corner, at=(0, 0, z_top0)), top)]
    for side, x in (("left", -xc), ("right", xc)):
        out += [(f"foot {side}", S.bx(x - foot_w / 2, x + foot_w / 2, -foot_len / 2, foot_len / 2, 0, foot_h), frame),
                (f"column {side}", S.bx(x - cw / 2, x + cw / 2, -cd / 2, cd / 2, foot_h, z_br0), frame),
                (f"bracket {side}", S.bx(x - 35, x + 35, -bracket_len / 2, bracket_len / 2, z_br0, z_top0), frame)]
    out.append(("crossbar", S.bx(-xc + cw / 2, xc - cw / 2, -crossbar_t / 2, crossbar_t / 2, z_br0 - crossbar_h, z_br0), frame))
    if panel:
        out.append(("control panel", S.bx(xc - 260, xc - 140, -depth / 2 + 15, -depth / 2 + 75, z_top0 - 22, z_top0), frame))
    return out


def linear_pendant(length=1500, w=70, h=45, hang=900, body="lamp_white", emit="led_soft"):
    """A suspended linear light along x: an aluminium body, a glowing underside, two cables up `hang` mm."""
    return [("body", S.rounded_box(length, w, h, r_v=12, at=(0, 0, 0)), body),
            ("diffuser", S.bx(-length / 2 + 10, length / 2 - 10, -w / 2 + 8, w / 2 - 8, -1.5, 0.5), emit),
            ("cable", S.cyl(1.5, hang, at=(-length * 0.4, 0, h)), "cable_black"),
            ("cable", S.cyl(1.5, hang, at=(length * 0.4, 0, h)), "cable_black")]


def drum_pendant(r=260, h=280, hang=700, shade="lamp_white", emit="led_soft"):
    shell = S.cyl(r, h).cut(S.cyl(r - 6, h - 4, at=(0, 0, -1)))
    return [("shade", shell, shade), ("diffuser", S.cyl(r - 8, 3, at=(0, 0, 6)), emit),
            ("top cap", S.cyl(r - 6, 4, at=(0, 0, h - 4)), shade), ("cable", S.cyl(1.8, hang, at=(0, 0, h)), "cable_black")]


def spiral_duct(length, r, mat="duct_alu"):
    """A round duct along x (ribbed: a ring every 300 mm)."""
    body = cq.Workplane("YZ").circle(r).extrude(length).translate((-length / 2, 0, 0))
    out = [("duct", body, mat)]
    for x in np.arange(-length / 2 + 150, length / 2, 300):
        out.append(("duct rib", cq.Workplane("YZ").circle(r + 5).circle(r - 2).extrude(10).translate((x, 0, 0)), mat))
    return out


def steel_window(w, h, frame_t=60, depth=120, bars_v=1, bars_h=3, frame="window_frame", glass="window_glass"):
    """A steel factory window in a wall at y = 0 (the room side is -y): frame, glazing bars and glass."""
    outer = S.bx(-w / 2, w / 2, -10, depth - 10, 0, h)
    hole = S.bx(-w / 2 + frame_t, w / 2 - frame_t, -20, depth, frame_t, h - frame_t)
    out = [("frame", outer.cut(hole), frame), ("glass", S.bx(-w / 2 + frame_t, w / 2 - frame_t, depth / 2 - 3, depth / 2 + 3, frame_t, h - frame_t), glass)]
    for i in range(1, bars_v + 1):
        x = -w / 2 + w * i / (bars_v + 1)
        out.append(("glazing bar", S.bx(x - 12, x + 12, depth / 2 - 15, depth / 2 - 3, frame_t, h - frame_t), frame))
    for j in range(1, bars_h + 1):
        z = h * j / (bars_h + 1)
        out.append(("glazing bar", S.bx(-w / 2 + frame_t, w / 2 - frame_t, depth / 2 - 15, depth / 2 - 3, z - 10, z + 10), frame))
    return out


def mobile_whiteboard(w=1500, h=1000, z0=800, frame="wb_frame", board="wb_white"):
    out = [("board", S.bx(-w / 2, w / 2, -12, 12, z0, z0 + h), board),
           ("frame", S.bx(-w / 2 - 25, w / 2 + 25, -15, 15, z0 - 25, z0 + h + 25).cut(S.bx(-w / 2, w / 2, -20, 20, z0, z0 + h)), frame)]
    for sx in (-1, 1):
        x = sx * (w / 2 + 50)
        out.append(("upright", S.bx(x - 25, x + 25, -20, 20, 60, z0 + h + 120), frame))
        out.append(("foot", S.bx(x - 25, x + 25, -300, 300, 30, 60), frame))
        for y in (-270, 270):
            out.append(("castor", S.cyl(25, 30, at=(x, y, 0)), "caster_grey"))
    return out


def random_boards(x_range, y0, y1, board_w, lengths=(2100, 4200), t=20, seed=7, start_jitter=3000, mat="pine_floor"):
    """Floor boards along x between x_range, rows of width board_w from y0 to y1, top at z = 0: each row starts up to
    start_jitter before x_range[0] and runs on in random lengths (uniform in `lengths`), so the end joints stagger.
    Labels "board 0", "board 1", ...; a 0.8 mm chamfer on the top edges shows the seams."""
    rng = np.random.default_rng(seed)
    out, n = [], 0
    for y in np.arange(y0, y1, board_w):
        x = x_range[0] - rng.uniform(0, start_jitter)
        while x < x_range[1]:
            L = rng.uniform(*lengths)
            a, b = max(x, x_range[0]), min(x + L, x_range[1])
            if b - a > 60:
                out.append((f"board {n}", S.bx(a + 1, b - 1, y + 1, min(y + board_w, y1) - 1, -t, 0).edges(">Z").chamfer(0.8),
                            mat))
                n += 1
            x += L
    return out
