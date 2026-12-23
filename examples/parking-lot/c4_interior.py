"""Interior of the 2009 Citroën C4 five-door, parametric (CadQuery, mm), to be seen through the glass.

    from c4_interior import interior
    parts = interior()            # [(label, shape, material)] in the car's frame

Frame: x forward with the origin on the rear axle centre, y to the left, z up from the ground (the car of c4.py:
wheelbase 2608, length 4275 with the front bumper near x = 3525, width 1773, height 1456). Left-hand drive (the
driver on the left, +y), as sold in continental Europe.

What is sourced and what is typical:
- the fixed-hub steering wheel (the rim turns round a hub that stays still) and the centrally mounted translucent
  digital speedometer on top of the dashboard: Wikipedia "Citroën C4" (first generation) and Citroën's own
  launch text quoted by citroenet.org.uk ("the centre of the wheel no longer turns with the rim").
- every size here is typical of a C-segment hatchback (seat H-points about 250 mm above the floor, the front
  H-point about 1270 mm behind the front axle, a 370 mm steering wheel, 1450 mm between the door cards at the
  shoulder), not measured on this car. No badges, logos or lettering.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
from cadanything import shapes as S                          # noqa: E402
from cadanything.materials import define                     # noqa: E402

define("dash_dark", "plastic", (38, 39, 42), rough=0.65)
define("dash_soft", "leather", (52, 52, 55), rough=0.7)
define("trim_grey", "plastic", (92, 94, 98), rough=0.6)
define("seat_fabric", "fabric", (58, 60, 66), rough=0.95, scale_mm=4)
define("seat_insert", "fabric", (82, 84, 92), rough=0.95, scale_mm=3)
define("headlining", "fabric", (178, 174, 166), rough=0.95, scale_mm=3)
define("carpet", "fabric", (34, 34, 36), rough=0.98, scale_mm=2)
define("speedo_lcd", "screen", (10, 14, 18), rough=0.1, strength=0.6, glow=(120, 190, 255))
define("binnacle_clear", "glass", (210, 225, 235), rough=0.05)
define("int_chrome", "metal", (210, 212, 216), rough=0.12)
define("belt_red", "plastic", (150, 30, 28), rough=0.5)
define("wheel_leather", "leather", (30, 30, 32), rough=0.55)


def _tilted(shape, about, deg, axis=(0, 1, 0)):
    return shape.rotate(cq.Vector(*about), cq.Vector(about[0] + axis[0], about[1] + axis[1], about[2] + axis[2]), deg)


def seat(x_hp, y_c, z_hp, w=520, cushion_d=500, back_h=620, recline=22, name="seat", headrest=True, bolster=True):
    """A front seat: cushion with side bolsters, a reclined backrest with bolsters, a headrest on two posts, the base
    and rails. (x_hp, y_c, z_hp) is the hip point."""
    P = []
    zc = z_hp - 70                                    # cushion top under the hip point
    cush = S.rounded_box(cushion_d, w, 110, r_v=40, r_top=25, at=(x_hp + cushion_d / 2 - 120, y_c, zc - 110))
    P.append((f"{name} cushion", cush, "seat_fabric"))
    P.append((f"{name} cushion insert", S.rounded_box(cushion_d - 120, w - 180, 8, r_v=30, at=(x_hp + cushion_d / 2 - 140, y_c, zc - 2)), "seat_insert"))
    back = S.rounded_box(110, w, back_h, r_v=40, r_top=40, at=(x_hp - 150, y_c, zc - 20))
    back = _tilted(back, (x_hp - 95, y_c, zc - 20), -recline)
    P.append((f"{name} backrest", back, "seat_fabric"))
    if bolster:
        for sy in (-1, 1):
            b = S.rounded_box(120, 70, back_h * 0.7, r_v=30, at=(x_hp - 140, y_c + sy * (w / 2 - 30), zc))
            P.append((f"{name} bolster {'L' if sy > 0 else 'R'}", _tilted(b, (x_hp - 95, y_c, zc - 20), -recline), "seat_fabric"))
    if headrest:
        top = (x_hp - 95 - (back_h + 40) * math.sin(math.radians(recline)), y_c, zc - 20 + (back_h + 40) * math.cos(math.radians(recline)))
        hr = S.rounded_box(100, 260, 170, r_v=40, r_top=40, at=(top[0] - 20, y_c, top[2]))
        P.append((f"{name} headrest", hr, "seat_fabric"))
        for sy in (-60, 60):
            P.append((f"{name} headrest post {sy}", S.cyl(6, 80, at=(top[0] - 10, y_c + sy, top[2] - 70)), "int_chrome"))
    P.append((f"{name} base", S.bx(x_hp - 120, x_hp + 300, y_c - 200, y_c + 200, 300, zc - 110), "dash_dark"))
    for sy in (-170, 170):
        P.append((f"{name} rail {sy}", S.bx(x_hp - 220, x_hp + 380, y_c + sy - 15, y_c + sy + 15, 280, 300), "int_chrome"))
    P.append((f"{name} belt buckle", S.rounded_box(40, 22, 70, r_v=6, at=(x_hp - 40, y_c + (-1 if y_c > 0 else 1) * (w / 2 + 25), zc - 40)), "dash_dark"))
    P.append((f"{name} buckle tongue", S.bx(x_hp - 50, x_hp - 30, y_c + (-1 if y_c > 0 else 1) * (w / 2 + 25) - 3,
                                               y_c + (-1 if y_c > 0 else 1) * (w / 2 + 25) + 3, zc + 30, zc + 60), "belt_red"))
    return P


def rear_bench(x_hp, z_hp, w=1300, name="rear bench"):
    P = []
    zc = z_hp - 70
    P.append((f"{name} cushion", S.rounded_box(480, w, 120, r_v=45, r_top=25, at=(x_hp + 140, 0, zc - 120)), "seat_fabric"))
    back = S.rounded_box(100, w, 600, r_v=40, r_top=35, at=(x_hp - 130, 0, zc - 20))
    P.append((f"{name} backrest", _tilted(back, (x_hp - 80, 0, zc - 20), -25), "seat_fabric"))
    for k, yy in enumerate((-430, 0, 430)):
        tz = zc - 20 + 640 * math.cos(math.radians(25))
        tx = x_hp - 80 - 640 * math.sin(math.radians(25))
        P.append((f"{name} headrest {k + 1}", S.rounded_box(90, 220, 140, r_v=35, r_top=35, at=(tx - 20, yy, tz)), "seat_fabric"))
        for sy in (-50, 50):
            P.append((f"{name} headrest post {k + 1} {sy}", S.cyl(5, 60, at=(tx - 10, yy + sy, tz - 50)), "int_chrome"))
        P.append((f"{name} buckle {k + 1}", S.rounded_box(36, 20, 60, r_v=5, at=(x_hp + 10, yy + 120, zc - 20)), "dash_dark"))
    P.append((f"{name} base", S.bx(x_hp - 120, x_hp + 380, -w / 2, w / 2, 300, zc - 120), "carpet"))
    return P


def steering_wheel(centre, d=370, tilt=24, hub_r=95):
    """A rim on three spokes round a fixed centre hub (the C4's: the hub stays still while the rim turns)."""
    cx, cy, cz = centre
    R = d / 2
    rim = cq.Solid.makeTorus(R, 17)
    spokes = [cq.Workplane("XY").box(2 * R * 0.42, 36, 18).translate((0, 0, 0)).val().translate(cq.Vector(R * 0.55, 0, 0))
              .rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), a) for a in (90, 210, 330)]
    hub = cq.Workplane("XY").circle(hub_r).extrude(46).translate((0, 0, -18)).val()
    hub = hub.fuse(cq.Workplane("XY").circle(hub_r - 18).extrude(10).translate((0, 0, 28)).val())
    parts = [("steering rim", rim, "wheel_leather"), ("steering hub (fixed)", hub, "dash_soft")]
    parts += [(f"steering spoke {k + 1}", s, "dash_dark") for k, s in enumerate(spokes)]
    out = []
    for lb, s, m in parts:              # the wheel faces the driver (-x), tilted back by `tilt`
        s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), -90 + tilt).translate(cq.Vector(cx, cy, cz))
        out.append((lb, s, m))
    col = S.tube([(cx + 40, cy, cz - 20), (cx + 420, cy, cz - 190)], 32)
    out.append(("steering column shroud", col, "dash_dark"))
    return out


