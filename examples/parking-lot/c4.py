"""A compact five-door hatchback modelled on the 2009 Citroën C4 five-door (first generation, 2008 facelift), as CadQuery
solids. No badges, emblems or lettering anywhere; the number plates are blank.

    from c4 import c4_hatchback
    parts, info = c4_hatchback()        # [(label, shape, material)] in the car's frame: x forward, y left, z up,
                                        # origin on the ground under the middle of the rear axle

Sizes (manufacturer data as listed by CarExpert, Parkers, CarsGuide and autoevolution; see README): length 4275,
width 1773 without mirrors, height 1456, wheelbase 2608, track about 1500 front and 1505 rear, tyres 205/55 R16. The
front and rear overhangs are not published separately: their sum (1667) is split 917 / 750 (estimated).

Shape features and where each comes from (sources in the README):
* a long, high curve of a roof over the five-door's own tail (Fleet News; the tail redesigned for the five-door:
  Auto & Design, Wikipedia), rounded at the back (GoAuto / carsales: "rounded similar to the C3's");
* swept, boomerang-like headlamps flanking the nose (GoAuto 2004; the 2008 lamps were restyled to echo the C5:
  Parkers, so the outline here is an approximation);
* the facelift's larger trapezoid grille with a "mouth" below (Wikipedia, Auto Bild), with NO chevrons or badge;
* the front number plate moved to the new lower bumper (Autoblog);
* rear lamps whose lower part runs across the body and whose upper part runs along the rear window up to the lip of
  the tailgate (Citroën's own description, quoted by Citroënet).
The body is the intersection of a side profile, a plan and a front section (three views), like the generic car in
car.py, and uses its tested helpers (checked booleans, wheels, surface lines, measurement).
"""
from __future__ import annotations

import math

import numpy as np
import cadquery as cq

from car import bop, _box, _prism_x, _prism_z, wheel, surface_lines, tyre_diameter, measured, S   # noqa: F401

C4 = {"length": 4275.0, "width": 1773.0, "height": 1456.0, "wheelbase": 2608.0, "track_front": 1500.0,
      "track_rear": 1505.0, "tyre": "205/55 R16", "front_overhang": 917.0, "clearance": 135.0}


