"""One clean colour per part, read from the photo: the light's colour cast and its brightness taken out, highlights
and shadows left out. The renderer then shades the part itself (smooth gradients, real reflections), and nothing of
the photo's print is pasted onto the model.

    from cadanything.colour import Palette
    pal = Palette(photo_rgb, neutral=[(500, 60, 900, 250), ...], field=light_field)   # grey things in the photo
    rgb = pal.of(mask)                  # sRGB 0-255 albedo of the masked part
    light_rgb = pal.light_rgb()         # the colour of the light, for the renderer's lamps

`neutral` boxes cover surfaces that are grey in reality (concrete, steel, a white wall): their average colour is the
light's cast. With `neutral_value` (their true brightness, sRGB 0-255, e.g. 232 for white china) the exposure is set
too, so colours come out as reflectances, not as how bright the photo happened to be. `field` (cadanything.phototex.light_field) divides out how strongly each place is lit.
"""
from __future__ import annotations

import numpy as np


def to_linear(rgb_u8):
    x = np.asarray(rgb_u8, np.float32) / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def to_srgb_u8(lin):
    x = np.clip(np.asarray(lin, np.float32), 0, 1)
    s = np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    return tuple(int(round(255 * v)) for v in s)


class Palette:
    def __init__(self, photo_rgb, neutral=(), field=None, exposure=1.0, neutral_value=None):
        self.lin = to_linear(photo_rgb)
        self.field = field
        self.exposure = exposure
        if neutral:
            meds = []
            for x0, y0, x1, y1 in neutral:
                m = np.median(self.lin[y0:y1, x0:x1].reshape(-1, 3), 0)
                meds.append(m / m.mean())
            cast = np.mean(meds, 0)
        else:
            cast = np.ones(3)
        self.cast = cast / cast.mean()            # the light's colour, relative (mean 1)
        self.gains = 1.0 / self.cast
        if neutral and neutral_value is not None:  # the grey things have a known brightness (white china: about 232)
            lv = np.mean([np.median(self.lin[y0:y1, x0:x1].reshape(-1, 3) * self.gains, 0).mean() for x0, y0, x1, y1 in neutral])
            target = float(to_linear(np.array([neutral_value]))[0])
            self.exposure = exposure * target / max(lv, 1e-6)

    def light_rgb(self):
        c = self.cast / self.cast.max()
        return to_srgb_u8(c)

    def of(self, mask, lo=35, hi=80, max_value=0.92):
        """Albedo of the masked pixels: the cast removed, divided by the light field, then the median of the pixels
        between the lo and hi percentiles of brightness (no highlights, no shadows)."""
        px = self.lin[mask] * self.gains * self.exposure
        if self.field is not None:
            px = px / np.clip(self.field[mask], 0.25, 4.0)[:, None]
        if len(px) == 0:
            return (128, 128, 128)
        L = px @ np.array([0.2126, 0.7152, 0.0722])
        a, b = np.percentile(L, [lo, hi])
        sel = (L >= a) & (L <= b)
        c = np.median(px[sel] if sel.sum() > 10 else px, 0)
        if c.max() > max_value:
            c = c * max_value / c.max()
        return to_srgb_u8(c)
