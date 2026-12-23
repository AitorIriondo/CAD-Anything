"""Make the input of the drawing case: a dimensioned two-view drawing of a bracket plate (drawing.png, 150 dpi).

    python evals/drawing-bracket/make_drawing.py

The sizes live in STATED below and nowhere else: check.py grades against the same table, so the drawing and the
grade cannot drift apart. Plain matplotlib, so the input does not depend on the package it is used to test.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                    # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch               # noqa: E402

HERE = Path(__file__).resolve().parent
STATED = {"length": 120.0, "width": 80.0, "thickness": 10.0, "corner_r": 8.0,
          "hole_d": 9.0, "hole_pitch_x": 100.0, "hole_pitch_y": 60.0, "bore_d": 30.0}


def dim(ax, p0, p1, off, text, horizontal=True):
    """A linear dimension between p0 and p1, its line `off` mm away, with extension lines and arrows."""
    (x0, y0), (x1, y1) = p0, p1
    kw = dict(color="k", lw=0.6)
    if horizontal:
        y = y0 + off
        ax.plot([x0, x0], [y0 + 1.5 * (1 if off > 0 else -1), y + 2 * (1 if off > 0 else -1)], **kw)
        ax.plot([x1, x1], [y1 + 1.5 * (1 if off > 0 else -1), y + 2 * (1 if off > 0 else -1)], **kw)
        ax.annotate("", (x0, y), (x1, y), arrowprops=dict(arrowstyle="<|-|>", lw=0.6, color="k", shrinkA=0, shrinkB=0))
        ax.text((x0 + x1) / 2, y + 1.2, text, ha="center", va="bottom", fontsize=9)
    else:
        x = x0 + off
        ax.plot([x0 + 1.5 * (1 if off > 0 else -1), x + 2 * (1 if off > 0 else -1)], [y0, y0], **kw)
        ax.plot([x1 + 1.5 * (1 if off > 0 else -1), x + 2 * (1 if off > 0 else -1)], [y1, y1], **kw)
        ax.annotate("", (x, y0), (x, y1), arrowprops=dict(arrowstyle="<|-|>", lw=0.6, color="k", shrinkA=0, shrinkB=0))
        ax.text(x - 1.2, (y0 + y1) / 2, text, ha="right", va="center", fontsize=9, rotation=90)


def main():
    s = STATED
    L, W, T, R = s["length"], s["width"], s["thickness"], s["corner_r"]
    px, py = s["hole_pitch_x"] / 2, s["hole_pitch_y"] / 2
    fig = plt.figure(figsize=(11.69, 8.27))                       # A4 landscape
    ax = fig.add_axes([0.03, 0.03, 0.94, 0.94])
    ax.set_aspect("equal"); ax.axis("off")
    ax.set_xlim(-110, 190); ax.set_ylim(-95, 115)
    # top view, centred at the origin
    ax.add_patch(FancyBboxPatch((-L / 2 + R, -W / 2 + R), L - 2 * R, W - 2 * R, boxstyle=f"round,pad={R}",
                                fill=False, lw=1.2))
    for sx in (-1, 1):
        for sy in (-1, 1):
            ax.add_patch(Circle((sx * px, sy * py), s["hole_d"] / 2, fill=False, lw=1.0))
            ax.plot([sx * px - 7, sx * px + 7], [sy * py] * 2, "k-.", lw=0.4)
            ax.plot([sx * px] * 2, [sy * py - 7, sy * py + 7], "k-.", lw=0.4)
    ax.add_patch(Circle((0, 0), s["bore_d"] / 2, fill=False, lw=1.0))
    ax.plot([-L / 2 - 5, L / 2 + 5], [0, 0], "k-.", lw=0.4); ax.plot([0, 0], [-W / 2 - 5, W / 2 + 5], "k-.", lw=0.4)
    dim(ax, (-L / 2, W / 2), (L / 2, W / 2), 22, f"{L:g}")
    dim(ax, (-px, py), (px, py), 2 + W / 2 - py + 6, f"{2 * px:g}")
    dim(ax, (-L / 2, -W / 2), (-L / 2, W / 2), -18, f"{W:g}", horizontal=False)
    dim(ax, (-px, -py), (-px, py), -(L / 2 - px) - 6, f"{2 * py:g}", horizontal=False)
    ax.annotate(f"4 x Ø{s['hole_d']:g} THRU", (px + 3.2, -py - 3.2), (px + 18, -W / 2 - 18), fontsize=9,
                arrowprops=dict(arrowstyle="-|>", lw=0.6, color="k"))
    ax.annotate(f"Ø{s['bore_d']:g} THRU", (10.6, -10.6), (22, -W / 2 - 18), fontsize=9,
                arrowprops=dict(arrowstyle="-|>", lw=0.6, color="k"))
    ax.annotate(f"4 x R{R:g}", (L / 2 - R + R * 0.707, W / 2 - R + R * 0.707), (L / 2 + 6, W / 2 + 14), fontsize=9,
                arrowprops=dict(arrowstyle="-|>", lw=0.6, color="k"))
    ax.text(0, -W / 2 - 34, "TOP VIEW", ha="center", fontsize=9)
    # front view to the right, its base on y = -W/2
    x0 = 95
    ax.plot([x0, x0 + W, x0 + W, x0, x0], [-W / 2, -W / 2, -W / 2 + T, -W / 2 + T, -W / 2], "k-", lw=1.2)
    for yc, d in ((-py, s["hole_d"]), (0, s["bore_d"]), (py, s["hole_d"])):
        for e in (-d / 2, d / 2):
            ax.plot([x0 + W / 2 + yc + e] * 2, [-W / 2, -W / 2 + T], "k--", lw=0.5)
    dim(ax, (x0 + W, -W / 2), (x0 + W, -W / 2 + T), 14, f"{T:g}", horizontal=False)
    ax.text(x0 + W / 2, -W / 2 - 34, "SIDE VIEW (from the right)", ha="center", fontsize=9)
    # title block
    ax.add_patch(plt.Rectangle((95, 50), 92, 40, fill=False, lw=1.0))
    for i, line in enumerate(["BRACKET PLATE", "Material: steel S235, 10 mm plate", "All dimensions in mm",
                              "Do not scale: use the dimensions"]):
        ax.text(98, 83 - 9 * i, line, fontsize=10 if i == 0 else 8, weight="bold" if i == 0 else None)
    fig.savefig(HERE / "drawing.png", dpi=150)
    print("wrote", HERE / "drawing.png")


if __name__ == "__main__":
    main()
