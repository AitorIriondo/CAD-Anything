"""PL-002: the car on an A3 sheet at 1:25: side, front, rear and top views (orthographic, shaded with outlines, from
the model's own tessellation) and the sizes measured on that tessellation, next to the brief's values.

    python examples/parking-lot/cardrawing.py

The general drawing (cadanything.drawing) takes overall sizes from OpenCascade's bounding boxes, which are loose on
lofted surfaces (it printed 4388 mm for a 4256 mm car), and its hidden-line outlines of smooth lofts can drop parts of
the silhouette. Measuring the mesh and drawing its shaded views avoids both.
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))

SC = 25.0                    # 1:25


def _basis(az, el):
    a, e = math.radians(az), math.radians(el)
    fwd = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    right = np.cross([0, 0, 1], fwd) if abs(fwd[2]) < 0.999 else np.array([1.0, 0, 0])
    right /= np.linalg.norm(right)
    return right, np.cross(fwd, right)


def main(parts=None, info=None, meas=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    from cadanything.model import Model
    from cadanything.render_fast import view
    import car as CAR
    if parts is None:
        import build as B
        B.materials()
        parts, info = B.car_parts()
    meas = meas or CAR.measured(parts)
    m = Model("car")
    for lb, s, mat in parts:
        m.add(f"Car | {lb}", s, mat)
    span = 4800.0
    centre = np.array([info["wheelbase"] / 2 + (info["length"] - info["wheelbase"] - 2 * info["rear_overhang"]) / 2 * 0, 0, 800])
    centre[0] = (info["wheelbase"] + (info["length"] - info["wheelbase"] - info["rear_overhang"]) - info["rear_overhang"]) / 2
    W_, H_ = 420.0, 297.0
    fig = plt.figure(figsize=(W_ / 25.4, H_ / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W_); ax.set_ylim(0, H_); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((10, 10), W_ - 20, H_ - 20, fill=False, lw=1.2))
    views = {"SIDE VIEW (left)": ((-90, 0), (125, 215)), "FRONT VIEW": ((0, 0), (285, 215)), "REAR VIEW": ((180, 0), (360, 215)),
             "TOP VIEW": ((90, 89.9), (125, 105))}
    size = 1600
    placed = {}
    for title, ((az, el), (px, py)) in views.items():
        img = np.asarray(view(m, az, el, size, span=span, centre=centre), float)
        if img.max() > 1.5:
            img = img / 255.0
        bg = (img.min(2) > 0.92) & (np.ptp(img, axis=2) < 0.02)              # the renderer's empty background
        g = img.mean(2, keepdims=True)
        img = np.clip(0.55 * img + 0.45 * g + 0.10, 0, 1)                # muted colours: a technical illustration
        rgba = np.dstack([img, (~bg).astype(float)])
        ys, xs = np.nonzero(~bg)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        pix = span / size / SC                                            # paper mm per pixel
        left, top = px - span / SC / 2, py + span / SC / 2
        ext = (left + x0 * pix, left + x1 * pix, top - y1 * pix, top - y0 * pix)
        ax.imshow(rgba[y0:y1, x0:x1], extent=ext, zorder=1, interpolation="lanczos")
        ax.text((ext[0] + ext[1]) / 2, ext[3] + 4, title, ha="center", fontsize=9, weight="bold")
        placed[title] = (px, py, _basis(az, el))

    def to_paper(title, p):
        px, py, (r, u) = placed[title]
        q = np.asarray(p, float) - centre
        return px + (q @ r) / SC, py + (q @ u) / SC

    def dim(a, b, off, text, vertical=False):
        (x0, y0), (x1, y1) = a, b
        if not vertical:
            yy = min(y0, y1) + off
            ax.annotate("", (x0, yy), (x1, yy), arrowprops=dict(arrowstyle="<->", lw=0.6), zorder=3)
            ax.plot([x0, x0], [y0, yy], lw=0.3, color="k"); ax.plot([x1, x1], [y1, yy], lw=0.3, color="k")
            ax.text((x0 + x1) / 2, yy - 3.2 if off < 0 else yy + 0.8, text, ha="center", fontsize=7, zorder=3)
        else:
            xx = max(x0, x1) + off
            ax.annotate("", (xx, y0), (xx, y1), arrowprops=dict(arrowstyle="<->", lw=0.6), zorder=3)
            ax.plot([x0, xx], [y0, y0], lw=0.3, color="k"); ax.plot([x1, xx], [y1, y1], lw=0.3, color="k")
            ax.text(xx + 1.0, (y0 + y1) / 2, text, va="center", fontsize=7, rotation=90, zorder=3)

    xr = -info["rear_overhang"]; xf = xr + meas["length"]
    sv = "SIDE VIEW (left)"
    dim(to_paper(sv, (xr, 0, 0)), to_paper(sv, (xf, 0, 0)), -14, f"{meas['length']:.0f} (length, measured)")
    dim(to_paper(sv, (0, 0, 0)), to_paper(sv, (info['wheelbase'], 0, 0)), -7, f"{info['wheelbase']:.0f} wheelbase")
    dim(to_paper(sv, (xf, 0, 0)), to_paper(sv, (xf, 0, meas["height"])), 8, f"{meas['height']:.0f} height", vertical=True)
    dim(to_paper(sv, (0, 0, 0)), to_paper(sv, (0, 0, info["tyre_d"])), -20 - 0, f"tyre {info['tyre_d']:.1f}", vertical=True)
    fv = "FRONT VIEW"
    w2 = meas["width_without_mirrors"] / 2
    dim(to_paper(fv, (xf, w2, 0)), to_paper(fv, (xf, -w2, 0)), -14, f"{meas['width_without_mirrors']:.0f} width")
    tw = info["track"] / 2
    tw = info.get("track_front", info["track"]) / 2
    dim(to_paper(fv, (xf, tw, 0)), to_paper(fv, (xf, -tw, 0)), -7, f"{2 * tw:.0f} front track")
    rv = "REAR VIEW"
    wm = meas["width_with_mirrors"] / 2
    dim(to_paper(rv, (xr, wm, meas['height'])), to_paper(rv, (xr, -wm, meas['height'])), 8, f"{meas['width_with_mirrors']:.0f} over mirrors")
    notes = ["NOTES",
             "1. Scale 1:25 on A3, mm. Views are orthographic renders of the model's tessellation (outlines and shading),",
             "   sizes measured on the same tessellation.",
             f"2. Brief S11: a 2009 Citroën C4 five-door on {info.get('tyre', '205/55 R16')} tyres. Manufacturer data: length",
             f"   {info['length']:.0f}, width {info['width']:.0f}, height {info['height']:.0f}, wheelbase {info['wheelbase']:.0f}, "
             f"tracks {info.get('track_front', 0):.0f} / {info.get('track_rear', 0):.0f}.",
             f"3. Measured on the model: length {meas['length']:.0f}, width {meas['width_without_mirrors']:.0f} "
             f"({meas['width_with_mirrors']:.0f} over mirrors),",
             f"   height {meas['height']:.0f}, body {meas['body_bottom']:.0f} above the ground.",
             "4. Shape from sourced features of that car (see README); no badges, emblems or lettering; blank plates."]
    for i, s in enumerate(notes):
        ax.text(222, 112 - 5 * i, s, fontsize=6.8 if i else 9, weight="bold" if i == 0 else "normal")
    ax.add_patch(Rectangle((262, 14), 148, 40, fill=False, lw=1.0))
    ax.text(265, 46, "Hatchback modelled on the 2009 C4 five-door", fontsize=9, weight="bold")
    ax.text(265, 38, "PL-002    scale 1:25    A3    mm", fontsize=8)
    ax.text(265, 31, "CAD-Anything, from the brief's statement S11 and manufacturer data", fontsize=7)
    out = HERE / "out" / "drawings"; out.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"PL-002_car.{ext}", dpi=200)
    print("PL-002 written")


if __name__ == "__main__":
    main()
