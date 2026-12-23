"""Shared helpers for the README media scripts (tools/readme/*.py).

Every picture these scripts make is composited from files the examples already wrote (their sources and their
out/ folders), except the turntable, which renders the drawing example's solid in Blender. Nothing here changes an
example. Output goes to docs/media/.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
EX = ROOT / "examples"
MEDIA = ROOT / "docs" / "media"
WORK = ROOT / "work" / "readme"
sys.path.insert(0, str(ROOT / "skills" / "cad-anything" / "scripts"))

OFFICE_PHOTO = EX / "open-office" / "source" / "open-office_photo-by-tiago-ib-machado_Unsplash-IyBA92qZ3_A.jpg"
OFFICE_RENDER = EX / "open-office" / "out" / "match.png"          # the model from the solved camera, half size
OFFICE_OVERLAY = EX / "open-office" / "out" / "overlay.jpg"
TINY_VIDEO = EX / "tiny-house" / "source" / "tiny-house_video-by-Sururi-Ballidag_Pexels.mp4"
TINY_FRAMES = (66, 129, 201)                                       # the frames the example renders from
DRAW_SCAN = EX / "from-drawing" / "source" / "side-bearing_drawing-by-Ralph-Flagg-Windoes_Commons-93571948.pdf"
DRAW_OVERLAY = EX / "from-drawing" / "out" / "overlay.jpg"
DRAW_SHEET = EX / "from-drawing" / "out" / "drawings" / "FD-001_side_bearing_1.png"
DRAW_RENDER = EX / "from-drawing" / "out" / "render.png"

INK = (24, 26, 30)
MUTED = (110, 114, 122)
PAPER = (250, 250, 248)
ACCENT = (226, 62, 44)            # the red of the overlays

_FONTS = {
    "regular": ["segoeui.ttf", "ArialNova.ttf", "arial.ttf", "DejaVuSans.ttf"],
    "light": ["segoeuil.ttf", "ArialNova-Light.ttf", "arial.ttf", "DejaVuSans.ttf"],
    "semibold": ["seguisb.ttf", "segoeuib.ttf", "ArialNova-Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
    "bold": ["segoeuib.ttf", "ArialNova-Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"],
    "mono": ["CascadiaMono.ttf", "consola.ttf", "DejaVuSansMono.ttf"],
}


def font(kind="regular", size=24):
    dirs = [Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts", Path("/usr/share/fonts/truetype/dejavu"),
            Path("/Library/Fonts")]
    try:
        import matplotlib
        dirs.append(Path(matplotlib.get_data_path()) / "fonts" / "ttf")
    except Exception:
        pass
    for name in _FONTS[kind]:
        for d in dirs:
            p = d / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def load(path) -> Image.Image:
    return Image.open(path).convert("RGB")


def video_frame(index: int, path=TINY_VIDEO) -> Image.Image:
    """Frame `index` of the video (0-based), through OpenCV."""
    import cv2
    cap = cv2.VideoCapture(str(path))
    cap.set(cv2.CAP_PROP_POS_FRAMES, index)
    ok, f = cap.read()
    cap.release()
    if not ok:
        raise RuntimeError(f"no frame {index} in {path}")
    return Image.fromarray(f[:, :, ::-1])


def pdf_page(path, page=0, dpi=200) -> Image.Image:
    import pymupdf as fitz
    doc = fitz.open(str(path))
    pix = doc[page].get_pixmap(dpi=dpi)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def cover(im: Image.Image, w: int, h: int, cx=0.5, cy=0.5, zoom=1.0) -> Image.Image:
    """Crop to the aspect w:h around (cx, cy) (fractions of the image) and resize to w x h."""
    W, H = im.size
    s = max(w / W, h / H) * zoom
    cw, ch = w / s, h / s
    x0 = min(max(cx * W - cw / 2, 0), W - cw)
    y0 = min(max(cy * H - ch / 2, 0), H - ch)
    return im.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def same_crop(a: Image.Image, b: Image.Image, w, h, **kw):
    """The same crop of two images of one view (b may be a different resolution of a)."""
    b = b.resize(a.size, Image.LANCZOS) if b.size != a.size else b
    return cover(a, w, h, **kw), cover(b, w, h, **kw)


def diagonal_split(a: Image.Image, b: Image.Image, t=0.5, slant=0.18, line=(255, 255, 255), width=3):
    """a on the left, b on the right of a slanted seam at fraction t of the width."""
    w, h = a.size
    yy, xx = np.mgrid[0:h, 0:w]
    seam = (t + slant * (0.5 - yy / h)) * w
    m = (xx > seam)[..., None]
    out = np.where(m, np.asarray(b), np.asarray(a)).astype(np.uint8)
    im = Image.fromarray(out)
    if width:
        d = ImageDraw.Draw(im)
        d.line([((t + slant * 0.5) * w, 0), ((t - slant * 0.5) * w, h)], fill=line, width=width)
    return im


def pill(d: ImageDraw.ImageDraw, xy, text, f, fg=(255, 255, 255), bg=(18, 18, 20, 190), pad=(12, 6)):
    x, y = xy
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    box = (x, y, x + r - l + 2 * pad[0], y + b - t + 2 * pad[1])
    d.rounded_rectangle(box, radius=(box[3] - box[1]) // 2, fill=bg)
    d.text((x + pad[0] - l, y + pad[1] - t), text, font=f, fill=fg)
    return box


def save_jpg(im: Image.Image, path, max_kb: int, q0=90):
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    for q in range(q0, 40, -4):
        im.save(path, "JPEG", quality=q, optimize=True, progressive=True, subsampling=0 if q >= 85 else 2)
        if path.stat().st_size <= max_kb * 1024:
            break
    return path


def gif_from_frames(frames, path, fps=14, width=None, max_mb=4.0, colors=192, dither="sierra2_4a"):
    """Frames (PIL images) -> an optimised GIF through ffmpeg's palettegen/paletteuse (imageio-ffmpeg)."""
    import imageio_ffmpeg
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = WORK / ("gif_" + path.stem); tmp.mkdir(parents=True, exist_ok=True)
    for f in tmp.glob("*.png"):
        f.unlink()
    for i, f in enumerate(frames):
        f.save(tmp / f"f_{i:04d}.png")
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    for c in (colors, 128, 96, 64):
        scale = f"scale={width}:-1:flags=lanczos," if width else ""
        vf = (f"{scale}split[a][b];[a]palettegen=max_colors={c}:stats_mode=diff[p];"
              f"[b][p]paletteuse=dither={dither}:diff_mode=rectangle")
        r = subprocess.run([ff, "-y", "-framerate", str(fps), "-i", str(tmp / "f_%04d.png"), "-vf", vf, "-loop", "0",
                            str(path)], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-600:])
        if path.stat().st_size <= max_mb * 1024 * 1024:
            break
    return path


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)
