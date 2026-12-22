"""Reading pixel positions off a photo or a video frame: crops with rulers in full-image pixels, frames, sheets.

    from cadanything.imaging import ruler_crop, frames, contact_sheet, sample_rgb
    ruler_crop("photo.jpg", (950, 3500, 3050, 4600), "work/c.jpg", step=50)   # ticks every 50 px, labels every 100
    frames("clip.mp4", "work/frames", fps=4)                                   # f_001.jpg ... (needs ffmpeg)
    sample_rgb("photo.jpg", (2500, 4300, 2560, 4360))                          # mean sRGB of a matt patch

A mark read from a ruler crop is already in full-image pixels: nothing to convert, whatever the crop's zoom.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def load(path):
    im = Image.open(path)
    try:
        from PIL import ImageOps
        im = ImageOps.exif_transpose(im)
    except Exception:
        pass
    return im.convert("RGB")


def ruler_crop(path, box, out, max_side=1100, step=None, grid=True, marks=None):
    """Crop box (x0, y0, x1, y1) of the full image, scaled to max_side, with rulers in full-image pixels, a light
    grid, and optional marks {name: (x, y)} drawn as small crosses with their names."""
    im = load(path) if isinstance(path, (str, Path)) else path
    x0, y0, x1, y1 = box
    c = im.crop(box)
    k = min(max_side / c.width, max_side / c.height)
    c = c.resize((max(1, round(c.width * k)), max(1, round(c.height * k))), Image.LANCZOS)
    pad = 46
    S = Image.new("RGB", (c.width + pad, c.height + pad), "white")
    S.paste(c, (pad, pad))
    d = ImageDraw.Draw(S)
    span = max(x1 - x0, y1 - y0)
    step = step or next(s for s in (5, 10, 20, 25, 50, 100, 200, 250, 500, 1000) if span / s <= 24)
    for v in range((x0 // step) * step, x1 + 1, step):
        if v < x0:
            continue
        px = pad + (v - x0) * k
        big = (v // step) % 2 == 0
        d.line([(px, pad - (10 if big else 5)), (px, pad)], fill=(0, 0, 0))
        if grid:
            d.line([(px, pad), (px, S.height)], fill=(255, 0, 255) if big else (255, 160, 255), width=1)
        if big:
            d.text((px - 14, 2), str(v), fill=(0, 0, 0))
    for v in range((y0 // step) * step, y1 + 1, step):
        if v < y0:
            continue
        py = pad + (v - y0) * k
        big = (v // step) % 2 == 0
        d.line([(pad - (10 if big else 5), py), (pad, py)], fill=(0, 0, 0))
        if grid:
            d.line([(pad, py), (S.width, py)], fill=(255, 0, 255) if big else (255, 160, 255), width=1)
        if big:
            d.text((2, py - 6), str(v), fill=(0, 0, 0))
    for name, (mx, my) in (marks or {}).items():
        px, py = pad + (mx - x0) * k, pad + (my - y0) * k
        d.line([(px - 6, py), (px + 6, py)], fill=(0, 255, 255), width=2); d.line([(px, py - 6), (px, py + 6)], fill=(0, 255, 255), width=2)
        d.text((px + 5, py + 3), name, fill=(0, 200, 255))
    S.save(out, quality=90)
    return out


def sample_rgb(path, box):
    """Mean sRGB (0-255) of a box: take a matt, evenly lit patch, away from highlights and shadows."""
    a = np.asarray((load(path) if isinstance(path, (str, Path)) else path).crop(box)).reshape(-1, 3).astype(float)
    return tuple(int(round(v)) for v in np.median(a, 0))


def ffmpeg():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise RuntimeError("ffmpeg not found: install it, or pip install imageio-ffmpeg")


def frames(video, folder, fps=4.0, width=None):
    """Extract frames f_001.jpg ... at `fps` (optionally scaled to `width`). Returns the list of files."""
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    vf = f"fps={fps}" + (f",scale={width}:-2" if width else "")
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", str(video), "-vf", vf, "-q:v", "2", str(folder / "f_%03d.jpg")], check=True)
    return sorted(folder.glob("f_*.jpg"))


def contact_sheet(files, out, cols=4, width=360, label=True):
    ims = [Image.open(f).convert("RGB") for f in files]
    h = round(width * ims[0].height / ims[0].width)
    rows = -(-len(ims) // cols)
    S = Image.new("RGB", (cols * (width + 6), rows * (h + 6)), "white")
    d = ImageDraw.Draw(S)
    for i, (f, im) in enumerate(zip(files, ims)):
        x, y = (i % cols) * (width + 6), (i // cols) * (h + 6)
        S.paste(im.resize((width, h)), (x, y))
        if label:
            d.rectangle([x, y, x + 60, y + 14], fill=(0, 0, 0)); d.text((x + 3, y + 2), Path(f).stem, fill=(255, 255, 255))
    S.save(out, quality=88)
    return out