def dashboard(x_base=2160, x_back=1840, z_top=1040, width=1560, y_driver=370):
    """The dashboard: a soft upper with the central speedometer binnacle on top, a lower moulding, vents, the
    instrument cowl behind the wheel and the centre stack."""
    P = []
    up = cq.Workplane("XZ").polyline([(x_back, z_top - 140), (x_back + 60, z_top), (x_base, z_top - 40), (x_base + 80, z_top - 120),
                                      (x_back + 140, z_top - 220)]).close().extrude(width / 2, both=True).val()
    try:
        up = up.edges("|Y").fillet(25)
    except Exception:
        pass
    P.append(("dash upper", up, "dash_soft"))
    P.append(("dash lower", S.bx(x_back + 60, x_base - 40, -width / 2 + 20, width / 2 - 20, 560, z_top - 220), "dash_dark"))
    # centre-mounted translucent digital speedometer: a hood on the dash top at the middle, a lit display under glass
    P.append(("speedo hood", S.rounded_box(300, 330, 60, r_v=30, r_top=12, at=(x_back + 260, 0, z_top - 10)), "dash_dark"))
    P.append(("speedo display", S.bx(x_back + 115, x_back + 125, -140, 140, z_top + 2, z_top + 44), "speedo_lcd"))
    P.append(("speedo glass", S.bx(x_back + 108, x_back + 113, -145, 145, z_top, z_top + 48), "binnacle_clear"))
    for k, yy in enumerate((-620, -120, 120, 620)):
        P.append((f"vent {k + 1}", S.rounded_box(20, 150 if abs(yy) > 300 else 110, 60, r_v=12, at=(x_back + 70, yy, z_top - 200)), "trim_grey"))
    P.append(("centre stack", S.rounded_box(220, 300, 360, r_v=30, at=(x_back + 60, 0, 600)), "trim_grey"))
    P.append(("glovebox lid", S.rounded_box(10, 420, 180, r_v=20, at=(x_back + 120, -y_driver - 20, 690)), "dash_dark"))
    return P


