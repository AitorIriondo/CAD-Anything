"""Proof pictures for the README: source and model split at one seam, and a row of number tiles per flagship.

    python tools/readme/proofs.py        # -> docs/media/split_*.jpg, docs/media/numbers_*.png

Every number on a tile is copied from the example's README or out/ files; the README lists where each comes from.
"""
from PIL import Image, ImageDraw

from common import (DRAW_OVERLAY, DRAW_SCAN, EX, MEDIA, OFFICE_PHOTO, OFFICE_RENDER, cover, diagonal_split, font,
                    load, pdf_page, pill, same_crop, save_jpg, video_frame)

NUMBERS = {
    "office": [("1402 mm", "camera height, ± 2.9 %", "from two desk tops at a typical 740 mm"),
               ("717 · 748 mm", "hold-out desks", "kept out of the scale; typical 700 to 770"),
               ("12 px", "median edge distance", "model vs photo, at 7008 × 4672"),
               ("0 · 0 · 0", "collisions · floating · unsupported", "checked on 8.1 million samples")],
    "tiny": [("86 / 86", "frames solved", "structure from motion, one shared camera"),
             ("0.74 px", "reprojection error", "6,855 points, 21 frames each on average"),
             ("± 3.2 %", "scale", "counter, plates and glasses together"),
             ("2413 mm", "hold-out: inner width", "a trailer house is 2200 to 2450")],
    "drawing": [("31 / 31", "written sizes met", "within 0.005 mm on the solid"),
                ("0.48 mm", "median outline distance", "model projected onto the 1919 scan"),
                ("74.17 px/in", "scale of the scan", "least squares over 20 dimensions"),
                ("¾ R ≠ 0.85 R", "the one clear disagreement", "bosses: written wins, difference reported")],
    "text": [("14 → 37", "statements → parameters", "every parameter points to its source"),
             ("25", "stated by the brief", "each inside its catalogue range"),
             ("12", "filled in, and marked", "4 typical, 1 estimated, 7 guessed"),
             ("314 mm", "door space each side", "a consequence the brief never stated")],
}


def tiles(rows, path, w=1600, h=176):
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    n, gap = len(rows), 14
    tw = (w - gap * (n + 1)) // n
    fb, fm, fs = font("semibold", 46), font("semibold", 21), font("regular", 17)
    for i, (big, label, note) in enumerate(rows):
        x = gap + i * (tw + gap)
        d.rounded_rectangle((x, gap, x + tw, h - gap), radius=14, fill=(246, 247, 249), outline=(226, 229, 234), width=2)
        d.rounded_rectangle((x, gap, x + 6, h - gap), radius=3, fill=(214, 64, 46))
        d.text((x + 24, gap + 14), big, font=fb, fill=(22, 24, 28))
        d.text((x + 24, gap + 78), label, font=fm, fill=(48, 52, 60))
        d.text((x + 24, gap + 110), note, font=fs, fill=(118, 123, 132))
    path = MEDIA / path
    path.parent.mkdir(parents=True, exist_ok=True)
    im.quantize(64).save(path, optimize=True)
    return path


def labelled(im, left, right):
    d = ImageDraw.Draw(im, "RGBA")
    f = font("regular", max(20, im.size[0] // 50))
    pill(d, (18, 18), left, f)
    w = d.textbbox((0, 0), right, font=f)[2] + 24
    pill(d, (im.size[0] - w - 18, im.size[1] - 30 - f.size), right, f, bg=(176, 40, 28, 220))
    return im


def main():
    op, orr = same_crop(load(OFFICE_PHOTO), load(OFFICE_RENDER), 1600, 1000, cx=0.53, cy=0.55, zoom=1.04)
    s = labelled(diagonal_split(op, orr, t=0.5), "the photo", "the CAD model, from the solved camera")
    print(save_jpg(s, MEDIA / "split_office.jpg", 380))

    tf, tr = video_frame(129), load(EX / "tiny-house" / "out" / "match_129.png")
    tp, trr = same_crop(tf, tr, 1280, 720)
    s = labelled(diagonal_split(tp, trr, t=0.5), "video frame 129", "the CAD model, from that frame's camera")
    print(save_jpg(s, MEDIA / "split_tiny.jpg", 330))

    scan = pdf_page(DRAW_SCAN, 74, dpi=300).crop((380, 190, 1820, 1360))     # the crop verify.py made the overlay from
    ov = load(DRAW_OVERLAY)
    ov = ov.crop((0, 0, scan.size[0], ov.size[1] - 40))                       # without its legend line
    scan = scan.crop((0, 0, ov.size[0], ov.size[1]))
    s = labelled(diagonal_split(scan, ov, t=0.4, line=(40, 40, 40)), "the 1919 drawing", "with the model's outlines in red")
    print(save_jpg(s.resize((1200, round(1200 * s.size[1] / s.size[0])), Image.LANCZOS), MEDIA / "split_drawing.jpg", 360))

    for k, rows in NUMBERS.items():
        print(tiles(rows, f"numbers_{k}.png"))


if __name__ == "__main__":
    main()
