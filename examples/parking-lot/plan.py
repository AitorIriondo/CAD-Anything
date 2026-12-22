"""PL-001: the layout as an A3 plan at 1:100, drawn from the brief's parameters and the model's car outline, with the
stated sizes dimensioned and each one tagged with its statement number (S1...S12).

    python examples/parking-lot/plan.py        # -> out/drawings/PL-001_layout.pdf and .png

A general drawing (cadanything.drawing) shows a lot of 18 m at 1:500 with three views; a site plan needs one view at
a scale where a 100 mm line can be seen, dimension chains along the bays and notes that say where each size came from.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
import build as B                                                     # noqa: E402

SCALE = 100.0           # 1:100: model mm / SCALE = paper mm


def car_outline(m):
    """Plan outline of the car: the convex hull of its tessellated parts (mm)."""
    from scipy.spatial import ConvexHull
    from cadanything.mesh import triangles
    pts = []
    for p in m.parts:
        if p.object == "Car":
            V, _ = triangles(p.shape, 2.0, 0.5)
            pts.append(V[:, :2])
    P = np.vstack(pts)
    return P[ConvexHull(P).vertices]


def main(m=None, B_=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Polygon, Circle
    global B
    if B_ is not None:
        B = B_
    m = m or B.build()
    W_, H_ = 420.0, 297.0
    fig = plt.figure(figsize=(W_ / 25.4, H_ / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W_); ax.set_ylim(0, H_); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((10, 10), W_ - 20, H_ - 20, fill=False, lw=1.2))
    # model mm -> paper mm, origin so the lot sits left of the title block
    ox, oy = 30.0 - B.X0 / SCALE, 120.0
    T = lambda x, y: (ox + x / SCALE, oy + y / SCALE)
    R = lambda x0, x1, y0, y1, **k: ax.add_patch(Rectangle(T(x0, y0), (x1 - x0) / SCALE, (y1 - y0) / SCALE, **k))
    yS = -B.AISLE
    R(B.X0, B.X1, yS, B.KERB_Y, fc="#d9d9d9", ec="k", lw=0.6)                                   # asphalt
    R(B.X0, B.X1, B.KERB_Y, B.KERB_Y + B.KERB_W, fc="#9a9a9a", ec="k", lw=0.4)                 # kerbs
    R(B.X0, B.X1, yS - B.KERB_W, yS, fc="#9a9a9a", ec="k", lw=0.4)
    R(B.X0, B.X1, B.KERB_Y + B.KERB_W, B.KERB_Y + B.KERB_W + B.VERGE_W, fc="#cfe3bf", ec="k", lw=0.4)   # verge
    R(B.X0, B.X1, yS - B.KERB_W - B.FOOTWAY_W, yS - B.KERB_W, fc="#ece7dd", ec="k", lw=0.4)           # footway
    for x in B.LINES_X:
        R(x - B.LINE_W / 2, x + B.LINE_W / 2, 0, B.KERB_Y, fc="k", ec="none")
    xa, xb = B.BAY_W + B.LINE_W / 2, B.BAY_W + B.ACCESS - B.LINE_W / 2
    for k in range(-14, 14):                                                                  # hatching, clipped
        y0 = k * 400.0
        xs = np.array([xa, xb]); ys = y0 + (xs - xa)
        ys = np.clip(ys, 0, B.KERB_Y)
        if ys[1] > ys[0]:
            x0 = xa + (ys[0] - y0); x1 = xa + (ys[1] - y0)
            ax.plot(*zip(T(x0, ys[0]), T(x1, ys[1])), color="k", lw=0.8)
    for xc in B.BAY_X:
        R(xc - B.STOP_L / 2, xc + B.STOP_L / 2, B.STOP_FACE - B.STOP_D, B.STOP_FACE, fc="#bdb7ad", ec="k", lw=0.4)
    yP = yS - B.KERB_W - B.FOOTWAY_W / 2
    for x in (B.ROW_LEN * 0.17, B.ROW_LEN * 0.5, B.ROW_LEN * 0.83):
        R(x - B.PLANTER / 2, x + B.PLANTER / 2, yP - B.PLANTER / 2, yP + B.PLANTER / 2, fc="#c8c4bb", ec="k", lw=0.5)
        ax.add_patch(Circle(T(x, yP), B.CROWN_D / 2 / SCALE, fill=False, ls="--", lw=0.5))
    lx, ly = B.ROW_LEN + 600, B.KERB_Y + B.KERB_W + (B.VERGE_W - B.HEDGE_D) / 2
    ax.add_patch(Circle(T(lx, ly), 0.9, fc="k"))
    ax.plot(*zip(T(lx, ly), T(lx, ly - 1300)), color="k", lw=0.6)
    px, py = B.ROW_LEN - 400, B.KERB_Y + B.KERB_W + 450
    R(px - 230, px + 230, py - 170, py + 170, fc="#24507a", ec="k", lw=0.4)
    ax.add_patch(Polygon([T(*p) for p in car_outline(m)], closed=True, fc="#b52a2a", ec="k", lw=0.6, alpha=0.85))
    # bay numbers
    for i, xc in enumerate(B.BAY_X):
        ax.text(*T(xc, 600), str(i + 1), ha="center", va="center", fontsize=9, weight="bold")

    def dim(p0, p1, off, text, horiz=True):
        (x0, y0), (x1, y1) = T(*p0), T(*p1)
        if horiz:
            yy = y0 + off
            ax.annotate("", (x0, yy), (x1, yy), arrowprops=dict(arrowstyle="<->", lw=0.5))
            ax.plot([x0, x0], [y0, yy], lw=0.3, color="k"); ax.plot([x1, x1], [y1, yy], lw=0.3, color="k")
            ax.text((x0 + x1) / 2, yy + 1.0, text, ha="center", va="bottom", fontsize=6.5)
        else:
            xx = x0 + off
            ax.annotate("", (xx, y0), (xx, y1), arrowprops=dict(arrowstyle="<->", lw=0.5))
            ax.plot([x0, xx], [y0, y0], lw=0.3, color="k"); ax.plot([x1, xx], [y1, y1], lw=0.3, color="k")
            ax.text(xx - 1.0, (y0 + y1) / 2, text, ha="right", va="center", fontsize=6.5, rotation=90)

    top = B.KERB_Y + B.KERB_W + B.VERGE_W
    for i in range(len(B.LINES_X) - 1):
        a, b = B.LINES_X[i], B.LINES_X[i + 1]
        lab = f"{b - a:.0f}" + (" S3" if i == 1 else " S2")
        dim((a, top), (b, top), 6, lab)
    dim((B.X0, 0), (B.X0, B.KERB_Y), -4, f"{B.BAY_L:.0f} S2", horiz=False)
    dim((B.X0, yS), (B.X0, 0), -4, f"{B.AISLE:.0f} S4", horiz=False)
    dim((B.X1, B.STOP_FACE), (B.X1, B.KERB_Y), 4, f"{B.STOP_GAP:.0f} S7", horiz=False)
    dim((B.LINES_X[0], top), (B.LINES_X[-1], top), 14, f"{B.LINES_X[-1]:.0f} (S1, S2, S3)")
    # notes and title block
    notes = ["NOTES", "1. Plan at 1:100 on A3, mm. Sizes to line centres (S2).",
             "2. Source: description.md, statements S1-S12. Each dimension carries",
             "   its statement number. Sizes the brief leaves open are typical or",
             "   guessed: see out/brief.md and out/evidence.md.",
             f"3. Car (S11): bay {B.CAR_BAY}, backwards, rear tyres on the wheel stop;",
             f"   tyre {B.TYRE} = {B.INFO['tyre_d']:.1f} mm; rear bumper {B.INFO['rear_clear_of_kerb']:.0f} mm",
             f"   clear of the kerb; {B.INFO['door_gap_each_side']:.0f} mm door space each side.",
             "4. Verge, footway and planter spacing guessed; trees dashed (crown)."]
    for i, s in enumerate(notes):
        ax.text(262, 110 - 5 * i, s, fontsize=7 if i else 9, weight="bold" if i == 0 else "normal", family="DejaVu Sans")
    tb = [(262, 18, 148, 26)]
    ax.add_patch(Rectangle((262, 14), 148, 40, fill=False, lw=1.0))
    ax.text(265, 46, "Visitor parking, north entrance: layout", fontsize=10, weight="bold")
    ax.text(265, 38, "PL-001    scale 1:100    A3    mm", fontsize=8)
    ax.text(265, 31, "CAD-Anything, from a text description (no drawing, no photo)", fontsize=7)
    ax.text(265, 24, "Evidence: S stated by the brief, T typical, G guessed", fontsize=7)
    # north arrow
    ax.annotate("N", (400, 270), (400, 255), ha="center", fontsize=9, arrowprops=dict(arrowstyle="-|>", lw=1))
    out = HERE / "out" / "drawings"; out.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out / f"PL-001_layout.{ext}", dpi=200)
    print("PL-001 written")


if __name__ == "__main__":
    main()
