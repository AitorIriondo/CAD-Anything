"""Solids from object masks (any segmenter: SAM 3 text prompts, a hand-drawn outline) and a solved camera.

Three cases cover most objects in a room photo:

* **flat on a plane** (tools on a pegboard, a poster, a sign, a sheet, a frame): the outline is back-projected onto
  the plane and extruded out of it, `extrude_on_plane`. Exact in the plane, thickness from the kind of object.
* **turned, standing** (cans, bottles, cups, a fire extinguisher, a lamp base): the mask's width row by row gives the
  radius profile at the depth where the object stands, `lathe_standing`. Exact for anything round about a vertical.
* **boxy, standing** (cartons, devices, crates): the outline's width and height at the depth where it stands, and a
  depth from the kind of object or a second view, `box_standing`.

    from cadanything.frommask import rasterise, colour_split, extrude_on_plane, lathe_standing, box_standing
    m = rasterise(contours_px, (h, w))
    parts = colour_split(image, m, k=2)                     # [(mask, rgb)] e.g. the red handles and the steel head
    s = extrude_on_plane(cam, m, origin=(0, 4500, 0), normal=(0, -1, 0), xdir=(1, 0, 0), thick=10, offset=15)
    s, info = lathe_standing(cam, m, z_base=900)            # info: axis (x, y), height, profile [(r, z)]

Everything is in the world frame of the camera (mm). Each function returns a CadQuery solid and the numbers it used,
so the evidence table can say how a part was measured.
"""
from __future__ import annotations

import numpy as np


# ------------------------------------------------------------------------------------------------ masks
def rasterise(contours, shape, scale=1.0):
    import cv2
    m = np.zeros(shape, np.uint8)
    for c in contours:
        cv2.fillPoly(m, [(np.asarray(c, float) * scale).astype(np.int32)], 1)
    return m.astype(bool)


def outer_contours(mask, min_area=30, simplify_px=1.2):
    import cv2
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cs:
        if cv2.contourArea(c) < min_area:
            continue
        a = cv2.approxPolyDP(c, simplify_px, True)[:, 0, :].astype(float)
        if len(a) >= 3:
            out.append(a)
    return sorted(out, key=lambda a: -abs(_area(a)))


def colour_split(image, mask, k=2, min_share=0.12, lab=True, open_px=3):
    """Split a mask into k colour regions (handle and head of a tool). Returns [(mask, rgb)] biggest first; regions
    below min_share of the mask are merged back into the biggest one."""
    import cv2
    pix = image[mask].astype(np.float32)
    if len(pix) < 50 or k < 2:
        return [(mask, tuple(int(v) for v in np.median(pix, 0)))]
    data = cv2.cvtColor(pix.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32) if lab else pix
    _, lab_k, _ = cv2.kmeans(data, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 4, cv2.KMEANS_PP_CENTERS)
    lab_k = lab_k.ravel()
    lbl = np.full(mask.shape, -1, np.int32)
    lbl[mask] = lab_k
    regions = []
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (open_px, open_px))
    for j in range(k):
        mj = cv2.morphologyEx((lbl == j).astype(np.uint8), cv2.MORPH_OPEN, ker).astype(bool)
        if mj.sum():
            regions.append([mj, mj.sum()])
    regions.sort(key=lambda r: -r[1])
    total = mask.sum()
    big = regions[0][0].copy()
    keep = []
    for mj, n in regions[1:]:
        if n / total < min_share:
            big |= mj
        else:
            keep.append(mj)
    covered = big.copy()
    for mj in keep:
        covered |= mj
    big |= mask & ~covered                      # pixels lost to the opening go to the biggest region
    out = [big] + keep
    return [(m, tuple(int(v) for v in np.median(image[m], 0))) for m in out]


