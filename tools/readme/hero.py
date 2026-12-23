"""The README banner: four sources, and the CAD model each became, in one strip.

    python tools/readme/hero.py [--car path/to/car_render.png]      # -> docs/media/hero.jpg

Each column shows the source on top and the model below, in the same framing where the model was rendered from the
source's own camera (the office photo, a frame of the tiny-house video). The drawing column shows the 1919 scan and
the rebuilt solid; the text column shows the brief and, below it, the parking-lot model: the layout drawing made
from the brief, or a render of the car passed with --car.
"""
import argparse

from PIL import Image, ImageDraw

from common import (DRAW_RENDER, DRAW_SCAN, EX, MEDIA, OFFICE_PHOTO, OFFICE_RENDER, cover, font, load, pdf_page,
                    pill, same_crop, save_jpg, video_frame)

W, CELL, GUT = 2400, 580, 16
IH = 326                                       # 16:9 image height in a cell
BG = (17, 19, 23)


def brief_card(w, h):
    """The first statements of the parking-lot brief, set as a page that fades out."""
    im = Image.new("RGB", (w, h), (247, 245, 239))
    d = ImageDraw.Draw(im)
    ft, fb, fs = font("semibold", 21), font("regular", 17), font("mono", 15)
    d.text((26, 52), "Brief: visitor parking at the north entrance", font=ft, fill=(30, 30, 30))
    lines = [("S1", "Six bays in one row, perpendicular to the aisle."),
             ("S2", "Each bay 2.50 m wide and 5.00 m long."),
             ("S3", "Bay 1 accessible, with a 1.20 m hatched zone."),
             ("S4", "The aisle is 6.00 m wide, two-way."),
             ("S6", "Granite kerb, 150 mm wide, 150 mm high."),
             ("S7", "Concrete wheel stops, 0.80 m from the kerb."),
             ("S11", "A 2009 Citroën C4 five-door, parked backwards"),
             ("", "in bay 3, rear wheels against the stop."),
             ("S14", "The office facade 4.0 m behind the kerb.")]
    y = 92
    for tag, text in lines:
        d.text((26, y + 2), tag, font=fs, fill=(176, 70, 52))
        d.text((74, y), text, font=fb, fill=(52, 52, 56))
        y += 26
    fade = Image.new("L", (w, h), 0)
    fd = ImageDraw.Draw(fade)
    for i in range(70):
        fd.line([(0, h - 70 + i), (w, h - 70 + i)], fill=int(255 * i / 70))
    im.paste(Image.new("RGB", (w, h), (247, 245, 239)), (0, 0), fade)
    return im


def column(i, top, bottom, title, sub, canvas, d):
    x = GUT + i * (CELL + GUT)
    y0 = GUT + 4
    canvas.paste(top, (x, y0))
    canvas.paste(bottom, (x, y0 + IH + 10))
    ft = font("regular", 15)
    pill(d, (x + 12, y0 + 12), "SOURCE", ft)
    pill(d, (x + 12, y0 + IH + 22), "CAD MODEL", ft, bg=(176, 40, 28, 220))
    ty = y0 + 2 * IH + 30
    d.text((x + 2, ty), title, font=font("semibold", 34), fill=(245, 245, 247))
    d.text((x + 2, ty + 48), sub, font=font("regular", 20), fill=(158, 163, 172))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--car", help="a render of the parking lot or the car for the text column")
    a = ap.parse_args()
    H = GUT + 4 + 2 * IH + 10 + 30 + 90
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas, "RGBA")

    op, orr = same_crop(load(OFFICE_PHOTO), load(OFFICE_RENDER), CELL, IH, cx=0.56, cy=0.58, zoom=1.08)
    column(0, op, orr, "one photo", "→ 118 objects, 3,119 solids, STEP", canvas, d)

    tf = video_frame(129)
    tr = load(EX / "tiny-house" / "out" / "match_129.png")
    tp, trr = same_crop(tf, tr, CELL, IH, cx=0.5, cy=0.52, zoom=1.0)
    column(1, tp, trr, "an 8.6 s video", "→ 86 of 86 cameras solved, 44 objects", canvas, d)

    scan = pdf_page(DRAW_SCAN, 74, dpi=300).crop((380, 196, 1820, 1006))
    ds = cover(scan, CELL, IH)
    dr = cover(load(DRAW_RENDER), CELL, IH, cx=0.5, cy=0.55, zoom=1.12)
    column(2, ds, dr, "a 1919 drawing", "→ one solid, every written size met", canvas, d)

    if a.car:
        car = cover(load(a.car), CELL, IH)
    else:
        plan = load(EX / "parking-lot" / "out" / "drawings" / "PL-001_layout.png")
        car = cover(plan, CELL, IH, cx=0.285, cy=0.63, zoom=1.75)
    column(3, brief_card(CELL, IH), car, "fourteen sentences", "→ 37 parameters, each one traced", canvas, d)

    out = save_jpg(canvas, MEDIA / "hero.jpg", max_kb=590)
    print("wrote", out, canvas.size, f"{out.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
