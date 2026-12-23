"""Parametric furniture and decor (CadQuery, mm). Each builder returns [(label, shape, material)] in the object's own
frame: x across, y depth with the FRONT facing -y, z up from the floor (or from the surface it stands on).
Every size is a parameter, so a scene sets them from its measurements; defaults are typical sizes.

    from cadanything.library import furniture as F
    model.extend("Sideboard", F.sideboard(w=1950, d=380, h=850), x=0, y=7700)
"""
from __future__ import annotations

import math

import cadquery as cq

from .. import shapes as S


def _mat(m, default):
    return m if m else default


# ---------------------------------------------------------------------------------------------- storage
def sideboard(w=1800, d=400, h=780, legs_h=180, bays=4, stiles_x=None, top_t=28, frame=28, leg=22, leg_inset=115,
              door_frame=20, top_mat="black_top", frame_mat="brass", panel_mat="cane", body_mat="dark"):
    """Credenza on four slim legs: a brass tube frame around `bays` doors with cane panels, a dark carcass behind, a
    top slab. stiles_x: x of the inner stiles (default: equal bays)."""
    P = []
    x0, x1 = -w / 2, w / 2
    zb, zt = legs_h, h - top_t
    P.append(("top", S.rounded_box(w, d, top_t, r_v=3, r_top=2, at=(0, 0, h - top_t)), top_mat))
    P.append(("carcass", S.bx(x0 + frame, x1 - frame, -d / 2 + 30, d / 2 - 4, zb + frame * 0.5, zt - frame * 0.5), body_mat))
    # frame: two end frames, top and bottom rails at the front and back
    for sx in (x0, x1 - frame):
        for sy in (-d / 2, d / 2 - frame):
            P.append((f"post {sx:.0f} {sy:.0f}", S.bx(sx, sx + frame, sy, sy + frame, zb, zt), frame_mat))
        P.append((f"end rail low {sx:.0f}", S.bx(sx, sx + frame, -d / 2, d / 2, zb, zb + frame), frame_mat))
        P.append((f"end rail high {sx:.0f}", S.bx(sx, sx + frame, -d / 2, d / 2, zt - frame, zt), frame_mat))
    for sy in (-d / 2, d / 2 - frame):
        P.append((f"rail low {sy:.0f}", S.bx(x0, x1, sy, sy + frame, zb, zb + frame), frame_mat))
        P.append((f"rail high {sy:.0f}", S.bx(x0, x1, sy, sy + frame, zt - frame, zt), frame_mat))
    xs = stiles_x if stiles_x else [x0 + w * k / bays for k in range(1, bays)]
    edges = [x0 + frame] + [x for s in xs for x in (s - frame / 2, s + frame / 2)] + [x1 - frame]
    for s in xs:
        P.append((f"stile {s:.0f}", S.bx(s - frame / 2, s + frame / 2, -d / 2, -d / 2 + frame, zb + frame, zt - frame), frame_mat))
    # doors: a brass border with a cane panel, slightly behind the front of the frame
    for i in range(len(edges) // 2):
        a, b = edges[2 * i] + 3, edges[2 * i + 1] - 3
        za, zc = zb + frame + 3, zt - frame - 3
        yf = -d / 2 + 6
        ring = S.bx(a, b, yf, yf + 18, za, zc).cut(S.bx(a + door_frame, b - door_frame, yf - 1, yf + 19, za + door_frame, zc - door_frame))
        P.append((f"door frame {i}", ring, frame_mat))
        P.append((f"door panel {i}", S.bx(a + door_frame, b - door_frame, yf + 8, yf + 12, za + door_frame, zc - door_frame), panel_mat))
    for sx in (x0 + leg_inset, x1 - leg_inset - leg):
        for sy in (-d / 2 + 12, d / 2 - 12 - leg):
            P.append((f"leg {sx:.0f} {sy:.0f}", S.bx(sx, sx + leg, sy, sy + leg, 0, zb), frame_mat))
    return P


def side_table_cube(w=350, d=370, h=470, r=6, mat="marble_gold"):
    return [("block", S.rounded_box(w, d, h, r_v=r, r_top=r, r_bottom=2), mat)]


# ---------------------------------------------------------------------------------------------- wall pieces
def round_mirror(r=530, ring=28, depth=30, frame_mat="white_frame", glass_mat="mirror"):
    """A round mirror hanging flat on a wall: its back at y = 0, the face toward -y, centre at x = 0, z = 0."""
    ring_s = (cq.Workplane("XZ").circle(r).circle(r - ring).extrude(depth))       # XZ extrudes along -y
    ring_s = S.safe_fillet(ring_s, "<Y", ring * 0.45)
    glass = cq.Workplane("XZ").circle(r - ring + 2).extrude(depth * 0.35)
    return [("frame", ring_s, frame_mat), ("glass", glass, glass_mat)]


def planter_shelf(shelf_w=1260, shelf_d=190, shelf_t=16, bowl_chord=670, bowl_sag=190, bowl_d=170, wall_gap=40,
                  mat="brass_satin", soil=True):
    """A thin shelf with a half-moon planter below it (a circular segment, hollow on top): front view of the planter is
    the segment, depth `bowl_d`. Shelf top at z = 0, back against the wall at y = 0."""
    R = (bowl_chord ** 2 / 4 + bowl_sag ** 2) / (2 * bowl_sag)
    zc = -(R - bowl_sag) - bowl_sag                     # circle centre below the shelf so the arc dips bowl_sag
    zc = R - bowl_sag
    seg = (cq.Workplane("XZ").center(0, -shelf_t + zc).circle(R).extrude(bowl_d)
           .intersect(S.bx(-bowl_chord / 2, bowl_chord / 2, -bowl_d - 1, 1, -shelf_t - bowl_sag - 1, -shelf_t)))
    seg = seg.translate((0, -wall_gap, 0))
    inner = (cq.Workplane("XZ").center(0, -shelf_t + zc).circle(R - 8).extrude(bowl_d - 16).translate((0, -8, 0))
             .intersect(S.bx(-bowl_chord / 2 + 8, bowl_chord / 2 - 8, -bowl_d, 0, -shelf_t - bowl_sag + 8, -shelf_t + 1)))
    seg = seg.cut(inner.translate((0, -wall_gap, 0)))
    P = [("shelf", S.rounded_box(shelf_w, shelf_d, shelf_t, r_v=4, at=(0, -shelf_d / 2 - 2, -shelf_t)), mat),
         ("planter", seg, mat)]
    if soil:
        P.append(("soil", S.bx(-bowl_chord / 2 + 30, bowl_chord / 2 - 30, -wall_gap - bowl_d + 14, -wall_gap - 10,
                                -shelf_t - 30, -shelf_t - 4), "soil"))
    return P


# ---------------------------------------------------------------------------------------------- lamps
def table_lamp(shade_r=65, shade_h=270, base_r=40, black_h=120, grey_h=265, neck_h=20, shade_mat="lamp_linen",
               upper_mat="black_ceramic", lower_mat="grey_ceramic"):
    """Column lamp: grey lower block, black upper block, brass neck and a drum shade (z from the surface it stands on)."""
    z = 0
    P = [("base lower", S.rounded_box(base_r * 1.6, base_r * 1.6, grey_h, r_v=base_r * 0.55, r_top=6), lower_mat)]
    z += grey_h
    P.append(("base upper", S.cushion(base_r * 1.9, base_r * 1.9, black_h, r=base_r * 0.8, puff=0.06, at=(0, 0, z)), upper_mat))
    z += black_h
    P.append(("neck", S.cyl(9, neck_h + 20, at=(0, 0, z - 10)), "brass"))
    z += neck_h
    P.append(("shade", S.shell_lathe([(shade_r, 0), (shade_r, shade_h)], 2.5, at=(0, 0, z)), shade_mat))
    P.append(("bulb", S.cyl(18, 60, at=(0, 0, z + 40)), "bulb"))
    return P


def floor_lamp_two_domes(stem_x=0, stem_h=1880, up_r=140, up_z=1760, low_r=160, low_z=1290, low_dx=-430,
                         collar=(1020, 1220), base_r=150, mat_dome="white_dome", mat_stem="brass"):
    """Two-head floor lamp: an uplighter bowl on top of the stem and a downlight dome on an arm."""
    P = [("base", S.cushion(base_r * 2, base_r * 2, 26, r=base_r * 0.9, puff=0.03), "black_metal"),
         ("stem", S.cyl(9, stem_h, at=(stem_x, 0, 20)), mat_stem),
         ("collar", S.cyl(13, collar[1] - collar[0], at=(stem_x, 0, collar[0])), "copper")]
    up = S.shell_lathe([(18, 0), (up_r * 0.7, up_r * 0.4), (up_r, up_r * 0.95)], 3.0, at=(stem_x, 0, up_z - up_r * 0.95))
    P.append(("upper dome", up, mat_dome))
    P.append(("upper glow", S.cyl(up_r * 0.85, 4, at=(stem_x, 0, up_z - 40)), "lamp_glow"))
    low = S.shell_lathe([(low_r, 0), (low_r * 0.92, low_r * 0.45), (low_r * 0.6, low_r * 0.85), (20, low_r)], 3.0,
                        at=(stem_x + low_dx, 0, low_z))
    P.append(("lower dome", low, mat_dome))
    P.append(("lower glow", S.cyl(low_r * 0.8, 4, at=(stem_x + low_dx, 0, low_z + 30)), "lamp_glow"))
    P.append(("arm", S.tube([(stem_x, 0, collar[1] + 40), (stem_x + low_dx * 0.98, 0, low_z + low_r * 0.98)], 7), mat_stem))
    return P


# ---------------------------------------------------------------------------------------------- tableware and decor
def wine_glass(h=205, bowl_r=42, wine_level=0.42, glass="glass", wine="red_wine"):
    """A stemmed glass: foot, stem and a thin-walled bowl, with wine to `wine_level` of the bowl height."""
    bowl_z0 = h * 0.40
    foot = S.lathe([(32, 0), (33, 2.5), (6, 6), (0, 6)])
    stem = S.cyl(3.8, bowl_z0 - 4, at=(0, 0, 4))
    outer = [(6, bowl_z0), (bowl_r * 0.85, bowl_z0 + 22), (bowl_r, bowl_z0 + 55), (bowl_r * 0.92, h - 25), (bowl_r * 0.8, h)]
    bowl = S.spline_lathe([(0.0, bowl_z0 - 2)] + outer)
    inner = S.spline_lathe([(0.0, bowl_z0 + 3)] + [(max(r - 1.6, 0.5), z + 1.5) for r, z in outer[1:]] + [(bowl_r * 0.8 - 1.6, h + 2)])
    bowl = bowl.cut(inner)
    glass_s = foot.union(stem).union(bowl)
    lz = bowl_z0 + (h - bowl_z0) * wine_level
    wine_s = S.spline_lathe([(0.0, bowl_z0 + 3.5), (bowl_r * 0.84, bowl_z0 + 23), (bowl_r - 1.8, min(lz, bowl_z0 + 54)), (bowl_r - 1.9, lz)])
    return [("glass", glass_s, glass), ("wine", wine_s, wine)]


def cocktail_shaker(h=280, r=36, mat="brass_satin"):
    """Cobbler shaker: a straight tin, a stepped strainer and a small cap (straight lathe, no overshoot)."""
    prof = [(r * 0.94, 0), (r, 3), (r, h * 0.58), (r * 0.96, h * 0.60), (r * 0.9, h * 0.62), (r * 0.9, h * 0.74),
            (r * 0.62, h * 0.86), (r * 0.5, h * 0.88), (r * 0.5, h * 0.93), (r * 0.56, h * 0.94), (r * 0.56, h), (0, h)]
    return [("shaker", S.lathe(prof), mat)]


def round_tray(r=260, h=45, tiers=2, mat="brass_dark"):
    """Round tray with a ribbed rim; a smaller second tier on top."""
    P = []
    z = 0
    for k in range(tiers):
        rr = r * (1 - 0.18 * k); hh = h * (0.55 if k else 0.45)
        prof = [(rr * 0.94, 0), (rr, 4), (rr, hh - 3), (rr - 6, hh), (rr - 10, hh), (rr - 10, 8), (0.0, 8)]
        P.append((f"tier {k}", S.lathe(prof, at=(0, 0, z)), mat))
        z += hh * (0.5 if k == 0 else 1)
    return P


def ovoid_vase(r=100, h=350, mouth_r=55, mat="crackle_white"):
    prof = [(r * 0.62, 0), (r * 0.9, h * 0.12), (r, h * 0.45), (r * 0.92, h * 0.78), (mouth_r * 1.05, h * 0.96), (mouth_r, h)]
    v = S.spline_lathe(prof)
    v = v.cut(S.cyl(mouth_r - 8, h, at=(0, 0, h * 0.35)))
    return [("vase", v, mat)]


def knot_sculpture(size=200, tube_r=34, mat="travertine"):
    """A trefoil knot of a thick round bar (a decorative 'stone knot'), standing on its lower loops."""
    pts = []
    for k in range(73):
        t = 2 * math.pi * k / 72
        x = math.sin(t) + 2 * math.sin(2 * t)
        z = math.cos(t) - 2 * math.cos(2 * t)
        y = -math.sin(3 * t)
        pts.append((x, y, z))
    s = size / 6.2
    pts = [(x * s, y * s * 1.1, z * s) for x, y, z in pts]
    zmin = min(p[2] for p in pts)
    pts = [(x, y, z - zmin + tube_r) for x, y, z in pts]
    path = cq.Workplane("XY").spline(pts[:-1], periodic=True)
    p0, p1 = cq.Vector(*pts[0]), cq.Vector(*pts[1])
    d = (p1 - p0).normalized()
    a = cq.Vector(0, 0, 1) if abs(d.z) < 0.9 else cq.Vector(1, 0, 0)
    plane = cq.Plane(origin=tuple(p0), xDir=tuple(d.cross(a).normalized()), normal=tuple(d))
    knot = cq.Workplane(plane).circle(tube_r).sweep(path, isFrenet=False)
    return [("knot", knot, mat)]


def u_sculpture(w=210, h=200, t=55, mat="gold"):
    """A chunky U (horseshoe) standing upright."""
    r = w / 2 - t / 2
    arc = (cq.Workplane("XZ").center(0, r + t / 2).circle(r + t / 2).circle(r - t / 2).extrude(t / 2, both=True)
           .intersect(S.bx(-w, w, -t, t, 0, r + t / 2)))
    legs = [S.cyl(t / 2, h - (r + t / 2), at=(sx * r, 0, r + t / 2)) for sx in (-1, 1)]
    u = arc
    for l in legs:
        u = u.union(l)
    return [("u", S.safe_fillet(u, None, 6), mat)]


def pretzel(size=110, tube_r=12, mat="clay_pink"):
    return [(lb, s, mat) for lb, s, _ in knot_sculpture(size, tube_r)]


# ---------------------------------------------------------------------------------------------- seating
def pouf_ribbed(r=270, h=430, base_r=210, base_h=50, ribs=18, rib_depth=9, body_mat="boucle_white", base_mat="brass"):
    """Round pouf: a soft ribbed body on a brass ring base."""
    body_h = h - base_h + 8
    prof = [(base_r * 1.02, 0), (r * 0.93, body_h * 0.12), (r, body_h * 0.45), (r * 0.97, body_h * 0.72),
            (r * 0.8, body_h * 0.92), (r * 0.45, body_h * 0.995), (0.01, body_h)]
    body = S.spline_lathe(prof, at=(0, 0, base_h - 8))
    grooves = None
    for k in range(ribs):
        a = 2 * math.pi * k / ribs
        g = (cq.Workplane("XY").circle(rib_depth * 1.3).extrude(body_h * 0.82)
             .translate((math.cos(a) * (r + rib_depth * 0.55), math.sin(a) * (r + rib_depth * 0.55), base_h + body_h * 0.05)))
        grooves = g if grooves is None else grooves.union(g)
    try:
        body = body.cut(grooves)
    except Exception:
        pass
    base = S.lathe([(base_r, 0), (base_r, base_h), (base_r - 6, base_h), (base_r - 6, 4), (0, 4)])
    return [("body", body, body_mat), ("base", base, base_mat)]


def channel(w, t, h, at=(0, 0, 0)):
    """One stuffed upholstery channel: a capsule standing upright (round sides, round top)."""
    r = min(w, t) * 0.48
    c = S.rounded_box(w, t, h, r_v=r, r_top=r * 0.92, r_bottom=8)
    return c.translate(at)


def barrel_armchair(seat_w=530, seat_d=560, seat_h=435, base_z=80, back_h=800, arm_h=680, arm_w=240, channel_t=190,
                    channels=6, arm_channels=2, mat="velvet_orange", base_mat="black_metal"):
    """Channel-tufted barrel armchair. The back is a half ring of stuffed capsule channels that touch each other and
    rise from the arm height at the sides to `back_h` at the middle; each arm is `arm_channels` capsules running
    forward to the seat front; a box seat cushion sits between them on a black swivel disc. Front faces -y, the
    seat front edge at y = -seat_d / 2, x = 0 at the middle."""
    P = []
    R = seat_w / 2 + arm_w / 2
    for k in range(channels):
        a = math.pi * (k + 0.5) / channels
        frac = math.sin(a)
        hh = arm_h + (back_h - arm_h) * frac ** 1.5
        cw = 2 * (R + channel_t * 0.15) * math.sin(math.pi / channels / 2) * 1.10
        x, y = R * math.cos(a), R * math.sin(a) * 0.82
        ch = channel(cw, channel_t, hh - base_z).rotate((0, 0, 0), (0, 0, 1), math.degrees(a) - 90).translate((x, y, base_z))
        P.append((f"back channel {k}", ch, mat))
    L = seat_d / 2 + 30
    cwa = arm_w / arm_channels
    for sx in (-1, 1):
        for j in range(arm_channels):
            xo = sx * (seat_w / 2 + cwa * (j + 0.5))
            hh = arm_h - j * 18
            P.append((f"arm {sx} channel {j}", channel(cwa * 1.08, L + 40, hh - base_z, at=(xo, -L / 2 + 20, base_z)), mat))
    P.append(("seat", S.cushion(seat_w + 30, seat_d, seat_h - base_z, r=70, puff=0.05, at=(0, 0, base_z)), mat))
    P.append(("swivel base", S.cushion(seat_w * 0.95, seat_w * 0.95, base_z - 6, r=seat_w * 0.46, puff=0.0, at=(0, 40, 0)), base_mat))
    return P


def throw_pillow(w=460, h=460, t=150, mat="linen_white", line_mat="ink", lines=True):
    """A square pillow standing upright (front -y), with a few drawn lines on its front (thin cords)."""
    P = [("pillow", S.cushion(w, t, h, r=w * 0.16, puff=0.10), mat)]
    if lines:
        y = -t / 2 - 3
        strokes = [[(-0.42, 0.85), (-0.05, 0.35), (0.25, 0.75), (0.45, 0.25)],
                   [(-0.40, 0.20), (-0.15, 0.55), (0.10, 0.10)],
                   [(-0.20, 0.95), (0.05, 0.62), (0.40, 0.92)]]
        for i, st in enumerate(strokes):
            pts = [(u * w, y + 2.5 * abs(math.sin(9 * u + j)), v * h) for j, (u, v) in enumerate(st)]
            try:
                P.append((f"line {i}", S.spline_tube(pts, 2.6), line_mat))
            except Exception:
                pass
    return P
