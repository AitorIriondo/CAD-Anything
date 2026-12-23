"""Crops of two A3 drawings made from the models, side by side, for the README.

    python tools/readme/sheets.py        # -> docs/media/drawings.jpg

FD-001: the side bearing redrawn from its solid (examples/from-drawing). OO-002: an office chair, drawn from the
model that was fitted to the photo (examples/open-office). The crops are of the sheets as the examples wrote them.
"""
from PIL import Image, ImageDraw

from common import DRAW_SHEET, EX, MEDIA, font, load, save_jpg

H = 900


def panel(path, box, caption):
    im = load(path).crop(box)
    im = im.resize((round(im.size[0] * H / im.size[1]), H), Image.LANCZOS)
    out = Image.new("RGB", (im.size[0], H + 54), (255, 255, 255))
    out.paste(im, (0, 0))
    d = ImageDraw.Draw(out)
    d.text((14, H + 12), caption, font=font("regular", 24), fill=(90, 94, 102))
    return out


def main():
    a = panel(DRAW_SHEET, (240, 300, 2070, 2140), "FD-001, the 1919 part redrawn in mm at 1:2 (crop)")
    b = panel(EX / "open-office" / "out" / "drawings" / "OO-002_chair-1.png", (165, 770, 1915, 2210),
              "OO-002, a chair fitted to the photo, at 1:20 (crop)")
    W = a.size[0] + b.size[0] + 24
    s = Image.new("RGB", (W, a.size[1]), (255, 255, 255))
    s.paste(a, (0, 0))
    s.paste(b, (a.size[0] + 24, 0))
    d = ImageDraw.Draw(s)
    d.line([(a.size[0] + 12, 20), (a.size[0] + 12, H - 20)], fill=(220, 222, 226), width=2)
    s = s.resize((1800, round(1800 * s.size[1] / s.size[0])), Image.LANCZOS)
    print(save_jpg(s, MEDIA / "drawings.jpg", 380))


if __name__ == "__main__":
    main()
