"""Wheels, brakes and suspension corners of the 2009 Citroën C4 five-door, parametric and detailed (CadQuery, mm).

    from c4_wheels import wheel_assembly, tyre_diameter
    parts = wheel_assembly(side=+1, front=True)      # [(label, shape, material)], centred on the hub, axle along y

Frame: the hub centre at the origin, the axle along y, the wheel's outer face toward +y for a left wheel (side=+1)
and toward -y for a right wheel (side=-1); z up. Place it at (x_axle, side * track / 2, tyre_diameter / 2).
No badges, logos or lettering anywhere (the hub cap is plain).

Sizes and where they come from:
- tyre 205/55 R16: stated in the brief; outside diameter computed from the code (631.9 mm).
- rim 16 x 6.5 in, five spokes: 16 in stated with the tyre; 6.5 in width and the spoke design typical of the C4's
  16 in alloys (not traced from a drawing).
- PCD 4 x 108 mm, centre bore 65.1 mm, M12 x 1.25 bolts: wheel-size.com, cararac.com, hubcentric-rings.com listings
  for the C4 I (2004-2010).
- brake discs: front vented 283 mm, rear solid 249 mm: typical of PSA C-segment parts listings for 1.6 litre cars;
  not verified for this car (the sources found give no disc sizes). Marked typical.
- MacPherson strut at the front and a torsion-beam trailing arm at the rear: the C4 I's layout (PSA PF2 platform),
  drawn schematically.
"""
from __future__ import annotations

import hashlib
import math
import pickle
import re
import sys
from pathlib import Path

import cadquery as cq
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
from cadanything.materials import define                     # noqa: E402

PCD, N_BOLTS, BORE = 108.0, 4, 65.1
DISC_FRONT, DISC_REAR = 283.0, 249.0
RIM_W_IN = 6.5
CACHE = HERE / ".cache"

define("tyre_rubber", "rubber", (26, 26, 27), rough=0.85)
define("tyre_sidewall", "rubber", (32, 32, 33), rough=0.75)
define("wheel_alloy", "metal", (196, 199, 203), rough=0.22)
define("wheel_alloy_dark", "metal", (120, 123, 128), rough=0.35)
define("hub_cap", "metal", (208, 210, 214), rough=0.15)
define("nut_steel", "metal", (175, 176, 178), rough=0.25)
define("brake_disc", "brushed", (150, 148, 145), rough=0.4)
define("brake_hat", "metal", (95, 90, 86), rough=0.6)
define("calliper", "metal", (58, 60, 63), rough=0.5)
define("strut_black", "metal", (30, 30, 32), rough=0.5)
define("spring_steel", "metal", (40, 42, 46), rough=0.4)


def tyre_diameter(code="205/55 R16"):
    """Outside diameter (mm) of a metric tyre code: rim diameter + 2 x section width x aspect ratio."""
    m = re.match(r"\s*(\d+)\s*/\s*(\d+)\s*Z?R\s*(\d+)", code.upper())
    if not m:
        raise ValueError(f"tyre code {code!r}: expected e.g. 205/55 R16")
    w, ar, rim = (float(g) for g in m.groups())
    return rim * 25.4 + 2 * w * ar / 100


def _parse(code):
    m = re.match(r"\s*(\d+)\s*/\s*(\d+)\s*Z?R\s*(\d+)", code.upper())
    return tuple(float(g) for g in m.groups())


def _revolve_y(profile):
    """Revolve a closed (r, y) profile about the y axis (the axle): returns a solid."""
    pts = [(float(r), float(y)) for r, y in profile]
    # draw in the XY plane with x = radius, y = axial; revolve about the y axis
    return cq.Workplane("XY").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()


def _rot_about_y(shape, deg):
    return shape.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), deg)


