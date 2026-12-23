"""Proof pictures for the README: source and model split at one seam, and a row of number tiles per flagship.

    python tools/readme/proofs.py        # -> docs/media/split_*.jpg, docs/media/numbers_*.png

Every number on a tile is copied from the example's README or out/ files; the README lists where each comes from.
"""
from PIL import Image, ImageDraw

from common import (DRAW_OVERLAY, DRAW_SCAN, DRAW_SHEET, EX, MEDIA, OFFICE_PHOTO, OFFICE_RENDER, cover, diagonal_split, font,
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


SCAN_CROP = (380, 190, 1820, 1360)


def cad_plate(size):
    """The redrawn sheet FD-001 laid out like the 1919 plate: each of its views (with its dimensions) cut from the
    sheet, scaled to the scan's scale and put where the same view sits on the scan, by the same datums verify.py
    used for the overlay (the hole pattern's centre, the back face, the end walls' middle)."""
    import json
    import numpy as np
    meas = json.loads((EX / "from-drawing" / "measurements.json").read_text(encoding="utf-8"))
    views = json.loads((EX / "from-drawing" / "out" / "drawings" / "FD-001_views.json").read_text(encoding="utf-8"))
    sheet = load(DRAW_SHEET)
    k = sheet.size[0] / views["paper_mm"][0]                       # png px per paper mm
    px_mm = meas["scale_px_per_inch"]["all"] / 25.4                # scan px per mm of the part
    f = px_mm * views["scale"] / k                                 # png px -> scan px
    L = {n: v[0] for n, v in meas["lines_px"].items()}
    cx, cy = meas["hole_pattern_centre_px"]
    at = {"front": (cx, cy), "side": (L["side.back"], (L["side.hole_up"] + L["side.hole_lo"]) / 2),
          "section": ((L["sec.left"] + L["sec.right"]) / 2, L["sec.back"])}
    margin = {"front": (30, 25, 32, 20), "side": (22, 25, 16, 3), "section": (14, 30, 16, 10)}    # left, below, right, above (paper mm); the side view without its title, which the scan crop would cut
    canvas = np.full((size[1], size[0], 3), 255, np.uint8)
    for name in ("section", "side", "front"):
        x0, y0, x1, y1 = views["boxes_paper_mm"][name]
        ml, mb, mr, mt = margin[name]
        box = (int((x0 - ml) * k), int((297 - y1 - mt) * k), int((x1 + mr) * k), int((297 - y0 + mb) * k))
        crop = sheet.crop(box)
        crop = crop.resize((round(crop.size[0] * f), round(crop.size[1] * f)), Image.LANCZOS)
        ox, oy = views["origin_paper_mm"][name]
        ox_px, oy_px = (ox * k - box[0]) * f, ((297 - oy) * k - box[1]) * f
        X = int(round(at[name][0] - SCAN_CROP[0] - ox_px)); Y = int(round(at[name][1] - SCAN_CROP[1] - oy_px))
        a = np.asarray(crop)
        xa, ya = max(0, X), max(0, Y)
        xb, yb = min(size[0], X + a.shape[1]), min(size[1], Y + a.shape[0])
        canvas[ya:yb, xa:xb] = np.minimum(canvas[ya:yb, xa:xb], a[ya - Y:yb - Y, xa - X:xb - X])
    return Image.fromarray(canvas)


def main():
    op, orr = same_crop(load(OFFICE_PHOTO), load(OFFICE_RENDER), 1600, 1000, cx=0.53, cy=0.55, zoom=1.04)
    s = labelled(diagonal_split(op, orr, t=0.5), "the photo", "the CAD model, from the solved camera")
    print(save_jpg(s, MEDIA / "split_office.jpg", 380))

    tf, tr = video_frame(129), load(EX / "tiny-house" / "out" / "match_129.png")
    tp, trr = same_crop(tf, tr, 1280, 720)
    s = labelled(diagonal_split(tp, trr, t=0.5), "video frame 129", "the CAD model, from that frame's camera")
    print(save_jpg(s, MEDIA / "split_tiny.jpg", 330))

    scan = pdf_page(DRAW_SCAN, 74, dpi=300).crop(SCAN_CROP)            # the crop verify.py made the overlay from
    cad = cad_plate(scan.size)
    s = labelled(diagonal_split(scan, cad, t=0.29, line=(40, 40, 40)), "the 1919 drawing", "our CAD drawing (FD-001, mm)")
    print(save_jpg(s.resize((1200, round(1200 * s.size[1] / s.size[0])), Image.LANCZOS), MEDIA / "split_drawing.jpg", 360))

    for k, rows in NUMBERS.items():
        print(tiles(rows, f"numbers_{k}.png"))


if __name__ == "__main__":
    main()