# ------------------------------------------------------------------------------------------------ flat
def plane_coords(cam, px, origin, normal, xdir):
    """Pixels -> 2D coordinates (mm) on the plane through origin (normal, x direction)."""
    n = np.asarray(normal, float); n /= np.linalg.norm(n)
    x = np.asarray(xdir, float); x = x - (x @ n) * n; x /= np.linalg.norm(x)
    y = np.cross(n, x)
    o = np.asarray(origin, float)
    out = []
    for u, v in np.asarray(px, float):
        P = cam.plane_point(u, v, o, n)
        out.append(((P - o) @ x, (P - o) @ y))
    return np.array(out)


def extrude_on_plane(cam, mask_or_contour, origin, normal, xdir, thick, offset=0.0, simplify_px=1.2, min_area_px=30):
    """The mask's outline on the plane (origin, normal toward the camera), extruded `thick` toward the camera from
    `offset` in front of the plane. The outline is taken where the object's back lies (offset), which for things a
    few cm in front of a wall at metres from the camera differs by well under a pixel. Returns (solid, area_mm2) or
    (None, 0) when nothing usable is left."""
    import cadquery as cq
    n = np.asarray(normal, float); n /= np.linalg.norm(n)
    o = np.asarray(origin, float) + offset * n
    conts = [mask_or_contour] if not hasattr(mask_or_contour, "dtype") or mask_or_contour.dtype != bool else \
        outer_contours(mask_or_contour, min_area_px, simplify_px)
    pl = cq.Plane(origin=tuple(o), xDir=tuple(xdir), normal=tuple(n))
    solid, area = None, 0.0
    for c in conts:
        q = plane_coords(cam, c, o, n, xdir)
        q = _clean(q)
        if len(q) < 3:
            continue
        a = abs(_area(q))
        try:
            s = cq.Workplane(pl).polyline([tuple(p) for p in q]).close().extrude(thick)
            if not s.val().isValid():
                raise ValueError
        except Exception:
            try:
                from scipy.spatial import ConvexHull
                h = q[ConvexHull(q).vertices]
                s = cq.Workplane(pl).polyline([tuple(p) for p in h]).close().extrude(thick)
            except Exception:
                continue
        solid = s if solid is None else solid.union(s)
        area += a
    return solid, area


# ------------------------------------------------------------------------------------------------ standing
def _foot(cam, mask):
    ys, xs = np.nonzero(mask)
    vb = ys.max()
    row = xs[ys >= vb - 2]
    return float(np.median(row)), float(vb)


def lathe_at_depth(cam, mask, y_axis, n=36, r_min=1.0, smooth=3):
    """Solid of revolution about a vertical axis at depth y_axis (a thing hanging on a wall, a bulb on a cord): the axis
    is the mask's centre column on that vertical plane, the bottom is the mask's lowest row there."""
    ys, xs = np.nonzero(mask)
    u_c = float(np.median(xs))
    P = cam.plane_point(u_c, float(ys.max()), (0, y_axis, 0), (0, 1, 0))
    return lathe_standing(cam, mask, float(P[2]), n, r_min, smooth, axis=(float(P[0]), float(P[1])))


