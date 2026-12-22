"""Materials: one name per surface finish, used by every renderer and exporter. The fast renderer and the exports use
the base colour; the Blender renderer builds the full shader (procedural wood grain, fabric weave, rattan, rug
patterns, concrete, leaves, metals, glass, light-emitting shades) from `kind` and its settings.

    from cadanything.materials import define
    define("velvet orange", kind="velvet", rgb=(205, 92, 40))
    define("oak", kind="wood", rgb=(176, 128, 82), rgb2=(140, 96, 58), scale_mm=180, grain_dir="x")

Colours are sRGB 0-255 as read from a photo (sample a matt, evenly lit area). `scale_mm` is the size of one repeat
of a pattern on the object (a plank, a weave cell, a rug motif).

kind "projected" takes its colour from an image seen by a camera (the source photo, de-lit and filtered by
cadanything.phototex): settings image=<path>, camera=<Camera.blender_projection() dict>, plus rough. Use it for faces
the photo saw head on (things on a wall, fronts of boxes); exports and the fast renderer use `rgb`.
"""
from __future__ import annotations

import colorsys
import hashlib

KINDS = ("plain", "wood", "fabric", "velvet", "leather", "rattan", "rug", "metal", "brushed", "glass", "frosted",
         "mirror", "ceramic", "plaster", "concrete", "leaf", "plastic", "rubber", "emit", "paper", "screen", "terrazzo", "projected")

MATERIALS = {
    "white":        dict(kind="plastic", rgb=(236, 236, 232), rough=0.45),
    "black":        dict(kind="plastic", rgb=(28, 28, 30), rough=0.4),
    "grey":         dict(kind="plastic", rgb=(140, 142, 146), rough=0.5),
    "dark":         dict(kind="plastic", rgb=(62, 64, 68), rough=0.45),
    "plaster":      dict(kind="plaster", rgb=(228, 222, 212), rough=0.9),
    "concrete":     dict(kind="concrete", rgb=(150, 148, 142), rgb2=(118, 116, 110), rough=0.85, scale_mm=900),
    "oak":          dict(kind="wood", rgb=(182, 136, 92), rgb2=(146, 102, 64), rough=0.55, scale_mm=200, grain_dir="x"),
    "pine":         dict(kind="wood", rgb=(214, 172, 120), rgb2=(178, 128, 80), rough=0.6, scale_mm=160, grain_dir="x"),
    "walnut":       dict(kind="wood", rgb=(110, 72, 46), rgb2=(78, 50, 32), rough=0.45, scale_mm=220, grain_dir="x"),
    "plywood":      dict(kind="wood", rgb=(200, 160, 112), rgb2=(170, 128, 84), rough=0.6, scale_mm=260, grain_dir="x"),
    "steel":        dict(kind="metal", rgb=(170, 172, 176), rough=0.35),
    "aluminium":    dict(kind="brushed", rgb=(196, 198, 202), rough=0.3),
    "chrome":       dict(kind="metal", rgb=(230, 232, 236), rough=0.06),
    "brass":        dict(kind="metal", rgb=(212, 168, 82), rough=0.25),
    "gold":         dict(kind="metal", rgb=(222, 178, 86), rough=0.2),
    "black_metal":  dict(kind="metal", rgb=(36, 36, 38), rough=0.45),
    "glass":        dict(kind="glass", rgb=(235, 242, 245), rough=0.0),
    "frosted":      dict(kind="frosted", rgb=(240, 240, 238), rough=0.35),
    "mirror":       dict(kind="mirror", rgb=(235, 237, 240), rough=0.02),
    "ceramic_white":dict(kind="ceramic", rgb=(238, 236, 230), rough=0.15),
    "rubber":       dict(kind="rubber", rgb=(24, 24, 26), rough=0.8),
    "paper":        dict(kind="paper", rgb=(238, 236, 228), rough=0.9),
    "leaf":         dict(kind="leaf", rgb=(52, 92, 50), rgb2=(84, 128, 66), rough=0.45),
    "soil":         dict(kind="concrete", rgb=(62, 46, 34), rgb2=(44, 32, 24), rough=0.95, scale_mm=60),
    "screen":       dict(kind="screen", rgb=(12, 14, 18), rough=0.12),
    "lamp_shade":   dict(kind="emit", rgb=(250, 244, 232), strength=6.0),
    "led":          dict(kind="emit", rgb=(255, 246, 228), strength=25.0),
    "fabric_grey":  dict(kind="fabric", rgb=(120, 122, 124), rough=0.9, scale_mm=3),
    "mesh_grey":    dict(kind="fabric", rgb=(150, 152, 154), rough=0.85, scale_mm=2),
}


def define(name, kind="plain", rgb=(180, 180, 180), **settings):
    """Add or replace a material. Returns its name, so `m.add(label, shape, define(...))` reads naturally."""
    if kind not in KINDS:
        raise ValueError(f"material kind {kind!r}: use one of {KINDS}")
    MATERIALS[name] = dict(kind=kind, rgb=tuple(rgb), **settings)
    return name


def get(name):
    if name in MATERIALS:
        return MATERIALS[name]
    h = int(hashlib.md5(str(name).encode()).hexdigest()[:6], 16) / 0xFFFFFF       # unknown: a stable pale colour
    return dict(kind="plain", rgb=tuple(int(255 * c) for c in colorsys.hsv_to_rgb(h, 0.35, 0.75)), rough=0.6)


def base_rgb(name):
    return tuple(get(name)["rgb"])


def used(model):
    return {p.material: get(p.material) for p in model.parts}
