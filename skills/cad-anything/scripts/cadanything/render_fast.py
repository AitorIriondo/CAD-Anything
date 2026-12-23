"""A fast renderer with numpy only: orthographic views and perspective views from a photo's camera, a z-buffer and a
part-id buffer (for outlines and for drawing the model over the photo). For checks; Blender makes the final images.

    from cadanything.render_fast import view, sheet, from_camera
    img = view(model, az=-50, el=25, size=600)                   # shaded, outlined iso view (H, W, 3) floats 0..1
    rgb, depth, ids = from_camera(model, cam)                    # what the photo's camera sees of the model
    sheet(model, "out/check.png")                                # front, side, top, iso at one scale, 100 mm grid
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw

from .materials import base_rgb, get
from .mesh import model_triangles

LIGHT = np.array([0.35, -0.45, 0.82]) / np.linalg.norm([0.35, -0.45, 0.82])


def _raster(X, Y, Z, cols, W, H, alphas=None, bg=0.94):
    """Triangles in screen space: X, Y pixels and Z larger = nearer, (n, 3) each; cols (n, 3)."""
    img = np.full((H, W, 3), bg)
    zb = np.full((H, W), -np.inf)
    ids = np.full((H, W), -1, int)
    order = range(len(X))
    late = []
    for k in order:
        if alphas is not None and alphas[k] < 1:
            late.append(k); continue
        _tri(k, X, Y, Z, cols, img, zb, ids, 1.0, True, W, H)
    for k in late:
        _tri(k, X, Y, Z, cols, img, zb, ids, alphas[k], False, W, H)
    return img, zb, ids


def _tri(k, X, Y, Z, cols, img, zb, ids, alpha, write, W, H):
    xs, ys = X[k], Y[k]
    if not (np.isfinite(xs).all() and np.isfinite(ys).all()):
        return
    x0, x1 = int(max(0, math.floor(xs.min()))), int(min(W - 1, math.ceil(xs.max())))
    y0, y1 = int(max(0, math.floor(ys.min()))), int(min(H - 1, math.ceil(ys.max())))
    if x0 > x1 or y0 > y1:
        return
    (ax, bx, cx), (ay, by, cy) = xs, ys
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-12:
        return
    gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
    l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
    l3 = 1 - l1 - l2
    m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
    if not m.any():
        return
    z = l1 * Z[k][0] + l2 * Z[k][1] + l3 * Z[k][2]
    sub = zb[y0:y1 + 1, x0:x1 + 1]
    m &= z > sub
    if not m.any():
        return
    reg = img[y0:y1 + 1, x0:x1 + 1]
    reg[m] = reg[m] * (1 - alpha) + cols[k] * alpha
    if write:
        sub[m] = z[m]
        ids[y0:y1 + 1, x0:x1 + 1][m] = k


def _gather(model, tol=0.8, ang=0.4):
    T, cols, alph, part = [], [], [], []
    for i, (lb, mat, tris) in enumerate(model_triangles(model, tol, ang)):
        T.append(tris)
        c = np.array(base_rgb(mat)) / 255.0
        n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        shade = 0.38 + 0.62 * np.abs(n @ LIGHT)
        cols.append(c[None, :] * shade[:, None])
        a = 0.35 if get(mat)["kind"] in ("glass",) else 1.0
        alph.append(np.full(len(tris), a))
        part.append(np.full(len(tris), i))
    return np.concatenate(T), np.concatenate(cols), np.concatenate(alph), np.concatenate(part)


def outlines(img, zb, ids, rel_depth=0.01, colour=(0.12, 0.12, 0.14)):
    """Dark lines where the part changes or the depth jumps (silhouettes and creases between parts)."""
    edge = np.zeros(zb.shape, bool)
    fin = np.isfinite(zb)
    span = (zb[fin].max() - zb[fin].min()) if fin.any() else 1.0
    for ax in (0, 1):
        a = np.take(ids, range(ids.shape[ax] - 1), axis=ax); b = np.take(ids, range(1, ids.shape[ax]), axis=ax)
        za = np.take(zb, range(zb.shape[ax] - 1), axis=ax); zb2 = np.take(zb, range(1, zb.shape[ax]), axis=ax)
        e = (a != b) | (np.abs(np.nan_to_num(za, neginf=-1e18) - np.nan_to_num(zb2, neginf=-1e18)) > rel_depth * span)
        if ax == 0:
            edge[:-1] |= e
        else:
            edge[:, :-1] |= e
    out = img.copy()
    out[edge] = out[edge] * 0.3 + np.array(colour) * 0.7
    return out, edge


def view(model, az=-50, el=25, size=600, span=None, centre=None, with_lines=True, return_buffers=False):
    T, cols, alph, part = _gather(model)
    a, e = math.radians(az), math.radians(el)
    fwd = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    right = np.cross([0, 0, 1], fwd) if abs(fwd[2]) < 0.999 else np.array([1.0, 0, 0])
    right /= np.linalg.norm(right)
    up = np.cross(fwd, right)
    P = T.reshape(-1, 3)
    lo, hi = P.min(0), P.max(0)
    c = (lo + hi) / 2 if centre is None else np.asarray(centre)
    if span is None:
        q = P - c
        span = 2.1 * max(np.abs(q @ right).max(), np.abs(q @ up).max()) + 1e-6
    s = size / span
    C = T - c
    X, Y, Z = C @ right * s + size / 2, size / 2 - C @ up * s, C @ fwd
    img, zb, ids = _raster(X, Y, Z, cols, size, size, alph)
    if with_lines:
        img, _ = outlines(img, zb, np.where(ids >= 0, part[np.maximum(ids, 0)], -1))
    return (img, zb, ids, span) if return_buffers else img


def from_camera(model, cam, scale=1.0):
    """Render the model as the photo's camera sees it: (rgb, depth, part ids) at the photo size times `scale`."""
    T, cols, alph, part = _gather(model)
    W, H = int(round(cam.w * scale)), int(round(cam.h * scale))
    P = T.reshape(-1, 3) - cam.pos
    Cc = P @ cam.R.T
    z = Cc[:, 2]
    ok = z > 10.0                                     # 1 cm in front of the camera
    u = np.where(ok, (cam.cx + cam.f * Cc[:, 0] / np.where(ok, z, 1)) * scale, np.nan)
    v = np.where(ok, (cam.cy + cam.f * Cc[:, 1] / np.where(ok, z, 1)) * scale, np.nan)
    n = len(T)
    X, Y, Z = u.reshape(n, 3), v.reshape(n, 3), (1.0 / np.where(ok, z, np.inf)).reshape(n, 3)
    img, zb, ids = _raster(X, Y, Z, cols, W, H, alph, bg=0.0)
    pid = np.where(ids >= 0, part[np.maximum(ids, 0)], -1)
    return img, zb, pid