# ---------------------------------------------------------------------------------------------- tyre
def tyre(code="205/55 R16", sipes=56):
    w, ar, rim_in = _parse(code)
    D = tyre_diameter(code)
    R, rr = D / 2, rim_in * 25.4 / 2
    h = R - rr                                        # sidewall height
    prof = []
    for t in np.linspace(-1, 1, 23):                  # outer contour: flat tread, rounded shoulders, bulged sidewalls
        y = t * w / 2
        shoulder = max(0.0, abs(t) - 0.62) / 0.38
        r = R - 26 * shoulder ** 2.2
        prof.append((r, y))
    side = []
    for s in np.linspace(0, 1, 9)[1:]:                # sidewall down to the bead, bulging out by ~6 mm at mid-height
        r = R - 26 - s * (h - 26 - 6)
        y = w / 2 + 6 * math.sin(math.pi * s) - 8 * s
        side.append((r, y))
    bead = [(rr + 6, w / 2 - 16), (rr + 6, -(w / 2 - 16))]
    pts = [prof[-1]] + [(r, y) for r, y in side] + [bead[0], bead[1]] + [(r, -y) for r, y in reversed(side)] + list(prof)
    clean = []
    for p in pts:
        if not clean or math.dist(p, clean[-1]) > 0.5:
            clean.append(p)
    if math.dist(clean[0], clean[-1]) < 0.5:
        clean.pop()
    body = _revolve_y(clean)
    # circumferential grooves: four 9 mm grooves, 7 mm deep
    for yc in (-0.33 * w, -0.11 * w, 0.11 * w, 0.33 * w):
        ring = _revolve_y([(R - 7.5, yc - 4.5), (R + 5, yc - 4.5), (R + 5, yc + 4.5), (R - 7.5, yc + 4.5)])
        body = body.cut(ring)
    # lateral sipes on the two shoulder ribs and blocks on the centre ribs, cut in one go
    tools = []
    for k in range(sipes):
        a = 360.0 * k / sipes
        for (y0, y1, dep, wid) in ((0.37 * w, 0.52 * w, 6.0, 4.0), (-0.52 * w, -0.37 * w, 6.0, 4.0),
                                   (-0.06 * w, 0.06 * w, 4.0, 3.0)):
            b = cq.Workplane("XY").box(wid, y1 - y0, dep + 10, centered=(True, False, True)).val()
            b = b.translate(cq.Vector(0, y0, R - dep + (dep + 10) / 2))          # from the groove bottom to above the tread
            tools.append(_rot_about_y(b, a + (180.0 / sipes if y0 < 0 and y1 > 0 else 0.0)))
    body = body.cut(cq.Compound.makeCompound(tools))
    return body, D


# ---------------------------------------------------------------------------------------------- rim
def rim(rim_in=16, width_in=RIM_W_IN, spokes=5, side=1):
    """Barrel with flanges, a dished face with `spokes` spokes, the centre bore and bolt holes. Outer face toward
    +y*side."""
    rr = rim_in * 25.4 / 2                            # bead seat radius
    W = width_in * 25.4
    s = side
    # barrel section (r, y): outer flange, bead seat, drop centre, inner flange; 5 mm wall
    ob = [(rr + 18, W / 2 + 6), (rr + 18, W / 2), (rr, W / 2 - 4), (rr, W / 2 - 22), (rr - 14, W / 2 - 40), (rr - 14, -W / 2 + 40),
          (rr, -W / 2 + 22), (rr, -W / 2 + 4), (rr + 18, -W / 2), (rr + 18, -W / 2 - 6)]
    ib = [(rr + 12, -W / 2 - 6), (rr + 12, -W / 2 - 1), (rr - 6, -W / 2 + 6), (rr - 6, -W / 2 + 22), (rr - 20, -W / 2 + 40),
          (rr - 20, W / 2 - 40), (rr - 6, W / 2 - 22), (rr - 6, W / 2 + 6 - 12), (rr + 12, W / 2 + 1)]
    barrel = _revolve_y([(r, y * s) for r, y in ob] + [(r, y * s) for r, y in ib])
    # face: a dished disc from the hub to the barrel, 12 mm thick, its outer surface 18 mm inside the outer flange
    y_face = s * (W / 2 - 24)
    dish = [(BORE / 2, y_face - s * 40), (95, y_face - s * 40), (rr - 20, y_face), (rr - 4, y_face + s * 4),
            (rr - 4, y_face - s * 10), (rr - 22, y_face - s * 14), (95, y_face - s * 52), (BORE / 2, y_face - s * 52)]
    face = _revolve_y(dish)
    # windows between the spokes: rounded triangles between radius 95 and rr - 26
    tools = []
    for k in range(spokes):
        a0 = 360.0 * k / spokes + 360.0 / spokes / 2
        pts = []
        half = 360.0 / spokes / 2 - 9                 # angular half-width of a window, leaving ~18 deg spokes
        for ang in np.linspace(-half * 0.55, half * 0.55, 5):
            pts.append((105 * math.cos(math.radians(ang)), 105 * math.sin(math.radians(ang))))
        for ang in np.linspace(half, -half, 9):
            pts.append(((rr - 30) * math.cos(math.radians(ang)), (rr - 30) * math.sin(math.radians(ang))))
        win = (cq.Workplane("XZ").polyline(pts).close().extrude(-200).translate((0, -100, 0)).val())
        tools.append(_rot_about_y(win, a0))
    face = face.cut(cq.Compound.makeCompound(tools))
    # bore and bolt holes
    face = face.cut(cq.Workplane("XZ").circle(BORE / 2).extrude(-300).translate((0, -150, 0)).val())
    holes = [cq.Workplane("XZ").center(PCD / 2 * math.cos(2 * math.pi * k / N_BOLTS + math.pi / 4), PCD / 2 * math.sin(2 * math.pi * k / N_BOLTS + math.pi / 4))
             .circle(7.0).extrude(-300).translate((0, -150, 0)).val() for k in range(N_BOLTS)]
    face = face.cut(cq.Compound.makeCompound(holes))
    return barrel, face, y_face


