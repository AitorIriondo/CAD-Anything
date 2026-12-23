"""The model drawn over the photo from the solved camera, and a number for how well its edges agree.

    from cadanything.overlay import overlay, edge_agreement
    overlay(model, cam, "photo.jpg", "out/overlay.jpg")          # photo dimmed, model edges in colour per object
    rep = edge_agreement(model, cam, "photo.jpg")                 # median distance of model edges to photo edges
    print(rep["median_px"], rep["within_3px"], rep["objects"])    # per object: which ones sit badly

The agreement is one-sided on purpose: every edge the model draws should lie on an edge in the photo, but the photo
has many edges (texture, shadows, clutter) that the model does not need. An object whose edges sit more than a few
pixels from any photo edge is in the wrong place, the wrong size, or not what is in the photo. Shadows and soft
cushions give some misses even for a good model, so compare objects with each other and look at the image.
"""
from __future__ import annotations

import colorsys

import numpy as np
from PIL import Image

from .render_fast import from_camera


def _edges_of(pid, zb):
    e = np.zeros(pid.shape, bool)
    fin = np.where(np.isfinite(zb), zb, 0.0)
    for ax in (0, 1):
        a = np.take(pid, range(pid.shape[ax] - 1), axis=ax); b = np.take(pid, range(1, pid.shape[ax]), axis=ax)
        za = np.take(fin, range(fin.shape[ax] - 1), axis=ax); zb2 = np.take(fin, range(1, fin.shape[ax]), axis=ax)
        rel = np.abs(za - zb2) / np.maximum(np.maximum(za, zb2), 1e-12)
        j = (a != b) | (rel > 0.03)
        if ax == 0:
            e[:-1] |= j
        else:
            e[:, :-1] |= j
    return e


def _photo(path, w, h):
    im = Image.open(path).convert("RGB")
    if im.size != (w, h):
        im = im.resize((w, h), Image.LANCZOS)
    return np.asarray(im).astype(float) / 255.0


def object_colours(model):
    objs = list(model.objects())
    return {o: colorsys.hsv_to_rgb((i * 0.618) % 1, 0.9, 1.0) for i, o in enumerate(objs)}


def overlay(model, cam, photo, out=None, scale=0.5, dim=0.55, thick=1):
    rgb, zb, pid = from_camera(model, cam, scale)
    H, W = pid.shape
    ph = _photo(photo, W, H) * dim
    edge = _edges_of(pid, zb)
    if thick > 1:
        from scipy.ndimage import binary_dilation
        edge = binary_dilation(edge, iterations=thick - 1)
    cols = object_colours(model)
    table = np.array([cols[p.object] for p in model.parts] + [(1.0, 1.0, 1.0)])
    src = np.maximum(pid, np.roll(pid, 1, 0))
    k = src[edge]
    ph[edge] = table[np.where(k >= 0, k, len(table) - 1)]
    im = Image.fromarray((np.clip(ph, 0, 1) * 255).astype(np.uint8))
    if out:
        im.save(out, quality=92)
    return im


def side_by_side(photo, render, out, height=900, gap=12, labels=("source", "model")):
    from PIL import ImageDraw
    a = Image.open(photo).convert("RGB") if isinstance(photo, str) else photo
    b = Image.open(render).convert("RGB") if isinstance(render, str) else render
    a = a.resize((round(a.width * height / a.height), height)); b = b.resize((round(b.width * height / b.height), height))
    S = Image.new("RGB", (a.width + b.width + gap, height), "white")
    S.paste(a, (0, 0)); S.paste(b, (a.width + gap, 0))
    d = ImageDraw.Draw(S)
    for x, t in ((8, labels[0]), (a.width + gap + 8, labels[1])):
        d.rectangle([x - 4, 6, x + 8 * len(t) + 4, 24], fill=(0, 0, 0)); d.text((x, 9), t, fill=(255, 255, 255))
    S.save(out, quality=92)
    return S


def edge_agreement(model, cam, photo, scale=0.5, canny=(60, 160), max_px=25, tol_px=8.0):
    """{"median_px", "within", "tol_px", "cap_px", "objects": {obj: (median px, share within tol_px, edge pixels)}} at
    the given scale; distances are in full-resolution pixels (one pixel at scale s is 1/s full pixels). Distances are
    capped at max_px, so a median equal to the cap means "max_px or more": write it with px_text."""
    import cv2
    from scipy.ndimage import distance_transform_edt
    rgb, zb, pid = from_camera(model, cam, scale)
    H, W = pid.shape
    gray = cv2.cvtColor((_photo(photo, W, H) * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    pe = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), *canny) > 0
    dist = distance_transform_edt(~pe) / scale
    me = _edges_of(pid, zb)
    me[:2] = me[-2:] = False; me[:, :2] = me[:, -2:] = False
    d = np.minimum(dist[me], max_px)
    owner = np.maximum(pid, np.roll(pid, 1, 0))[me]
    objs = {}
    names = [p.object for p in model.parts]
    for o in set(names):
        ks = [i for i, n in enumerate(names) if n == o]
        sel = np.isin(owner, ks)
        if sel.sum() >= 20:
            objs[o] = (float(np.median(d[sel])), float((d[sel] <= tol_px).mean()), int(sel.sum()))
    return {"median_px": float(np.median(d)) if len(d) else None, "within": float((d <= tol_px).mean()) if len(d) else None, "tol_px": tol_px,
            "cap_px": float(max_px),
            "edge_pixels": int(me.sum()), "objects": dict(sorted(objs.items(), key=lambda kv: (-kv[1][0], kv[0])))}


def px_text(value, cap, width=6, digits=1):
    """An edge distance for a report: the number, or ">= cap (cap)" when it lies at the cap of edge_agreement, since
    the true distance is then unknown and at least the cap."""
    if value is not None and value >= cap - 1e-9:
        return f">= {cap:g} (cap)".rjust(width)
    return f"{value:{width}.{digits}f}"


def exposure_offset(photo, render, patches, scale=None):
    """Stops to add to the render's exposure so matt patches match the photo: median of log2(photo / render) in
    linear light over patches [(x0, y0, x1, y1)] given in PHOTO pixels. Returns (stops, per-patch stops)."""
    def lin(a):
        a = a / 255.0
        return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    P = Image.open(photo).convert("RGB")
    R = Image.open(render).convert("RGB")
    k = R.width / P.width if scale is None else scale
    out = []
    for x0, y0, x1, y1 in patches:
        p = lin(np.asarray(P.crop((x0, y0, x1, y1))).astype(float)).mean()
        r = lin(np.asarray(R.crop((round(x0 * k), round(y0 * k), round(x1 * k), round(y1 * k)))).astype(float)).mean()
        out.append(float(np.log2(max(p, 1e-6) / max(r, 1e-6))))
    return float(np.median(out)), out