def c4_hatchback(length=C4["length"], width=C4["width"], height=C4["height"], wheelbase=C4["wheelbase"],
                 front_overhang=C4["front_overhang"], track_front=C4["track_front"], track_rear=C4["track_rear"],
                 tyre=C4["tyre"], clearance=C4["clearance"], paint="car_paint", glass="glass_tint"):
    D, tw, rim_d = tyre_diameter(tyre)
    R = D / 2
    rear_overhang = length - wheelbase - front_overhang
    xf, xr = wheelbase + front_overhang, -rear_overhang
    W2, H, wb, c, ro = width / 2, height, wheelbase, clearance, rear_overhang
    ws0 = wb - 110                                            # cowl (windscreen base)
    belt = 0.635 * H
    bx = 0.40 * wb                                            # B pillar: the roof's high point is near it

    def spl(pts, plane):
        return cq.Workplane(plane).moveTo(*pts[0]).spline([tuple(p) for p in pts[1:]], includeCurrent=True).close()

    # --- body: side, plan, front section
    side = [(xr + 110, c), (xr + 25, c + 110), (xr, 430), (xr + 8, 660), (xr + 45, belt + 45), (-0.45 * ro, belt + 55),
            (0.25 * wb, belt + 20), (0.70 * wb, belt - 18), (ws0, belt - 35), (xf - 420, 0.535 * H), (xf - 110, 0.47 * H),
            (xf - 10, 0.37 * H), (xf - 18, 290), (xf - 95, c + 35), (xf - 230, c)]
    body_side = spl(side, "XZ").extrude(W2 + 50, both=True)
    plan = [(xr + 15, -0.80 * W2), (xr + 170, -0.975 * W2), (0.0, -W2), (wb, -W2), (xf - 280, -0.965 * W2), (xf - 70, -0.82 * W2),
            (xf - 2, -0.48 * W2), (xf - 2, 0.48 * W2), (xf - 70, 0.82 * W2), (xf - 280, 0.965 * W2), (wb, W2), (0.0, W2),
            (xr + 170, 0.975 * W2), (xr + 15, 0.80 * W2), (xr, 0.0)]
    body_plan = spl(plan, "XY").extrude(H + 200).translate((0, 0, -100))
    zs = 0.53 * H
    front = [(0, c), (W2 - 55, c), (W2 - 8, c + 85), (W2, zs - 120), (W2, zs), (W2 - 28, zs + 25), (0.89 * W2, belt + 35),
             (0.0, belt + 45), (-0.89 * W2, belt + 35), (-W2 + 28, zs + 25), (-W2, zs), (-W2, zs - 120), (-W2 + 8, c + 85),
             (-W2 + 55, c)]
    body_front = cq.Workplane("YZ").polyline(front).close().extrude(xf - xr + 400).translate((xr - 200, 0, 0))
    body = bop(bop(body_side, body_plan, "intersect", "body side x plan"), body_front, "intersect", "body x front")
    body = S.safe_fillet(body, None, 14)

    # --- glasshouse: a long, high arched roof, highest near the B pillar, over a rounded tail
    gside = [(ws0 + 30, belt - 60), (ws0 + 10, belt + 5), (wb - 760, H - 150), (wb - 1080, H - 30), (bx, H),
             (0.10 * wb, H - 55), (-0.25 * ro, H - 170), (-0.60 * ro, H - 330), (-0.86 * ro, belt + 95), (-0.89 * ro, belt - 60)]
    house_side = spl(gside, "XZ").extrude(W2, both=True)
    gplan = [(-0.91 * ro, -0.72 * W2), (-0.30 * ro, -0.82 * W2), (ws0 - 250, -0.83 * W2), (ws0 + 40, -0.77 * W2),
             (ws0 + 40, 0.77 * W2), (ws0 - 250, 0.83 * W2), (-0.30 * ro, 0.82 * W2), (-0.91 * ro, 0.72 * W2)]
    house_plan = spl(gplan, "XY").extrude(H + 200).translate((0, 0, -100))
    gfront = [(-0.83 * W2, belt - 80), (0.83 * W2, belt - 80), (0.82 * W2, belt + 20), (0.64 * W2, H - 70), (0.54 * W2, H - 3),
              (-0.54 * W2, H - 3), (-0.64 * W2, H - 70), (-0.82 * W2, belt + 20)]
    house_front = cq.Workplane("YZ").polyline(gfront).close().extrude(xf - xr + 400).translate((xr - 200, 0, 0))
    house = bop(bop(house_side, house_plan, "intersect", "house side x plan"), house_front, "intersect", "house x front")
    house = S.safe_fillet(house, None, 10)

    # windows: openings cut from the glasshouse leave the roof and the pillars (black); glass fills the openings
    def window_side(pts):
        return cq.Workplane("XZ").polyline(pts).close().extrude(W2 + 100, both=True).intersect(
            _box(xr - 2000, xf + 2000, -W2 - 100, W2 + 100, -100, H + 200).cut(_box(xr - 2000, xf + 2000, -0.45 * W2, 0.45 * W2, -100, H + 200)))
    zw0 = belt + 25
    front_win = window_side([(bx + 45, zw0), (wb - 880, zw0), (wb - 1060, H - 90), (bx + 45, H - 70)])
    rear_win = window_side([(0.13 * wb, zw0 + 15), (bx - 45, zw0), (bx - 45, H - 70), (0.22 * wb, H - 105)])     # tapering at the back
    quarter = window_side([(-0.10 * ro, zw0 + 40), (0.09 * wb, zw0 + 30), (0.09 * wb, H - 135), (-0.05 * ro, H - 180)])
    screen = _prism_z([(ws0 + 80, 0.73 * W2), (wb - 1000, 0.63 * W2), (wb - 1000, -0.63 * W2), (ws0 + 80, -0.73 * W2)], belt + 15, H + 100)
    rscreen = _prism_z([(-0.22 * ro, 0.58 * W2), (-0.97 * ro, 0.62 * W2), (-0.97 * ro, -0.62 * W2), (-0.22 * ro, -0.58 * W2)],
                       belt + 80, H + 100)
    frame = house
    for k, op in enumerate((front_win, rear_win, quarter, screen, rscreen)):
        frame = bop(frame, op, "cut", f"opening {k}")
    glass_parts = []
    for name, op in (("front side windows", front_win), ("rear side windows", rear_win), ("quarter windows", quarter),
                     ("windscreen", screen), ("rear screen", rscreen)):
        g = bop(house, op, "intersect", name)
        if g is not None:
            glass_parts.append((name, g))

    # --- shell: arches, black lower trim and lips
    shell = body
    for x in (0.0, wb):
        shell = bop(shell, cq.Workplane("XZ").center(x, R).circle(R + 42).extrude(W2 + 60, both=True), "cut", "arch")
    lip = None
    for x in (0.0, wb):
        ring = cq.Workplane("XZ").center(x, R).circle(R + 60).circle(R + 42).extrude(W2 + 60, both=True)
        ring = ring.intersect(_box(x - R - 80, x + R + 80, -W2 - 60, W2 + 60, R - 120, 2 * R + 120))
        lip = ring if lip is None else lip.union(ring)
    lower = _box(xr - 50, xf + 50, -W2 - 60, W2 + 60, -300, c + 90)
    trim = bop(shell, lip.union(lower), "intersect", "trim")
    if trim is not None:
        trim = bop(trim, _box(xr - 60, xf + 60, -W2 - 70, W2 + 70, c - 20, c + 100), "intersect", "trim above ground") or trim
    shell = bop(shell, lip.union(lower), "cut", "trim")

    parts = []
    # boomerang-like swept headlamps (outline seen from the front; the nose's plan sweeps it back)
    def hl(s):
        return [(s * 0.30 * W2, 585), (s * 0.84 * W2, 600), (s * 0.95 * W2, 690), (s * 0.82 * W2, 708), (s * 0.58 * W2, 660),
                (s * 0.32 * W2, 640)]
    # rear lamps: a lower part across the body and an upper part along the rear window up to the tailgate's lip
    def tl(s):
        return [(s * 0.52 * W2, belt - 150), (s * 0.95 * W2, belt - 150), (s * 0.93 * W2, belt + 10), (s * 0.72 * W2, H - 190),
                (s * 0.63 * W2, H - 200), (s * 0.62 * W2, belt + 40), (s * 0.52 * W2, belt - 60)]
    lamps = [(f"headlight {'left' if s > 0 else 'right'}", _prism_x(hl(s), xf - 360, xf + 30), "lens_clear", "chrome", -25) for s in (1, -1)]
    lamps += [(f"tail light {'left' if s > 0 else 'right'}", _prism_x(tl(s), xr - 30, xr + 420), "lens_red", "lamp_red", 25) for s in (1, -1)]
    for name, cut, lens_m, house_m, back in lamps:
        for src in ("shell", "frame"):
            base = shell if src == "shell" else frame
            lamp = bop(base, cut, "intersect", f"{name} {src}")
            if lamp is None:
                continue
            if src == "shell":
                shell = bop(shell, cut, "cut", name)
            else:
                frame = bop(frame, cut, "cut", name)
            housing = bop(lamp, lamp.translate((back, 0, 0)), "intersect", name + " housing")
            lens = bop(lamp, housing, "cut", name + " lens") if housing is not None else lamp
            parts += [(f"{name} lens ({src})", lens, lens_m)]
            if housing is not None:
                parts.append((f"{name} housing ({src})", housing, house_m))
    # the facelift's larger trapezoid grille and the "mouth" below it; plate moved into the lower bumper. No emblem.
    grille = _prism_x([(-0.40 * W2, 505), (0.40 * W2, 505), (0.30 * W2, 585), (-0.30 * W2, 585)], xf - 280, xf + 30)
    mouth = _prism_x([(-0.66 * W2, c + 95), (0.66 * W2, c + 95), (0.52 * W2, c + 245), (-0.52 * W2, c + 245)], xf - 280, xf + 30)
    fplate = _prism_x([(-262, c + 255), (262, c + 255), (262, c + 367), (-262, c + 367)], xf - 280, xf + 30)
    rplate = _prism_x([(-262, 520), (262, 520), (262, 632), (-262, 632)], xr - 30, xr + 260)
    for name, cut, mat in (("grille", grille, "trim_black_gloss"), ("lower intake", mouth, "trim_dark")):
        piece = bop(shell, cut, "intersect", name)
        if piece is None:
            continue
        shell = bop(shell, cut, "cut", name)
        back_ = bop(piece, piece.translate((-14, 0, 0)), "intersect", name + " set back")
        parts.append((name, back_ if back_ is not None else piece, mat))
    for name, cut, d in (("front plate", fplate, -10), ("rear plate", rplate, 10)):
        piece = bop(shell, cut, "intersect", name)
        if piece is None:
            continue
        shell = bop(shell, cut, "cut", name)
        pl = bop(piece.translate((d, 0, 0)), cut, "intersect", name + " recess")
        parts.append((name, pl if pl is not None else piece, "plate_white"))
    parts = [("body", shell, paint), ("roof and pillars", frame, "trim_black_gloss"), ("lower trim and arch lips", trim, "trim_dark")] + \
            [(n, g, glass) for n, g in glass_parts] + parts
    parts += surface_lines(shell, house, W2, c, xf, xr, wb, R, bx, ro, pillars=False)
    # mirrors on stalks, door handles
    for s in (1, -1):
        sd = "left" if s > 0 else "right"
        ym = s * (W2 - 30)
        stalk = _box(ws0 - 90, ws0 - 30, min(ym, ym + s * 90), max(ym, ym + s * 90), belt - 35, belt - 5)
        # a mirror housing: an ellipsoid-like body (a scaled sphere would be a BSpline; a loft of three ellipses is crisp)
        e = lambda yy, a_, b_: cq.Wire.assembleEdges([cq.Edge.makeEllipse(a_, b_, cq.Vector(ws0 - 60, yy, belt - 15),
                                                                           cq.Vector(0, 1, 0), cq.Vector(1, 0, 0))])
        mh = cq.Workplane().add(cq.Solid.makeLoft([e(s * (W2 + 50), 40, 32), e(s * (W2 + 150), 62, 50), e(s * (W2 + 225), 48, 40)]))
        mg = _box(ws0 - 112, ws0 - 108, min(s * (W2 + 90), s * (W2 + 215)), max(s * (W2 + 90), s * (W2 + 215)), belt - 50, belt + 20)
        parts += [(f"mirror stalk {sd}", stalk, "trim_dark"), (f"mirror {sd}", mh, paint), (f"mirror glass {sd}", mg, "chrome")]
        for xh in (bx + 330, R + 260):
            parts.append((f"door handle {sd}", S.rounded_box(150, 34, 28, r_v=12, at=(xh, s * (W2 - 21), belt - 110)), "trim_black_gloss"))
    # wheels, front and rear track as published
    for x, tr in ((0.0, track_rear), (wb, track_front)):
        for s in (1, -1):
            for lb, shp, mat in wheel(D, tw, rim_d, s):
                sh = shp.val() if hasattr(shp, "val") else shp
                parts.append((f"{lb} {'front' if x else 'rear'} {'left' if s > 0 else 'right'}", sh.translate(cq.Vector(x, s * tr / 2, R)), mat))
    from car import LOG
    parts = [(lb, s_, m) for lb, s_, m in parts if s_ is not None]
    info = {"log": list(LOG), "tyre_d": D, "tyre_w": tw, "rim_d": rim_d, "rear_overhang": rear_overhang, "front_overhang": front_overhang,
            "length": length, "width": width, "height": height, "wheelbase": wheelbase, "track": (track_front + track_rear) / 2,
            "track_front": track_front, "track_rear": track_rear, "tyre": tyre}
    return parts, info