def hub_cap_and_nuts(y_face, side=1):
    s = side
    cap = _revolve_y([(0, y_face - s * 36), (30, y_face - s * 36), (31, y_face - s * 30), (27, y_face - s * 26),
                      (14, y_face - s * 23), (0, y_face - s * 22)])
    nuts = []
    for k in range(N_BOLTS):
        a = 2 * math.pi * k / N_BOLTS + math.pi / 4
        x, z = PCD / 2 * math.cos(a), PCD / 2 * math.sin(a)
        hexa = cq.Workplane("XZ").polygon(6, 19.0).extrude(-s * 14).translate((x, y_face - s * 40, z)).val()
        dome = cq.Workplane("XZ").circle(7.5).extrude(-s * 4).translate((x, y_face - s * 26, z)).val()
        nuts.append(hexa.fuse(dome))
    return cap, nuts


# ---------------------------------------------------------------------------------------------- brakes and suspension
def brake(front=True, side=1, y_hub=18.0):
    """Disc (vented at the front), its hat up to the hub face at y_hub, and a calliper at the rear of the disc."""
    s = side
    Dd = DISC_FRONT if front else DISC_REAR
    t = 26.0 if front else 10.0
    yc = y_hub - s * 45.0                              # the braking surface, inboard of the hub face
    if front:
        plate = lambda y0: cq.Workplane("XZ").circle(Dd / 2).circle(Dd / 2 - 52).extrude(-9).translate((0, y0, 0)).val()
        disc = plate(yc - 13).fuse(plate(yc + 4))
        vanes = [cq.Workplane("XY").box(Dd / 2 - (Dd / 2 - 52) - 4, 8.0, 6.0).translate(((Dd / 2 - 26), yc, 0)).val()
                 for _ in range(1)]
        vane_set = [_rot_about_y(vanes[0], 360.0 * k / 36) for k in range(36)]
        disc = disc.fuse(cq.Compound.makeCompound(vane_set))
    else:
        disc = cq.Workplane("XZ").circle(Dd / 2).circle(Dd / 2 - 46).extrude(-t).translate((0, yc - t / 2, 0)).val()
    hat = _revolve_y([(32, yc - s * 2), (Dd / 2 - 50, yc - s * 2), (Dd / 2 - 50, y_hub - s * 8), (72, y_hub - s * 1), (32, y_hub - s * 1)])
    # calliper: a curved block straddling the disc rim at the rear (angle 160 deg from +x, i.e. behind and above)
    ang = math.radians(160)
    r_c = Dd / 2 - 18
    body = cq.Workplane("XY").box(62, t + 34, 110).val()
    body = body.translate(cq.Vector(0, yc, 0))
    body = body.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -math.degrees(ang)).translate(
        cq.Vector(r_c * math.cos(ang), 0, r_c * math.sin(ang)))
    return disc, hat, body


