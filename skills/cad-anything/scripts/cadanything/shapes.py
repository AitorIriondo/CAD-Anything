"""CadQuery building blocks that real objects are made of (millimetres, z up, centred in x and y, standing on z = 0
unless said otherwise). Every fillet is tried and skipped when OpenCascade refuses it, so a builder never fails on a
cosmetic rounding.

    from cadanything.shapes import box, rounded_box, tube, lathe, panel, pattern_cut, cushion
"""
from __future__ import annotations

import math

import cadquery as cq


def safe_fillet(wp, selector, r):
    if r <= 0:
        return wp
    try:
        out = wp.edges(selector).fillet(r) if selector else wp.edges().fillet(r)
        out.val()
        return out
    except Exception:
        return wp


def safe_chamfer(wp, selector, d):
    try:
        out = wp.edges(selector).chamfer(d) if selector else wp.edges().chamfer(d)
        out.val()
        return out
    except Exception:
        return wp


def box(x, y, z, at=(0, 0, 0), centered=(True, True, False)):
    return cq.Workplane("XY").box(x, y, z, centered=centered).translate(at)


def bx(x0, x1, y0, y1, z0, z1):
    """Box between coordinates (in any order)."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def rounded_box(x, y, z, r_v=0.0, r_top=0.0, r_bottom=0.0, r_all=0.0, at=(0, 0, 0)):
    """A box with rounded vertical edges (r_v), top edges, bottom edges, or all edges (r_all, applied last)."""
    w = cq.Workplane("XY").box(x, y, z, centered=(True, True, False))
    w = safe_fillet(w, "|Z", min(r_v, x / 2 - 0.01, y / 2 - 0.01)) if r_v else w
    w = safe_fillet(w, ">Z", r_top) if r_top else w
    w = safe_fillet(w, "<Z", r_bottom) if r_bottom else w
    w = safe_fillet(w, None, r_all) if r_all else w
    return w.translate(at)


def cyl(r, h, at=(0, 0, 0), axis="z"):
    w = cq.Workplane({"z": "XY", "x": "YZ", "y": "XZ"}[axis]).circle(r).extrude(h)
    if axis == "y":
        w = w.mirror("XZ")                       # XZ extrudes along -y; flip so it runs along +y
    return w.translate(at)


def tube(points, r, closed=False):
    """A round bar along a polyline (mm), with rounded joints. Points are 3D; repeated points are dropped."""
    clean = []
    for p in points:
        if not clean or math.dist(p, clean[-1]) > 1e-3:
            clean.append(tuple(map(float, p)))
    if len(clean) < 2:
        raise ValueError("tube: needs two distinct points")
    points = clean
    pts = [cq.Vector(*p) for p in points]
    path = cq.Workplane("XY").polyline([tuple(p) for p in points])
    if closed:
        path = path.close()
    d = (pts[1] - pts[0]).normalized()
    plane = cq.Plane(origin=tuple(pts[0]), xDir=_perp(d), normal=tuple(d))
    return cq.Workplane(plane).circle(r).sweep(path, transition="round")


def spline_tube(points, r):
    path = cq.Workplane("XY").spline([tuple(p) for p in points], includeCurrent=False)
    p0, p1 = cq.Vector(*points[0]), cq.Vector(*points[1])
    d = (p1 - p0).normalized()
    plane = cq.Plane(origin=tuple(p0), xDir=_perp(d), normal=tuple(d))
    return cq.Workplane(plane).circle(r).sweep(path)


def _perp(d):
    a = cq.Vector(0, 0, 1) if abs(d.z) < 0.9 else cq.Vector(1, 0, 0)
    return tuple(d.cross(a).normalized())


def lathe(profile, at=(0, 0, 0)):
    """A solid of revolution about z from a profile [(r, z), ...] (closed back along the axis)."""
    pts = [(0.0, profile[0][1])] + [tuple(map(float, p)) for p in profile] + [(0.0, profile[-1][1])]
    clean = []
    for p in pts:                                   # no repeated points (a zero-length edge breaks the revolve)
        if not clean or abs(p[0] - clean[-1][0]) > 1e-6 or abs(p[1] - clean[-1][1]) > 1e-6:
            clean.append(p)
    if abs(clean[0][0] - clean[-1][0]) < 1e-6 and abs(clean[0][1] - clean[-1][1]) < 1e-6:
        clean.pop()
    return cq.Workplane("XZ").polyline(clean).close().revolve(360, (0, 0, 0), (0, 1, 0)).translate(at)


def spline_lathe(profile, at=(0, 0, 0)):
    """Like lathe, but the outer profile is a smooth spline through [(r, z), ...] (vases, pots, lamp bases)."""
    z0, z1 = profile[0][1], profile[-1][1]
    prof = [tuple(map(float, p)) for p in profile]
    w = cq.Workplane("XZ").moveTo(0, z0)
    if prof[0][0] > 1e-6:
        w = w.lineTo(*prof[0])
    w = w.spline(prof[1:], includeCurrent=True)
    if prof[-1][0] > 1e-6:
        w = w.lineTo(0, z1)
    w = w.close()
    return w.revolve(360, (0, 0, 0), (0, 1, 0)).translate(at)


def shell_lathe(profile, thick, at=(0, 0, 0)):
    """A thin-walled revolved shell (a lamp shade, a bowl) from an outer profile [(r, z), ...]."""
    inner = [(max(r - thick, 0.5), z) for r, z in profile]
    pts = [tuple(p) for p in profile] + [tuple(p) for p in reversed(inner)]
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0)).translate(at)


def panel(x, z, t, at=(0, 0, 0), r=0.0):
    """A flat panel standing in the x-z plane (thickness t along y), optionally with rounded corners."""
    w = cq.Workplane("XZ").rect(x, z).extrude(-t).translate((0, -t / 2, z / 2))
    w = safe_fillet(w, "|Y", r) if r else w
    return w.translate(at)


def pattern_cut(solid, points, r=None, rect=None, depth=1e4, plane="XY", offset=0.0):
    """Cut holes (circles of radius r or rectangles (w, h)) at points of a workplane, in ONE boolean (fast)."""
    wp = cq.Workplane(plane).workplane(offset=offset).pushPoints(points)
    tool = (wp.circle(r) if r else wp.rect(*rect)).extrude(depth, both=True)
    return solid.cut(tool)


def rounded_rect_sketch(x, y, r):
    s = cq.Sketch().rect(x, y)
    if r > 0:
        s = s.vertices().fillet(min(r, x / 2 - 0.01, y / 2 - 0.01))
    return s


def cushion(x, y, z, r=None, puff=0.08, at=(0, 0, 0)):
    """A soft cushion or pouf: a smooth loft of rounded rectangles, full size at mid height and `puff` (share of the
    size) smaller at the bottom and top, so the sides bulge like a filled cover."""
    r = r if r is not None else min(x, y) * 0.18
    k = 1 - puff
    secs = [(0.0, k * 0.97), (0.18, 0.985), (0.5, 1.0), (0.82, 0.985), (1.0, k * 0.97)]
    wp = cq.Workplane("XY")
    sk = [rounded_rect_sketch(x * f, y * f, r * f).moved(cq.Location(cq.Vector(0, 0, z * h))) for h, f in secs]
    solid = wp.placeSketch(*sk).loft(ruled=False)
    return solid.translate(at)


def curved_panel(width, height, thick, bend_r, corner_r, z0):
    """A backrest-like panel curved about z (radius bend_r), facing +x, its centre at x = 0."""
    outline = cq.Workplane("YZ").rect(width, height).extrude(bend_r * 2).translate((-bend_r, 0, z0 + height / 2))
    outline = safe_fillet(outline, "|X", corner_r)
    ring = (cq.Workplane("XY").circle(bend_r + thick).circle(bend_r).extrude(height + 50).translate((bend_r + thick / 2, 0, z0 - 25)))
    return outline.intersect(ring)


def leaf(length, width, curl=0.25, thick=1.2, droop=0.15):
    """One leaf as a thin solid along +x from its base at the origin: elliptic outline lofted over a few bent
    sections (lengthwise curl and a droop toward the tip). Good enough for houseplants seen from a few metres."""
    secs = []
    n = 7
    for i in range(n):
        t = i / (n - 1)
        w = max(width * math.sin(math.pi * min(max(t, 0.04), 0.96)) ** 0.8, 1.5)
        x = length * t
        z = -droop * length * t ** 2
        secs.append((x, w, z))
    wp = None
    solids = []
    prev = None
    for (x, w, z) in secs:
        sec = (cq.Workplane(cq.Plane(origin=(x, 0, z), xDir=(0, 1, 0), normal=(1, 0, -2 * droop * x / max(length, 1))))
               .moveTo(-w / 2, 0).threePointArc((0, -curl * w * 0.3), (w / 2, 0)).lineTo(w / 2, thick)
               .threePointArc((0, -curl * w * 0.3 + thick), (-w / 2, thick)).close())
        solids.append(sec)
    wires = [s.wires().val() for s in solids]
    return cq.Workplane(obj=cq.Solid.makeLoft(wires, True))
