"""Colour textures from the source photo for faces it saw head on (materials kind "projected").

A photo holds lighting as well as colour: a tool next to a bulb is brighter than the same tool in the shade. Rendered
again under the model's lights, the light would count twice. So the photo is first de-lit with a surface of one
colour that spans the lit area (a pegboard, a painted wall): its brightness, smoothed, is the light field, and the photo
divided by it is close to the colour of things. Then it is filtered so that print is no longer readable (labels and
logos of products become patches of their colours): a model of a room should not carry other people's trademarks.

    from cadanything.phototex import albedo_texture
    tex = albedo_texture(photo, "out/texture.jpg", flat_mask=board, exclude_mask=items)
    define("tool_tex", "projected", rgb, image=str(tex), camera=cam.projection(), rough=0.4)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np


def _lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def _srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def light_field(img_lin, flat_mask, exclude_mask=None, sigma_px=120.0, step=8, reach=2.0):
    """Relative illumination (1 = the median over the flat surface) from the brightness of a surface of one colour.
    Pixels far from that surface fade to 1 (no correction) over `reach` sigmas."""
    import cv2
    h, w = flat_mask.shape
    L = img_lin @ np.array([0.2126, 0.7152, 0.0722])
    wgt = flat_mask.copy()
    if exclude_mask is not None:
        wgt &= ~exclude_mask
    hs, ws = h // step, w // step
    Ls = cv2.resize((L * wgt).astype(np.float32), (ws, hs), interpolation=cv2.INTER_AREA)
    Ws = cv2.resize(wgt.astype(np.float32), (ws, hs), interpolation=cv2.INTER_AREA)
    s = sigma_px / step
    G = cv2.GaussianBlur(Ls, (0, 0), s); N = cv2.GaussianBlur(Ws, (0, 0), s)
    field = G / np.maximum(N, 1e-6)
    med = float(np.median(field[N > 0.2]))
    field /= med
    reach_w = np.clip(cv2.GaussianBlur(Ws, (0, 0), s * reach) / 0.15, 0, 1)
    field = field * reach_w + (1 - reach_w)
    return cv2.resize(field.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)


def unprint_objects(img, masks, k=2, share=0.28, min_sigma=5.0):
    """Within each object mask: k colour clusters, then a majority vote over a window about a seventh of the
    object's short side, painted with the cluster colours. Print (letters, logos, bar codes) is far thinner than
    that window, so it disappears; broad colour bands and the parts of a tool stay."""
    import cv2
    out = img.copy()
    for m in masks:
        ys, xs = np.nonzero(m)
        if len(ys) < 60:
            continue
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        sub, mm = img[y0:y1, x0:x1], m[y0:y1, x0:x1]
        pix = sub[mm].astype(np.float32)
        kk = min(k, max(1, len(pix) // 400))
        _, lab, cen = cv2.kmeans(pix, kk, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0), 3,
                                 cv2.KMEANS_PP_CENTERS)
        L = np.full(mm.shape, -1, np.int32); L[mm] = lab.ravel()
        short = min(y1 - y0, x1 - x0)
        dist = cv2.distanceTransform(mm.astype(np.uint8), cv2.DIST_L2, 3)
        thick = 2 * float(np.percentile(dist[mm], 90))      # width of the thick part (handles, can bodies)
        s = max(min_sigma, share * min(short, thick) / 2)
        votes = np.stack([cv2.GaussianBlur((L == j).astype(np.float32), (0, 0), s) for j in range(kk)])
        win = votes.argmax(0)
        paint = cen[win].astype(np.uint8)
        sub_out = out[y0:y1, x0:x1]
        sub_out[mm] = paint[mm]
    return out


def albedo_texture(photo, out, flat_mask, exclude_mask=None, sigma_px=120.0, clip=(0.25, 4.0), unprint=True,
                   shift_sp=10, shift_sr=28, median_px=5, max_side=None, objects=()):
    """Write the de-lit, print-free texture of `photo` to `out` (JPEG) and return its path. `objects`: masks of
    things that may carry print (products, tools): each is reduced to its main colour patches."""
    import cv2
    bgr = cv2.imread(str(photo))
    img = _lin(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0)
    field = light_field(img, flat_mask, exclude_mask, sigma_px)
    alb = img / np.clip(field, *clip)[..., None]
    alb = (_srgb(alb) * 255).astype(np.uint8)
    if unprint:                                   # flatten print: mean shift to colour patches, then a median
        alb = cv2.pyrMeanShiftFiltering(alb, shift_sp, shift_sr)
        if median_px:
            alb = cv2.medianBlur(alb, median_px)
    if len(objects):
        alb = unprint_objects(alb, objects)
    if max_side and max(alb.shape[:2]) > max_side:
        k = max_side / max(alb.shape[:2])
        alb = cv2.resize(alb, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), cv2.cvtColor(alb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])
    return out
