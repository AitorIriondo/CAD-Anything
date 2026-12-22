"""Tessellation and export: CadQuery solids -> triangles (per face, so edges stay sharp) -> STEP, GLB, STL, OBJ, PLY.

    from cadanything.mesh import triangles, export
    V, F = triangles(shape)                       # mm, numpy (n, 3) and (m, 3)
    export(model, "out/room.step")                # B-rep with names and colours (the CAD file)
    export(model, "out/room.glb")                 # metres, one mesh per part with its base colour

Tolerances are in mm: linear 0.4 and angular 0.3 rad keep curves smooth with modest triangle counts. Meshes are
cached on the shape object, so a renderer and an exporter tessellate once.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from .materials import base_rgb


def triangles(shape, tol=0.4, ang=0.3):
    key = (round(tol, 4), round(ang, 4))
    cache = getattr(shape, "_cad_any_tris", None)
    if cache and key in cache:
        return cache[key]
    V, F = [], []
    for face in shape.Faces():
        try:
            verts, tris = face.tessellate(tol, ang)
        except Exception:
            continue
        base = len(V)
        V += [(v.x, v.y, v.z) for v in verts]
        F += [(a + base, b + base, c + base) for a, b, c in tris]
    out = (np.array(V, float).reshape(-1, 3), np.array(F, int).reshape(-1, 3))
    try:
        if cache is None:
            shape._cad_any_tris = cache = {}
        cache[key] = out
    except AttributeError:
        pass
    return out


def model_triangles(model, tol=0.4, ang=0.3):
    """[(label, material, (n, 3, 3) triangles in mm)] for every part."""
    out = []
    for p in model.parts:
        V, F = triangles(p.shape, tol, ang)
        if len(F):
            out.append((p.label, p.material, V[F]))
    return out


def export(model, path, tol=0.4, ang=0.3):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower()
    if ext in (".step", ".stp"):
        import cadquery as cq
        asm = cq.Assembly(name=_safe(model.name))
        for i, p in enumerate(model.parts):
            r, g, b = base_rgb(p.material)
            asm.add(p.shape, name=f"{i:04d} {_safe(p.label)}", color=cq.Color(r / 255, g / 255, b / 255))
        asm.save(str(path), exportType="STEP")
        return path
    import trimesh
    meshes = []
    for p in model.parts:
        V, F = triangles(p.shape, tol, ang)
        if not len(F):
            continue
        m = trimesh.Trimesh(V / 1000.0, F, process=False)
        m.visual.face_colors = np.array(list(base_rgb(p.material)) + [255], np.uint8)
        m.metadata["name"] = p.label
        meshes.append((p.label, m))
    if ext == ".glb" or ext == ".gltf":
        scene = trimesh.Scene()
        for lb, m in meshes:
            scene.add_geometry(m, node_name=_safe(lb), geom_name=_safe(lb))
        scene.export(str(path))
    else:
        trimesh.util.concatenate([m for _, m in meshes]).export(str(path))
    return path


def _safe(s):
    return "".join(c if c.isalnum() or c in " -_.|()" else "_" for c in s)[:120]
