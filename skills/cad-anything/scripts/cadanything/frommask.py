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


def contours_with_holes(mask, min_area=30, min_hole=400):
    """[(outer (n, 2) px, [holes])] of a mask, biggest first: the ring of a wrench, the spider of a chainring."""
    import cv2
    cs, hier = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    if hier is None:
        return []
    hier = hier[0]
    out = []
    for i, c in enumerate(cs):
        if hier[i][3] != -1 or cv2.contourArea(c) < min_area:
            continue
        holes, j = [], hier[i][2]
        while j != -1:
            if cv2.contourArea(cs[j]) >= min_hole:
                holes.append(cs[j][:, 0, :].astype(float))
            j = hier[j][0]
        out.append((c[:, 0, :].astype(float), holes))
    return sorted(out, key=lambda t: -abs(_area(t[0])))


def smooth_closed(q, step=1.5, sigma=1.2):
    """Resample a closed outline every `step` (its units) and smooth it with a Gaussian of `sigma` steps."""
    q = np.asarray(q, float)
    seg = np.r_[np.hypot(*np.diff(np.vstack([q, q[:1]]), axis=0).T)]
    s = np.r_[0, np.cumsum(seg)]
    L = s[-1]
    if L <= 0:
        return q
    n = max(12, int(L / step))
    t = np.linspace(0, L, n, endpoint=False)
    qq = np.vstack([q, q[:1]])
    r = np.stack([np.interp(t, s, qq[:, 0]), np.interp(t, s, qq[:, 1])], 1)
    if sigma > 0:
        k = int(3 * sigma) + 1
        w = np.exp(-0.5 * (np.arange(-k, k + 1) / sigma) ** 2); w /= w.sum()
        r = np.stack([np.convolve(np.r_[r[-k:, i], r[:, i], r[:k, i]], w, "valid") for i in range(2)], 1)
    return r