def sheet(model, out=None, size=300, title=None):
    """Front (seen from -y), side (from +x), top and iso views at one scale with a 100 mm grid: a cheap check."""
    T, *_ = _gather(model)
    P = T.reshape(-1, 3); lo, hi = P.min(0), P.max(0)
    span = max(hi - lo) * 1.12 + 1e-6
    views = [("front", -90, 0), ("side", 0, 0), ("top", -90, 89.9), ("iso", -50, 25)]
    ims = []
    for name, az, el in views:
        img, zb, ids, _ = view(model, az, el, size, span if name != "iso" else None, (lo + hi) / 2, return_buffers=True)
        im = (img * 255).astype(np.uint8)
        if name != "iso":
            bg = ~np.isfinite(zb); s = size / span
            for k in range(-int(span / 100) - 1, int(span / 100) + 2):
                p = int(size / 2 + k * 100 * s)
                if 0 <= p < size:
                    im[bg[:, p], p] = (200, 202, 212); im[p, bg[p, :]] = (200, 202, 212)
        pi = Image.fromarray(im); ImageDraw.Draw(pi).text((4, 3), name, fill=(200, 0, 0)); ims.append(pi)
    S = Image.new("RGB", (size * 4, size + 16), "white")
    for i, im in enumerate(ims):
        S.paste(im, (i * size, 16))
    e = hi - lo
    ImageDraw.Draw(S).text((4, 2), f"{title or model.name}  bbox {e[0]:.0f} x {e[1]:.0f} x {e[2]:.0f} mm  "
                                   f"{len(T)} triangles  grid 100 mm", fill=(0, 0, 0))
    if out:
        S.save(out)
    return S
