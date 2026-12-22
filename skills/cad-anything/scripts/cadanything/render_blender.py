"""Photo-real renders through Blender's Python API (Cycles, GPU when there is one), from the same model.

    from cadanything.render_blender import render, Light
    render(model, "out/hero.png", camera="iso", size=(1600, 1200))                     # studio look, auto framing
    render(model, "out/match.png", camera=cam, lights=[Light.area((0, -2000, 2600), 2.0, 900)],
           world=(0.9, 0.9, 0.92, 0.6))                                                  # the photo's view

The model is written as arrays (one bundle, .npz + .json) and Blender builds it with `scripts/blender_scene.py`;
nothing of the person's Blender setup is used (--factory-startup). Blender is found on PATH, in BLENDER, or in the
usual install folders. Each part is stored in its own frame along its longest axis, so wood grain and weaves follow
boards, legs and panels. Units: model mm, Blender metres.
"""
from __future__ import annotations

import glob
import json
import math
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .camera import Camera
from .materials import used, get
from .mesh import triangles

SCRIPT = Path(__file__).resolve().parent / "blender_scene.py"


def find_blender():
    for c in (os.environ.get("BLENDER"), shutil.which("blender")):
        if c and Path(c).exists():
            return c
    pats = [r"C:\Program Files\Blender Foundation\Blender*\blender.exe", "/Applications/Blender.app/Contents/MacOS/Blender",
            "/usr/bin/blender", "/snap/bin/blender", os.path.expanduser("~/blender*/blender")]
    for p in pats:
        hits = sorted(glob.glob(p))
        if hits:
            return hits[-1]
    return None


@dataclass
class Light:
    kind: str                       # "area" | "point" | "sun" | "spot"
    location_mm: tuple = (0, 0, 3000)
    energy: float = 500.0           # W (sun: W/m^2, i.e. strength)
    size_mm: float = 1000.0
    rgb: tuple = (255, 248, 238)
    target_mm: tuple | None = None   # aim point (area, spot, sun)
    shape: str = "RECTANGLE"
    size_y_mm: float | None = None
    spot_deg: float = 60.0

    @staticmethod
    def area(location_mm, size_mm=1000.0, energy=500.0, target_mm=None, rgb=(255, 248, 238), size_y_mm=None):
        return Light("area", tuple(location_mm), energy, size_mm, tuple(rgb), target_mm, size_y_mm=size_y_mm)

    @staticmethod
    def point(location_mm, energy=60.0, size_mm=60.0, rgb=(255, 214, 170)):
        return Light("point", tuple(location_mm), energy, size_mm, tuple(rgb))

    @staticmethod
    def sun(direction_from_deg=(35, -40), strength=4.0, rgb=(255, 244, 228), angle_deg=1.0):
        el, az = (math.radians(a) for a in direction_from_deg)
        d = (math.cos(el) * math.sin(az), math.cos(el) * math.cos(az), math.sin(el))
        return Light("sun", tuple(1e4 * x for x in d), strength, angle_deg, tuple(rgb), (0, 0, 0))


def _frame(V):
    """Local axes for a part: z up stays up unless the part is tall; x = its longest extent."""
    P = V - V.mean(0)
    xy = P[:, :2]
    if len(xy) > 2 and np.ptp(xy, 0).max() > 1e-6:
        w, vec = np.linalg.eigh(np.cov(xy.T) + 1e-9 * np.eye(2))
        a = vec[:, np.argmax(w)]
    else:
        a = np.array([1.0, 0.0])
    ax = np.array([a[0], a[1], 0.0]); ay = np.array([-a[1], a[0], 0.0]); az = np.array([0.0, 0.0, 1.0])
    ext = [np.ptp(P @ v) for v in (ax, ay, az)]
    order = np.argsort(ext)[::-1]
    axes = [np.array(v) for v in (ax, ay, az)]
    X = axes[order[0]]; Y = axes[order[1]]
    Z = np.cross(X, Y)
    return np.stack([X, Y, Z], 1)               # columns = local axes in the world


