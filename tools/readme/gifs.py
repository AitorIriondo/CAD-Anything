"""Animated proofs for the README, composited from the examples' own pictures (no rendering).

    python tools/readme/gifs.py [office] [tiny] [drawing]     # -> docs/media/wipe_office.gif, video_tiny.gif, drawing.gif

office:  a seam sweeps across the photo and the model rendered from the solved camera (pixel for pixel the same view).
tiny:    the video plays; at frames 66, 129 and 201 it holds and turns into the model rendered from that frame's camera.
drawing: the 1919 scan briefly, the model's outlines over it as the check, then our CAD drawing FD-001, held longest.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

from common import (DRAW_OVERLAY, DRAW_SCAN, DRAW_SHEET, EX, MEDIA, OFFICE_PHOTO, OFFICE_RENDER, TINY_FRAMES,
                    cover, ease, font, gif_from_frames, load, pdf_page, pill, same_crop, video_frame)


def tag(im, text, right=False, red=False, size=18):
    im = im.copy()
    d = ImageDraw.Draw(im, "RGBA")
    f = font("regular", size)
    w = d.textbbox((0, 0), text, font=f)[2] + 24
    x = im.size[0] - w - 12 if right else 12
    pill(d, (x, im.size[1] - size - 32), text, f, bg=(176, 40, 28, 225) if red else (18, 18, 20, 200))
    return im


def office(fps=14):
    W, H = 760, 507
    a, b = same_crop(load(OFFICE_PHOTO), load(OFFICE_RENDER), W, H, cx=0.53, cy=0.55, zoom=1.04)
    A, B = np.asarray(a), np.asarray(b)
    frames = []
    path = [0.04] * 8 + [0.04 + 0.92 * ease(i / 34) for i in range(35)] + [0.96] * 10 + \
           [0.96 - 0.92 * ease(i / 34) for i in range(35)] + [0.04] * 4
    for t in path:
        x = int(t * W)
        out = A.copy()
        out[:, :x] = B[:, :x]                       # the model on the left of the seam
        im = Image.fromarray(out)
        d = ImageDraw.Draw(im)
        d.line([(x, 0), (x, H)], fill=(255, 255, 255), width=3)
        im = tag(tag(im, "CAD model", red=True), "photo", right=True)
        frames.append(im)
    return gif_from_frames(frames, MEDIA / "wipe_office.gif", fps=fps, max_mb=3.9)


def tiny(fps=12, step=7):
    W, H = 512, 288
    frames = []
    hold = {k: cover(load(EX / "tiny-house" / "out" / f"match_{k}.png"), W, H) for k in TINY_FRAMES}
    import cv2
    cap = cv2.VideoCapture(str(EX / "tiny-house" / "source" / "tiny-house_video-by-Sururi-Ballidag_Pexels.mp4"))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    i = 0
    while i < n:
        ok, f = cap.read()
        if not ok:
            break
        if i % step == 0 or i in TINY_FRAMES:
            v = cover(Image.fromarray(f[:, :, ::-1]), W, H)
            if i in TINY_FRAMES:
                m = hold[i]
                for _ in range(4):
                    frames.append(tag(v, f"video frame {i}"))
                for k in range(8):                                         # cross-fade into the model
                    frames.append(tag(Image.blend(v, m, ease(k / 7)), "CAD model, same camera", red=True))
                for _ in range(14):
                    frames.append(tag(m, "CAD model, same camera", red=True))
                for k in range(4):
                    frames.append(tag(Image.blend(m, v, ease(k / 3)), f"video frame {i}"))
            elif i % step == 0:
                frames.append(tag(v, "video"))
        i += 1
    cap.release()
    return gif_from_frames(frames, MEDIA / "video_tiny.gif", fps=fps, max_mb=3.9, colors=128, dither="bayer:bayer_scale=5")


def drawing(fps=12):
    """The scan for a moment, the model's outlines on it as the check, then the CAD drawing: first its views laid
    over the scan's places (the cross-fade keeps every view still), then the whole FD-001 sheet, held longest."""
    from proofs import SCAN_CROP, cad_plate
    scan = pdf_page(DRAW_SCAN, 74, dpi=300).crop(SCAN_CROP)
    ov = load(DRAW_OVERLAY)
    h = ov.size[1] - 40                                  # without the legend line
    scan, ov = scan.crop((0, 0, ov.size[0], h)), ov.crop((0, 0, ov.size[0], h))
    cad = cad_plate(scan.size)
    W = 720
    H = round(W * h / ov.size[0])
    scan, ov, cad = (im.resize((W, H), Image.LANCZOS) for im in (scan, ov, cad))
    sh = load(DRAW_SHEET)
    sh.thumbnail((W, H), Image.LANCZOS)                  # the whole sheet, on white
    sheet = Image.new("RGB", (W, H), (255, 255, 255))
    sheet.paste(sh, ((W - sh.size[0]) // 2, (H - sh.size[1]) // 2))
    S, O = np.asarray(scan).astype(int), np.asarray(ov).astype(int)
    ink = (np.abs(O - S).sum(2) > 110)[..., None]          # the coloured model lines only: the scan stays as it is
    O = np.where(ink, O, S).astype(np.uint8)
    S = S.astype(np.uint8)
    ov = Image.fromarray(O)
    frames = [tag(scan, "the source: a 1919 drawing")] * 10
    for k in range(8):                                   # the outlines drawn in from the top
        y = int(H * ease((k + 1) / 8))
        out = S.copy()
        out[:y] = O[:y]
        frames.append(tag(Image.fromarray(out), "check: the model's outlines", red=True))
    frames += [tag(ov, "outlines: median 0.48 mm from the lines", red=True)] * 8
    for k in range(10):
        frames.append(Image.blend(ov, cad, ease(k / 9)))
    frames += [tag(cad, "our CAD drawing, FD-001", red=True)] * 22
    for k in range(8):
        frames.append(Image.blend(cad, sheet, ease(k / 7)))
    frames += [tag(sheet, "FD-001: A3, 1:2, mm, third angle", red=True)] * 34
    for k in range(6):
        frames.append(Image.blend(sheet, scan, ease(k / 5)))
    return gif_from_frames(frames, MEDIA / "drawing.gif", fps=fps, max_mb=3.9, colors=128)


if __name__ == "__main__":
    which = sys.argv[1:] or ["office", "tiny", "drawing"]
    for w in which:
        p = globals()[w]()
        print("wrote", p, f"{p.stat().st_size / 1e6:.2f} MB")
