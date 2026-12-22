"""Parametric office pieces for the open-office example (proposed for cadanything.library). Every builder returns
[(label, shape, material)] in its own frame: mm, z up, the floor at z = 0, the object's front toward -y.
"""
import math
import sys
from pathlib import Path

import cadquery as cq
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills" / "cad-anything" / "scripts"))
from cadanything import shapes as S                       # noqa: E402
from cadanything.model import place                       # noqa: E402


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


def window(w, h, frame_t=60, depth=120, bars_v=1, bars_h=3, frame="window_frame", glass="window_glass"):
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


def pot_with_leaves(pot_r, pot_h, leaves, pot="pot_terracotta", leaf="leaf", stem="stem"):
    """A round planter with given leaves [(base, tip, width, kind)] in world-like local coordinates (pot base at the
    origin). Each leaf gets a thin stalk from the soil to its base."""
    out = [("pot", S.spline_lathe([(pot_r * 0.82, 0), (pot_r * 0.9, pot_h * 0.3), (pot_r, pot_h * 0.95), (pot_r * 1.02, pot_h)]), pot),
           ("soil", S.cyl(pot_r * 0.95, 8, at=(0, 0, pot_h - 30)), "soil")]
    from cadanything.library.plants import leaf_at
    for b, tp, wdt, kind in leaves:
        try:
            out.append(("leaf", leaf_at(b, tp, wdt, kind=kind, curl=0.25), leaf))
            p0 = (b[0] * 0.3, b[1] * 0.3, pot_h - 25)
            if math.dist(p0, b) > 20:
                out.append(("stalk", S.tube([p0, tuple(b)], 5 if kind == "broad" else 3), stem))
        except Exception:
            pass
    return out


# ---------------------------------------------------------------------------------------------- plants
def _frame_to(shape, origin, xdir, normal):
    """Move a shape built in its own XY frame (x along the leaf, z its face normal) to origin with those axes."""
    pl = cq.Plane(origin=tuple(map(float, origin)), xDir=tuple(map(float, xdir)), normal=tuple(map(float, normal)))
    return shape.moved(cq.Location(pl))


def monstera_leaf(L, W=None, slits=6, holes=True, thick=2.0, seed=0):
    """A split-leaf (Monstera) blade in its own frame: base at the origin, midrib along +x, face toward +z. Heart-
    shaped outline with basal lobes, deep slits from the edge toward the midrib, and a row of holes beside it."""
    rng = np.random.default_rng(seed)
    W = W or 0.85 * L
    ts = np.linspace(0, 1, 60)
    half = W / 2 * np.sin(np.pi * np.clip(ts, 0.02, 1) ** 0.75) ** 0.65
    side = [(L * t, h) for t, h in zip(ts, half)]
    lobe = [(-0.10 * L, 0.18 * W), (-0.06 * L, 0.30 * W), (0.02 * L, 0.36 * W)]   # basal lobes behind the base
    pts_up = lobe + [p for p in side if p[0] > 0.04 * L]
    def slitted(pts, sign):
        out = []
        cuts = sorted(rng.uniform(0.22, 0.86, slits))
        for x, y in pts:
            out.append((x, sign * y))
            for c in list(cuts):
                if x >= c * L:
                    cuts.remove(c)
                    yy = sign * y
                    depth = 0.55 + 0.2 * rng.random()
                    out += [(x - 0.012 * L, yy), (x - 0.005 * L, yy * (1 - depth)), (x + 0.005 * L, yy * (1 - depth)),
                            (x + 0.012 * L, yy)]
        return out
    up = slitted(pts_up, 1)
    down = slitted(pts_up, -1)[::-1]
    poly = [(0, 0)] + up + [(L, 0)] + down
    clean = []
    for p in poly:
        if not clean or math.dist(p, clean[-1]) > 0.5:
            clean.append(p)
    blade = cq.Workplane("XY").polyline(clean).close().extrude(thick)
    if holes:
        for t in np.linspace(0.3, 0.78, 4):
            for s in (-1, 1):
                r = 0.025 * L * (0.7 + 0.6 * rng.random())
                try:
                    blade = blade.cut(cq.Workplane("XY").ellipse(1.6 * r, r).extrude(thick + 2).translate((t * L, s * 0.16 * W, -1)))
                except Exception:
                    pass
    return blade.val()