def _pill_loft(q2, t, rr, sections, ruled=True):
    """Loft of the closed outline q2 (mm, local plane) through sections [(z share, inward share)], each point moved
    inward by rr * share: a body with rounded front and back edges (a pill-shaped section)."""
    import cadquery as cq
    d = np.roll(q2, -1, 0) - np.roll(q2, 1, 0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9            # inward for a counter-clockwise outline
    wires = []
    for z, k in sections:
        p = q2 + nrm * (rr * k)[:, None]
        wires.append(cq.Wire.makePolygon([cq.Vector(float(x), float(y), z * t) for x, y in p], close=True))
    return cq.Solid.makeLoft(wires, ruled=ruled)


def _pill_sections(n=6):
    """(height share, inward share) of a round edge: a quarter circle at the front and at the back, straight between.
    Ruled between sections, so the body never bulges past the outline."""
    a = np.linspace(0, np.pi / 2, n)
    front = [(0.25 * (1 - np.cos(x)), 1 - np.sin(x)) for x in a]               # z 0 -> 0.25, inward 1 -> 0
    back = [(1 - z, k) for z, k in reversed(front)]
    return [(float(z), float(k)) for z, k in front] + [(float(z), float(k)) for z, k in back]


PILL = _pill_sections()


def rounded_extrusion(cam, mask, origin, normal, xdir, thick, offset=0.0, round_r=None, step_mm=2.0, smooth=1.5,
                      min_hole_px=400, hole_mask=None, min_part=0.05, max_parts=3):
    """Like extrude_on_plane, but a body with rounded front and back edges: the smooth outline lofted through
    sections moved inward by up to round_r (default 0.42 of the thickness), never more than 0.8 of the local half
    width, so thin parts stay whole. Holes in the mask (where the background shows through: a wrench's ring, a
    chainring's spider) are cut through. Falls back to smaller radii, then to a plain extrusion. Returns
    (solid, area_mm2, rounded: bool)."""
    import cv2
    import cadquery as cq
    from scipy.ndimage import maximum_filter
    n = np.asarray(normal, float); n /= np.linalg.norm(n)
    o = np.asarray(origin, float) + offset * n
    pl = cq.Plane(origin=tuple(o), xDir=tuple(xdir), normal=tuple(n))
    ys_, xs_ = np.nonzero(mask)
    if not len(ys_):
        return None, 0.0, False
    y0_, x0_ = max(0, ys_.min() - 30), max(0, xs_.min() - 30)
    sub = mask[y0_:ys_.max() + 31, x0_:xs_.max() + 31]
    dt = maximum_filter(cv2.distanceTransform(sub.astype(np.uint8), cv2.DIST_L2, 5), size=25)   # local half width, on the mask's box
    depth = float((o - cam.pos) @ cam.R[2])
    px_mm = depth / cam.f
    r0 = 0.42 * thick if round_r is None else round_r
    solid, area, rounded = None, 0.0, True
    comps = contours_with_holes(mask, min_hole=min_hole_px)
    if comps:
        big = abs(_area(comps[0][0]))
        comps = [c for c in comps if abs(_area(c[0])) >= min_part * big][:max_parts]   # no crumbs
    for outer, holes in comps:
        if hole_mask is None:
            holes = []
        else:                                          # only where the background really shows through
            keep = []
            for h in holes:
                hm = np.zeros(mask.shape, np.uint8)
                cv2.fillPoly(hm, [h.astype(np.int32)], 1)
                if hm.sum() and (hole_mask & hm.astype(bool)).sum() > 0.5 * hm.sum():
                    keep.append(h)
            holes = keep[:6]
        oq = smooth_closed(outer, step_mm / px_mm, smooth)
        if len(oq) < 8:
            continue
        q = plane_coords(cam, oq, o, n, xdir)
        keep = cv2.approxPolyDP(q.astype(np.float32).reshape(-1, 1, 2), 0.35, True)[:, 0, :]     # fewer facets, same shape
        idx = [int(np.argmin(np.hypot(*(q - k_).T))) for k_ in keep]
        idx = sorted(set(idx))
        q, oq = q[idx], oq[idx]
        local = dt[np.clip(oq[:, 1].astype(int) - y0_, 0, dt.shape[0] - 1), np.clip(oq[:, 0].astype(int) - x0_, 0, dt.shape[1] - 1)] * px_mm
        if _area(q) > 0:                              # _area is minus the shoelace sum: > 0 means clockwise
            q, local = q[::-1].copy(), local[::-1].copy()
        s = None
        for r in ((r0, 0.5 * r0, 0.25 * r0) if r0 > 0.2 else ()):
            try:
                c = _pill_loft(q, thick, np.minimum(r, 0.8 * local), PILL)
                if not c.isValid():
                    c = c.fix()                          # usually two faces at the seam of the sections
                if c.isValid():
                    s = c
                    break
            except Exception:
                continue
        qlo, qhi = q.min(0) - 6, q.max(0) + 6

        def fits(sh):                                   # a spline through a jagged outline can overshoot wildly
            b = sh.BoundingBox()
            return b.xmin >= qlo[0] and b.ymin >= qlo[1] and b.xmax <= qhi[0] and b.ymax <= qhi[1]
        if s is not None and not fits(s):
            s = None
        if s is None:
            rounded = False
            s = cq.Workplane("XY").polyline([tuple(p) for p in _clean(q)]).close().extrude(thick).val()
        for h in holes:
            hq = smooth_closed(h, step_mm / px_mm, smooth)
            if len(hq) < 8:
                continue
            hq = plane_coords(cam, hq, o, n, xdir)
            try:
                s = s.cut(cq.Workplane("XY").workplane(offset=-1).polyline([tuple(p) for p in _clean(hq)]).close()
                          .extrude(thick + 2).val())
            except Exception:
                pass
        s = s.transformShape(pl.rG)
        solid = s if solid is None else solid.fuse(s)
        area += abs(_area(q)) - sum(abs(_area(plane_coords(cam, h, o, n, xdir))) for h in holes)
    return solid, area, rounded


def rounded_job(cam, crop, x0, y0, shape, hole_crop, origin, normal, xdir, thick, offset, round_r):
    """rounded_extrusion for a process pool: the mask comes as its crop and place (small to send)."""
    m = np.zeros(shape, bool); m[y0:y0 + crop.shape[0], x0:x0 + crop.shape[1]] = crop
    hm = None
    if hole_crop is not None:
        hm = np.zeros(shape, bool); hm[y0:y0 + crop.shape[0], x0:x0 + crop.shape[1]] = hole_crop
    return rounded_extrusion(cam, m, origin, normal, xdir, thick, offset, round_r, hole_mask=hm)


def crop_of(mask, other=None, margin=4):
    ys, xs = np.nonzero(mask)
    y0, x0 = max(0, ys.min() - margin), max(0, xs.min() - margin)
    y1, x1 = ys.max() + margin + 1, xs.max() + margin + 1
    return mask[y0:y1, x0:x1].copy(), (None if other is None else other[y0:y1, x0:x1].copy()), int(x0), int(y0)


# ------------------------------------------------------------------------------------------------ standing
def _foot(cam, mask):
    ys, xs = np.nonzero(mask)
    vb = ys.max()
    row = xs[ys >= vb - 2]
    return float(np.median(row)), float(vb)


def bands(image_colour, mask, info, k_max=3, min_share=0.08):
    """Colour bands of a turned thing (cap, label, body): rows of the mask grouped by colour, short runs merged.
    image_colour(mask) gives a part colour. Returns [(z0, z1, rgb)] bottom to top in world z."""
    import cv2
    ys, xs = np.nonzero(mask)
    rows_v, rows_z = np.array(info["rows_v"]), np.array(info["rows_z"])
    cols = []
    for v in rows_v:
        sel = np.abs(ys - v) <= max(1.0, (rows_v[-1] - rows_v[0]) / len(rows_v) / 2)
        if sel.sum() < 4:
            cols.append(None); continue
        xr = xs[sel]; lo, hi = np.percentile(xr, [20, 80])
        m = np.zeros_like(mask); m[ys[sel][(xr >= lo) & (xr <= hi)], xr[(xr >= lo) & (xr <= hi)]] = True
        cols.append(image_colour(m))
    ok = [i for i, c in enumerate(cols) if c is not None]
    if len(ok) < 4:
        return [(min(rows_z), max(rows_z), image_colour(mask))]
    lab = cv2.cvtColor(np.array([cols[i] for i in ok], np.uint8).reshape(-1, 1, 3), cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(np.float32)
    best = None
    for k in range(1, k_max + 1):
        if k == 1:
            labels, cost = np.zeros(len(ok), int), float(((lab - lab.mean(0)) ** 2).sum())
        else:
            cost, labels, _ = cv2.kmeans(lab, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5), 4,
                                         cv2.KMEANS_PP_CENTERS)
            labels = labels.ravel()
        if best is None or cost < 0.45 * best[0]:
            best = (cost, labels)
    labels = best[1]
    runs = []
    for i, l in zip(ok, labels):
        if runs and runs[-1][0] == l:
            runs[-1][2] = i
        else:
            runs.append([l, i, i])
    n = len(rows_v)
    merged = []
    for r in runs:
        if merged and (r[2] - r[1] + 1) / n < min_share:
            merged[-1][2] = r[2]
        else:
            merged.append(r)
    if len(merged) > 1 and (merged[0][2] - merged[0][1] + 1) / n < min_share:
        merged[1][1] = merged[0][1]; merged.pop(0)
    out = []
    for l, i0, i1 in merged:
        m = np.zeros_like(mask)
        sel = (ys >= rows_v[i0] - 1) & (ys <= rows_v[i1] + 1)
        m[ys[sel], xs[sel]] = True
        za, zb = sorted((rows_z[i0], rows_z[i1]))
        out.append([za, zb, image_colour(m)])
    out.sort(key=lambda b: b[0])
    for a, b in zip(out, out[1:]):                    # close the gaps between bands
        mid = (a[1] + b[0]) / 2; a[1] = mid; b[0] = mid
    out[0][0] = info["z_base"] - 1; out[-1][1] = info["z_base"] + info["height"] + 1
    return [tuple(b) for b in out]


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
    z_rows = []
    for v, h in zip(rows, half):
        P = cam.plane_point(u_c, v, axis_pt, fwd)
        prof.append((max(r_min, h * dist / cam.f), P[2] - z_base))
        z_rows.append(float(P[2]))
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
               "profile": pts, "dist": float(dist), "rows_v": [float(v) for v in rows], "rows_z": z_rows}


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