def interior(wheelbase=2608.0, width=1773.0, height=1456.0, floor_z=300.0):
    P = []
    xf_axle = wheelbase
    x_hp_front = xf_axle - 1270                       # front hip point, typical C-segment
    x_hp_rear = x_hp_front - 820                      # rear couple distance about 820 mm (typical)
    z_hp_front = floor_z + 250
    z_hp_rear = floor_z + 280
    y_seat = 370
    for side, nm in ((1, "driver seat"), (-1, "passenger seat")):
        P += seat(x_hp_front, side * y_seat, z_hp_front, name=nm)
    P += rear_bench(x_hp_rear, z_hp_rear)
    P += dashboard(y_driver=y_seat)
    P += steering_wheel((x_hp_front + 560, y_seat, z_hp_front + 380))
    # gear lever and its gaiter on the console
    gx = x_hp_front + 420
    P.append(("gear gaiter", S.spline_lathe([(55, 0), (40, 40), (20, 90), (14, 110)], at=(gx, 0, 620)), "dash_soft"))
    P.append(("gear lever", S.cyl(7, 120, at=(gx, 0, 720)), "int_chrome"))
    P.append(("gear knob", S.spline_lathe([(1, 0), (24, 12), (26, 40), (14, 58), (1, 62)], at=(gx, 0, 830)), "dash_dark"))
    P.append(("centre console", S.rounded_box(700, 220, 300, r_v=30, r_top=20, at=(x_hp_front + 120, 0, floor_z + 20)), "dash_dark"))
    P.append(("handbrake lever", S.rounded_box(220, 50, 40, r_v=15, at=(x_hp_front + 40, 0, floor_z + 330)), "trim_grey"))
    # door cards, roof lining, parcel shelf, carpet
    yc = width / 2 - 95
    for sx, (x0, x1), nm in ((1, (x_hp_front - 250, x_hp_front + 850), "front"), (1, (x_hp_rear - 330, x_hp_front - 260), "rear")):
        for sy in (1, -1):
            card = S.rounded_box(x1 - x0, 30, 560, r_v=40, at=((x0 + x1) / 2, sy * yc, floor_z + 120))
            P.append((f"door card {nm} {'left' if sy > 0 else 'right'}", card, "trim_grey"))
            P.append((f"door pull {nm} {'left' if sy > 0 else 'right'}", S.rounded_box(200, 40, 40, r_v=15, at=((x0 + x1) / 2 + 60, sy * (yc - 25), floor_z + 460)), "dash_dark"))
            P.append((f"door handle {nm} {'left' if sy > 0 else 'right'}", S.rounded_box(90, 12, 30, r_v=6, at=(x1 - 160, sy * (yc - 20), floor_z + 560)), "int_chrome"))
    P.append(("roof lining", S.rounded_box(2300, width - 260, 12, r_v=200, at=(x_hp_rear + 800, 0, height - 70)), "headlining"))
    P.append(("parcel shelf", S.rounded_box(520, 1260, 14, r_v=60, at=(x_hp_rear - 520, 0, floor_z + 640)), "dash_dark"))
    P.append(("floor carpet", S.bx(x_hp_rear - 700, x_hp_front + 780, -width / 2 + 120, width / 2 - 120, floor_z - 12, floor_z), "carpet"))
    P.append(("boot floor", S.bx(x_hp_rear - 950, x_hp_rear - 330, -width / 2 + 160, width / 2 - 160, floor_z + 90, floor_z + 102), "carpet"))
    return P