def lathe_standing(cam, mask, z_base, n=36, r_min=1.0, smooth=3, axis=None):
    """Solid of revolution about a vertical axis standing on the horizontal plane z = z_base. The mask's bottom row
    is the front of the base circle, so the axis lies one radius further along the view (two passes)."""
    from .shapes import spline_lathe, lathe
    ys, xs = np.nonzero(mask)
    v0, v1 = ys.min(), ys.max()
    rows = np.linspace(v0, v1, n)
    half, cen = [], []
    for v in rows:
        r = xs[np.abs(ys - v) <= max(1, (v1 - v0) / n / 2)]
        if len(r) == 0:
            half.append(0.0); cen.append(np.nan); continue
        half.append((r.max() - r.min() + 1) / 2); cen.append((r.max() + r.min()) / 2)
    half, cen = np.array(half), np.array(cen)
    u_c = float(np.nanmedian(cen))
    u_f, v_f = u_c, float(v1)
    fwd = cam.R[2].copy(); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    x, y = axis if axis is not None else cam.ground_point(u_f, v_f, z_base)
    for _ in range(0 if axis is not None else 2):
        dist = np.hypot(x - cam.pos[0], y - cam.pos[1])
        r_base = half[-3:].mean() * dist / cam.f
        x0, y0 = cam.ground_point(u_f, v_f, z_base)
        x, y = x0 + r_base * fwd[0], y0 + r_base * fwd[1]
    dist = np.hypot(x - cam.pos[0], y - cam.pos[1])
    axis_pt = np.array([x, y, z_base])
    prof = []
    for v, h in zip(rows, half):
        P = cam.plane_point(u_c, v, axis_pt, fwd)
        prof.append((max(r_min, h * dist / cam.f), P[2] - z_base))
    prof = np.array(prof)[::-1]                      # bottom to top
    if smooth > 1:
        k = np.ones(smooth) / smooth
        prof[1:-1, 0] = np.convolve(np.r_[prof[0, 0], prof[:, 0], prof[-1, 0]], k, "same")[1:-1][1:-1]
    prof[0, 1] = 0.0
    prof[:, 1] = np.maximum.accumulate(prof[:, 1])
    keep = np.r_[True, np.diff(prof[:, 1]) > 0.5]
    prof = prof[keep]
    pts = [(float(r), float(z)) for r, z in prof]
    try:
        s = spline_lathe(pts)
        if not s.val().isValid():
            raise ValueError
    except Exception:
        s = lathe(pts)
    s = s.translate((x, y, z_base))
    return s, {"axis": (float(x), float(y)), "z_base": float(z_base), "height": float(prof[-1, 1]), "r_max": float(prof[:, 0].max()),
               "profile": pts, "dist": float(dist)}


def box_standing(cam, mask, z_base, depth, yaw_deg=None, r=0.0, front_y=None):
    """A box standing on z = z_base: front face from the mask's width and height at the depth of its bottom row,
    `depth` mm deep away from the camera. yaw defaults to facing the camera's heading. front_y: put the front face at
    that depth instead (a box whose foot is hidden behind things in front of it, pushed against a wall)."""
    import math
    from .shapes import rounded_box
    from .model import place
    ys, xs = np.nonzero(mask)
    v1 = ys.max()
    u_l, u_r = np.percentile(xs, 1), np.percentile(xs, 99)
    u_m = (u_l + u_r) / 2
    if front_y is None:
        xf, yf = cam.ground_point(u_m, v1, z_base)
    else:
        xf, yf = cam.plane_point(u_m, v1, (0, front_y, 0), (0, 1, 0))[0], front_y
    fwd = cam.R[2].copy(); fwd[2] = 0; fwd /= np.linalg.norm(fwd)
    front = np.array([xf, yf, z_base])
    Pl = cam.plane_point(u_l, v1, front, fwd); Pr = cam.plane_point(u_r, v1, front, fwd)
    width = float(np.linalg.norm(Pr - Pl))
    v0 = np.percentile(ys, 1)
    Pt = cam.plane_point(u_m, v0, front, fwd)
    height = float(Pt[2] - z_base)
    if yaw_deg is None:
        yaw_deg = math.degrees(math.atan2(fwd[0], fwd[1]))
    c = front + fwd * depth / 2
    s = place(rounded_box(width, depth, height, r_v=r), c[0], c[1], z_base, -yaw_deg)
    return s, {"centre": (float(c[0]), float(c[1])), "width": width, "height": height, "depth": depth}


# ------------------------------------------------------------------------------------------------ helpers
def _area(p):
    p = np.asarray(p, float)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * (np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))


def _clean(q, eps=0.3):
    out = []
    for p in q:
        if not out or np.hypot(*(p - out[-1])) > eps:
            out.append(p)
    if len(out) > 2 and np.hypot(*(out[0] - out[-1])) <= eps:
        out.pop()
    return np.array(out)