def write_bundle(model, folder, camera=None, lights=None, world=None, size=(1600, 1200), samples=160, studio=None,
                 transparent=False, floor=None, view_transform="AgX", exposure=0.0, tol=0.3, ang=0.25, clay=False,
                 look="Medium High Contrast", dof=None):
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    arrays, parts = {}, []
    for i, p in enumerate(model.parts):
        V, F = triangles(p.shape, tol, ang)
        if not len(F):
            continue
        c = V.mean(0)
        R = _frame(V)
        L = (V - c) @ R                            # local coordinates (mm)
        arrays[f"v{i}"] = (L / 1000.0).astype(np.float32)
        arrays[f"f{i}"] = F.astype(np.int32)
        M = np.eye(4); M[:3, :3] = R; M[:3, 3] = c / 1000.0
        mat = get(p.material)
        if mat.get("kind") == "projected":                # UVs: where the photo's camera saw each vertex
            pc = mat["camera"]
            Cc = (V - np.asarray(pc["pos"])) @ np.asarray(pc["R"]).T
            z = np.maximum(Cc[:, 2], 1e-6)
            u = (pc["cx"] + pc["f"] * Cc[:, 0] / z) / pc["w"]
            v = 1.0 - (pc["cy"] + pc["f"] * Cc[:, 1] / z) / pc["h"]
            arrays[f"uv{i}"] = np.stack([u, v], 1).astype(np.float32)
        parts.append({"i": i, "label": p.label, "material": p.material, "matrix": M.tolist()})
    np.savez_compressed(folder / "parts.npz", **arrays)
    P = np.concatenate([arrays[k] for k in arrays if k.startswith("v")]) if arrays else np.zeros((1, 3))
    lo, hi = model.bbox()
    cam = camera
    if isinstance(camera, Camera):
        cam = {"kind": "photo", **camera.blender()}
        size = tuple(camera.blender()["resolution"])
    elif camera in (None, "iso") or isinstance(camera, dict):
        o = camera if isinstance(camera, dict) else {}
        cam = {"kind": "auto", "az": o.get("az", -50), "el": o.get("el", 22), "lens": o.get("lens", 60),
               "margin": o.get("margin", 1.08), "target_mm": o.get("target_mm"), "location_mm": o.get("location_mm")}
    spec = {"name": model.name, "parts": parts, "materials": used(model), "camera": cam,
            "lights": [l.__dict__ for l in (lights or [])], "world": world, "size": list(size), "samples": samples,
            "studio": (lights is None) if studio is None else studio, "transparent": transparent,
            "floor": floor, "bbox_mm": [list(lo), list(hi)], "view_transform": view_transform, "look": look,
            "exposure": exposure, "clay": clay, "dof": dof}
    (folder / "scene.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")
    return folder


def render(model, out, camera="iso", lights=None, world=None, size=(1600, 1200), samples=160, studio=None,
           transparent=False, floor=None, view_transform="AgX", exposure=0.0, keep=None, blend=None, timeout=3600,
           clay=False, look="Medium High Contrast", dof=None, log=print):
    """Render the model to `out` (PNG). camera: "iso", {"az", "el", "lens", "target_mm"} or a Camera (photo view;
    the image size is the camera's). Returns the output path, or None when Blender is not installed (the caller
    can fall back to render_fast)."""
    exe = find_blender()
    if not exe:
        log("Blender not found: set BLENDER to its executable, or use render_fast for a quick image")
        return None
    folder = Path(keep) if keep else Path(tempfile.mkdtemp(prefix="cadany_blend_"))
    write_bundle(model, folder, camera, lights, world, size, samples, studio, transparent, floor, view_transform,
                 exposure, clay=clay, look=look, dof=dof)
    out = Path(out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [exe, "-b", "--factory-startup", "-noaudio", "-P", str(SCRIPT), "--", str(folder / "scene.json"), str(out)]
    if blend:
        cmd.append(str(Path(blend).resolve()))
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    tail = [l for l in r.stdout.splitlines() if l.startswith("[cad-anything]")]
    for l in tail:
        log(l)
    if r.returncode != 0 or not out.exists():
        raise RuntimeError("Blender failed:\n" + "\n".join((r.stdout + r.stderr).splitlines()[-25:]))
    if not keep:
        shutil.rmtree(folder, ignore_errors=True)
    return out