def macpherson_strut(side=1):
    """A schematic MacPherson strut rising from the knuckle, inboard of the wheel: damper, coil spring, top mount."""
    s = side
    y0 = -s * 95                                       # inboard of the hub
    base = (0.0, y0, 40.0)
    top = (0.0, y0 - s * 120, 640.0)                   # leaning inboard ~11 deg
    d = np.subtract(top, base); L = float(np.linalg.norm(d)); u = d / L
    pl = cq.Plane(origin=base, xDir=(1, 0, 0), normal=tuple(u))
    damper = cq.Workplane(pl).circle(26).extrude(L * 0.62).val()
    rod = cq.Workplane(pl).workplane(offset=L * 0.62).circle(11).extrude(L * 0.38).val()
    seat_lo = cq.Workplane(pl).workplane(offset=L * 0.32).circle(68).extrude(6).val()
    seat_hi = cq.Workplane(pl).workplane(offset=L * 0.93).circle(72).extrude(10).val()
    knuckle = cq.Workplane("XY").box(70, 60, 120).translate((0, y0 + s * 20, -10)).val()
    # coil spring: a helix swept with a 6 mm wire between the seats
    pitch, turns, rc = 52.0, 5.5, 58.0
    helix = cq.Wire.makeHelix(pitch, pitch * turns, rc)
    try:
        coil = cq.Solid.sweep(cq.Wire.makeCircle(6.0, cq.Vector(rc, 0, 0), cq.Vector(0, 1, 0)), [], helix, isFrenet=True)
        coil = coil.transformShape(cq.Plane(origin=tuple(np.add(base, u * (L * 0.32 + 6))), xDir=(1, 0, 0), normal=tuple(u)).rG)
    except Exception:
        coil = cq.Workplane(pl).workplane(offset=L * 0.32).circle(64).circle(52).extrude(L * 0.6).val()
    return [("strut damper", damper, "strut_black"), ("strut rod", rod, "nut_steel"), ("spring seat low", seat_lo, "strut_black"),
            ("spring seat high", seat_hi, "strut_black"), ("spring", coil, "spring_steel"), ("knuckle", knuckle, "calliper")]


def torsion_beam_stub(side=1):
    """The rear trailing arm running forward from the hub to its pivot, and the start of the cross beam."""
    s = side
    arm = cq.Workplane("XY").box(420, 60, 70).translate((210, -s * 90, 10)).val()
    pivot = cq.Workplane("XZ").circle(38).extrude(-80).translate((420, -s * 70, 10)).val()
    beam = cq.Workplane("XY").box(110, 260, 90).translate((260, -s * 250, 5)).val()
    damper = cq.Workplane("XY").circle(22).extrude(330).translate((-60, -s * 110, 0)).val()
    return [("trailing arm", arm, "strut_black"), ("arm pivot", pivot, "strut_black"), ("cross beam", beam, "strut_black"),
            ("rear damper", damper, "strut_black")]


# ---------------------------------------------------------------------------------------------- assembly
def wheel_assembly(side=1, front=True, tyre_code="205/55 R16", rim_in=16, suspension=True, sipes=56):
    """Tyre, rim (barrel and five-spoke face), hub cap, four nuts, brake disc, hat and calliper, and the suspension
    corner. Cached on disk: the tread cuts take a few seconds."""
    key = hashlib.sha1(f"{side}{front}{tyre_code}{rim_in}{suspension}{sipes}".encode() + Path(__file__).read_bytes()).hexdigest()[:16]
    f = CACHE / f"c4wheel_{key}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    s = 1 if side >= 0 else -1
    ty, D = tyre(tyre_code, sipes)
    barrel, face, y_face = rim(rim_in, side=s)
    cap, nuts = hub_cap_and_nuts(y_face, s)
    disc, hat, cal = brake(front, s, y_hub=y_face - s * 40)
    parts = [("tyre", ty, "tyre_rubber"), ("rim barrel", barrel, "wheel_alloy"), ("rim face", face, "wheel_alloy"),
             ("hub cap", cap, "hub_cap")]
    parts += [(f"wheel nut {k + 1}", n, "nut_steel") for k, n in enumerate(nuts)]
    parts += [("brake disc", disc, "brake_disc"), ("brake hat", hat, "brake_hat"), ("calliper", cal, "calliper")]
    if suspension:
        parts += macpherson_strut(s) if front else torsion_beam_stub(s)
    CACHE.mkdir(exist_ok=True)
    f.write_bytes(pickle.dumps(parts))
    return parts