def monstera(height, spread, pot_top, n=11, seed=0, leaf="leaf", stem="stem", split=True):
    """A Monstera in a planter: leaves on long stalks from the soil at pot_top, rising to `height` (floor to the top
    leaf) and spreading over `spread` (mm, across)."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        th = 2 * math.pi * i / n + rng.normal(0, 0.25)
        hfrac = 0.45 + 0.55 * (i % 4) / 3 * rng.uniform(0.8, 1.0)
        L = rng.uniform(0.26, 0.38) * spread
        reach = rng.uniform(0.15, 0.32) * spread
        zb = pot_top + (height - pot_top - 0.25 * L) * hfrac
        base = np.array([reach * math.cos(th), reach * math.sin(th), zb])
        soil = np.array([0.05 * spread * math.cos(th), 0.05 * spread * math.sin(th), pot_top - 20])
        mid = (soil + base) / 2 + np.array([0, 0, 0.15 * (zb - pot_top)])
        try:
            out.append(("stalk", S.spline_tube([tuple(soil), tuple(mid), tuple(base)], 6), stem))
        except Exception:
            out.append(("stalk", S.tube([tuple(soil), tuple(base)], 6), stem))
        outward = np.array([math.cos(th), math.sin(th), 0.0])
        droop = math.radians(rng.uniform(15, 45))
        xdir = outward * math.cos(droop) - np.array([0, 0, math.sin(droop)])
        side = np.cross([0, 0, 1.0], outward)
        normal = np.cross(xdir, side)
        if normal[2] < 0:
            normal = -normal
        twist = rng.normal(0, 0.3)
        normal = normal * math.cos(twist) + side * math.sin(twist)
        blade = None
        for kw in (({}, {"holes": False}, {"holes": False, "slits": 0}) if split else ({"holes": False, "slits": 0},)):
            try:
                b = monstera_leaf(L, W=(None if split else 0.38 * L), seed=seed * 100 + i, **kw)
                if b.isValid() and b.Volume() > 10:
                    blade = b; break
            except Exception:
                continue
        if blade is not None:
            out.append(("leaf", _frame_to(blade, base, xdir, normal), leaf))
    return out


def palm(height, spread, pot_top, n=12, leaflets=22, seed=0, leaf="leaf_palm", stem="stem"):
    """A Kentia/Areca-type palm: fronds on arching rachises from the soil, each with narrow leaflets on both sides,
    longest at mid-frond."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        th = 2 * math.pi * i / n + rng.normal(0, 0.3)
        lean = math.radians(rng.uniform(8, 38))
        Lf = rng.uniform(0.75, 1.0) * max(height - pot_top, 300) / max(math.cos(lean) * 0.85, 0.4)
        outward = np.array([math.cos(th), math.sin(th), 0.0])
        p0 = np.array([0.04 * spread * math.cos(th), 0.04 * spread * math.sin(th), pot_top - 20])
        d0 = outward * math.sin(lean) + np.array([0, 0, math.cos(lean)])
        p1 = p0 + d0 * 0.55 * Lf
        p2 = p1 + outward * min(0.45 * Lf, 0.4 * spread) + np.array([0, 0, -0.10 * Lf + 0.25 * Lf * math.cos(lean)])
        pts = [p0 + (p1 - p0) * t for t in (0, 0.5, 1.0)] + [p1 + (p2 - p1) * 0.5, p2]
        try:
            out.append(("rachis", S.spline_tube([tuple(p) for p in pts], 4), stem))
        except Exception:
            out.append(("rachis", S.tube([tuple(p0), tuple(p1), tuple(p2)], 4), stem))
        lfs = []
        for k in range(leaflets):
            t = 0.2 + 0.78 * k / (leaflets - 1)
            q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2
            tan = 2 * (1 - t) * (p1 - p0) + 2 * t * (p2 - p1); tan /= np.linalg.norm(tan)
            side = np.cross(tan, [0, 0, 1.0]); side /= (np.linalg.norm(side) + 1e-9)
            ll = (0.08 + 0.30 * math.sin(math.pi * min(t * 1.1, 1.0))) * Lf * 0.6
            for s in (-1, 1):
                dirv = s * side * 0.75 + tan * 0.55 - np.array([0, 0, 0.35]); dirv /= np.linalg.norm(dirv)
                nrm = np.cross(dirv, tan); nrm = nrm if nrm[2] > 0 else -nrm
                w = max(14.0, 0.06 * ll)
                poly = [(0, 0), (0.15 * ll, w / 2), (0.75 * ll, w / 2.4), (ll, 0), (0.75 * ll, -w / 2.4), (0.15 * ll, -w / 2)]
                blade = cq.Workplane("XY").polyline(poly).close().extrude(1.2).val()
                lfs.append(_frame_to(blade, q, dirv, nrm))
        out.append(("fronds", cq.Compound.makeCompound(lfs), leaf))
    return out


def planter(r, h, mat="pot_terracotta"):
    return [("pot", S.spline_lathe([(r * 0.82, 0), (r * 0.9, h * 0.3), (r, h * 0.95), (r * 1.02, h)]), mat),
            ("soil", S.cyl(r * 0.95, 8, at=(0, 0, h - 30)), "soil")]
