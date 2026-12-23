"""Runs INSIDE Blender (bpy + numpy only): builds a CAD-Anything bundle (scene.json + parts.npz) and renders it.

    blender -b --factory-startup -P blender_scene.py -- <scene.json> <out.png> [<out.blend>]

Called by cadanything.render_blender.render; not meant to be imported elsewhere.
"""
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

T0 = time.time()
args = sys.argv[sys.argv.index("--") + 1:]
SPEC = json.loads(Path(args[0]).read_text(encoding="utf-8"))
OUT = args[1]
BLEND = args[2] if len(args) > 2 else None
DATA = np.load(Path(args[0]).with_name("parts.npz"))


def log(*a):
    print("[cad-anything]", *a, flush=True)


def lin(c):
    f = lambda x: x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(c[0] / 255), f(c[1] / 255), f(c[2] / 255), 1.0)


# ---------------------------------------------------------------------------------------------- scene and render
def setup():
    bpy.ops.wm.read_homefile(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.render.engine = "CYCLES"
    s.render.resolution_x, s.render.resolution_y = SPEC["size"]
    s.render.resolution_percentage = 100
    c = s.cycles
    c.samples = SPEC["samples"]
    c.use_denoising = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 12, 6, 6, 10
    c.sample_clamp_indirect = 10
    s.render.film_transparent = bool(SPEC.get("transparent"))
    try:
        s.view_settings.view_transform = SPEC.get("view_transform", "AgX")
        look = SPEC.get("look")
        if look:
            for name in (look, f"AgX - {look}"):
                try:
                    s.view_settings.look = name
                    break
                except TypeError:
                    pass
    except TypeError:
        s.view_settings.view_transform = "Standard"
    s.view_settings.exposure = SPEC.get("exposure", 0.0)
    log("device", use_gpu())
    return s


def use_gpu():
    try:
        p = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        return "CPU"
    for kind in ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI"):
        try:
            p.compute_device_type = kind
        except TypeError:
            continue
        try:
            p.refresh_devices()
        except Exception:
            p.get_devices()
        devs = [d for d in p.devices if d.type == kind]
        if devs:
            for d in p.devices:
                d.use = d.type == kind
            bpy.context.scene.cycles.device = "GPU"
            return kind
    return "CPU"


# ---------------------------------------------------------------------------------------------- materials
def node(nt, kind, **inputs):
    """A shader node; keywords set its properties (operation, data_type) first, then its input sockets."""
    n = nt.nodes.new(kind)
    for k, v in inputs.items():
        if k in ("operation", "data_type", "blend_type", "interpolation"):
            setattr(n, k, v)
    for k, v in inputs.items():
        if k not in ("operation", "data_type", "blend_type", "interpolation"):
            n.inputs[k].default_value = v
    return n


def mix_rgb(nt, fac_socket, a, b):
    m = nt.nodes.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = "MIX"
    ins = [i for i in m.inputs if i.type == "RGBA"]
    nt.links.new(fac_socket, m.inputs[0])
    for sock, val in zip(ins, (a, b)):
        if isinstance(val, tuple):
            sock.default_value = val
        else:
            nt.links.new(val, sock)
    return next(o for o in m.outputs if o.type == "RGBA")


def tex_coords(nt, scale_xyz=(1, 1, 1), rot=(0, 0, 0)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale_xyz
    mp.inputs["Rotation"].default_value = rot
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def bump(nt, bsdf, height_socket, strength=0.2, distance=0.002):
    b = node(nt, "ShaderNodeBump", Strength=strength, Distance=distance)
    nt.links.new(height_socket, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])


IMAGES = {}


def make_material(name, M):
    kind, rgb = M.get("kind", "plain"), M.get("rgb", (180, 180, 180))
    rgb2 = M.get("rgb2", tuple(max(0, int(c * 0.75)) for c in rgb))
    rough = M.get("rough", 0.5)
    scale = 1000.0 / max(M.get("scale_mm", 100.0), 1e-3)          # repeats per metre
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    I = bsdf.inputs
    I["Base Color"].default_value = lin(rgb)
    I["Roughness"].default_value = rough
    if kind in ("metal", "brushed", "mirror"):
        I["Metallic"].default_value = 1.0
        if M.get("hammer"):
            vo = node(nt, "ShaderNodeTexVoronoi", Scale=1000.0 / M["hammer"]); nt.links.new(tex_coords(nt), vo.inputs["Vector"])
            bump(nt, bsdf, vo.outputs["Distance"], M.get("hammer_strength", 0.35), 0.003)
    if kind == "wood":
        v = tex_coords(nt, (scale * 0.15, scale, scale))
        w = node(nt, "ShaderNodeTexWave", Scale=M.get("ring_scale", 1.4), Distortion=M.get("distortion", 9.0), Detail=6.0)
        w.wave_type = "RINGS"; w.rings_direction = "X"
        nt.links.new(v, w.inputs["Vector"])
        fib = node(nt, "ShaderNodeTexNoise", Scale=60.0, Detail=6.0)
        v2 = tex_coords(nt, (scale * 0.05, scale * 4, scale * 4))
        nt.links.new(v2, fib.inputs["Vector"])
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = lin(rgb2); ramp.color_ramp.elements[1].color = lin(rgb)
        ramp.color_ramp.elements[0].position = M.get("ramp_lo", 0.15); ramp.color_ramp.elements[1].position = M.get("ramp_hi", 0.75)
        add = node(nt, "ShaderNodeMath"); add.operation = "MULTIPLY_ADD"
        nt.links.new(fib.outputs["Fac"], add.inputs[0]); add.inputs[1].default_value = 0.25
        nt.links.new(w.outputs["Fac"], add.inputs[2])
        nt.links.new(add.outputs[0], ramp.inputs["Fac"])
        col_out = ramp.outputs["Color"]
        if M.get("board_var"):                    # every part (board, plank, slat) its own shade
            oi = nt.nodes.new("ShaderNodeObjectInfo")
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            mr = node(nt, "ShaderNodeMapRange")
            mr.inputs["To Min"].default_value = 1 - M["board_var"]; mr.inputs["To Max"].default_value = 1 + M["board_var"]
            nt.links.new(oi.outputs["Random"], mr.inputs["Value"])
            nt.links.new(mr.outputs["Result"], hsv.inputs["Value"])
            nt.links.new(col_out, hsv.inputs["Color"])
            col_out = hsv.outputs["Color"]
        nt.links.new(col_out, I["Base Color"])
        bump(nt, bsdf, add.outputs[0], 0.08, 0.0006)
        I["Coat Weight"].default_value = M.get("coat", 0.15)
    elif kind in ("fabric", "velvet", "leather"):
        v = tex_coords(nt, (scale, scale, scale))
        n = node(nt, "ShaderNodeTexNoise", Scale=4.0, Detail=8.0, Roughness=0.6)
        nt.links.new(v, n.inputs["Vector"])
        var = M.get("var", 0.10 if kind == "velvet" else 0.05)
        col = mix_rgb(nt, n.outputs["Fac"], lin(tuple(min(255, c * (1 + var)) for c in rgb)), lin(tuple(c * (1 - var) for c in rgb)))
        nt.links.new(col, I["Base Color"])
        if kind == "velvet":
            I["Sheen Weight"].default_value = 1.0; I["Sheen Roughness"].default_value = 0.35; I["Roughness"].default_value = 0.92
            I["Sheen Tint"].default_value = lin(tuple(min(255, c * 1.25) for c in rgb))
            bump(nt, bsdf, n.outputs["Fac"], 0.05, 0.002)
        elif kind == "fabric":
            I["Sheen Weight"].default_value = 0.35; I["Roughness"].default_value = max(rough, 0.8)
            ch = node(nt, "ShaderNodeTexChecker", Scale=1.0)
            nt.links.new(tex_coords(nt, (scale, scale, scale)), ch.inputs["Vector"])
            bump(nt, bsdf, ch.outputs["Fac"], 0.12, 0.0005)
        else:
            vo = node(nt, "ShaderNodeTexVoronoi", Scale=scale * 0.8)
            nt.links.new(tex_coords(nt), vo.inputs["Vector"])
            bump(nt, bsdf, vo.outputs["Distance"], 0.15, 0.0004)
    elif kind == "rattan":                               # cane webbing: crossed and diagonal strands over a dark gap
        v = tex_coords(nt, (scale, scale, scale))
        bands = []
        for d in ("X", "Y", "Z"):
            w = node(nt, "ShaderNodeTexWave", Scale=1.0, Distortion=0.0, Detail=0.0)
            w.wave_type = "BANDS"; w.bands_direction = d; w.wave_profile = "SIN"
            nt.links.new(v, w.inputs["Vector"]); bands.append(w.outputs["Fac"])
        mx = node(nt, "ShaderNodeMath"); mx.operation = "MAXIMUM"
        nt.links.new(bands[0], mx.inputs[0]); nt.links.new(bands[2], mx.inputs[1])
        th = node(nt, "ShaderNodeMath"); th.operation = "GREATER_THAN"; th.inputs[1].default_value = 0.55
        nt.links.new(mx.outputs[0], th.inputs[0])
        col = mix_rgb(nt, th.outputs[0], lin(rgb2), lin(rgb))
        nt.links.new(col, I["Base Color"])
        bump(nt, bsdf, mx.outputs[0], 0.35, 0.0015)
    elif kind == "rug":
        pat = M.get("pattern", "speckle")
        v = tex_coords(nt, (scale, scale, scale))
        if pat == "speckle":
            ch = node(nt, "ShaderNodeTexChecker", Scale=1.0); nt.links.new(v, ch.inputs["Vector"])
            n = node(nt, "ShaderNodeTexNoise", Scale=2.5, Detail=4.0); nt.links.new(v, n.inputs["Vector"])
            mul = node(nt, "ShaderNodeMath"); mul.operation = "ADD"
            nt.links.new(ch.outputs["Fac"], mul.inputs[0]); nt.links.new(n.outputs["Fac"], mul.inputs[1])
            th = node(nt, "ShaderNodeMath"); th.operation = "GREATER_THAN"; th.inputs[1].default_value = M.get("threshold", 1.05)
            nt.links.new(mul.outputs[0], th.inputs[0]); fac = th.outputs[0]
        elif pat == "grid_dashes":                 # a dark dash in every cell of a grid, edges jittered by noise
            cx, cy = M.get("cell_x_mm", 22.0), M.get("cell_y_mm", 60.0)
            tc = nt.nodes.new("ShaderNodeTexCoord")
            nz = node(nt, "ShaderNodeTexNoise", Scale=M.get("jitter_scale", 18.0), Detail=3.0)
            nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
            jit = node(nt, "ShaderNodeVectorMath"); jit.operation = "SCALE"; jit.inputs["Scale"].default_value = M.get("jitter", 0.012)
            nt.links.new(nz.outputs["Color"], jit.inputs[0])
            pos = node(nt, "ShaderNodeVectorMath"); pos.operation = "ADD"
            nt.links.new(tc.outputs["Object"], pos.inputs[0]); nt.links.new(jit.outputs[0], pos.inputs[1])
            sc = node(nt, "ShaderNodeVectorMath"); sc.operation = "MULTIPLY"; sc.inputs[1].default_value = (1000.0 / cx, 1000.0 / cy, 1.0)
            nt.links.new(pos.outputs[0], sc.inputs[0])
            fr = node(nt, "ShaderNodeVectorMath"); fr.operation = "FRACTION"; nt.links.new(sc.outputs[0], fr.inputs[0])
            sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(fr.outputs[0], sep.inputs[0])
            def band(sock, lo, hi):
                g1 = node(nt, "ShaderNodeMath"); g1.operation = "GREATER_THAN"; g1.inputs[1].default_value = lo; nt.links.new(sock, g1.inputs[0])
                g2 = node(nt, "ShaderNodeMath"); g2.operation = "LESS_THAN"; g2.inputs[1].default_value = hi; nt.links.new(sock, g2.inputs[0])
                mu_ = node(nt, "ShaderNodeMath"); mu_.operation = "MULTIPLY"; nt.links.new(g1.outputs[0], mu_.inputs[0]); nt.links.new(g2.outputs[0], mu_.inputs[1])
                return mu_.outputs[0]
            dw, dl = M.get("dash_w", 0.5), M.get("dash_l", 0.65)
            bx_ = band(sep.outputs["X"], 0.5 - dw / 2, 0.5 + dw / 2); by_ = band(sep.outputs["Y"], 0.5 - dl / 2, 0.5 + dl / 2)
            mu = node(nt, "ShaderNodeMath"); mu.operation = "MULTIPLY"
            nt.links.new(bx_, mu.inputs[0]); nt.links.new(by_, mu.inputs[1]); fac = mu.outputs[0]
        elif pat == "dashes":                     # short dark dashes in columns, running along local y
            dl = 1000.0 / max(M.get("dash_mm", 45.0), 1.0)
            vd = tex_coords(nt, (scale, dl, dl))
            w = node(nt, "ShaderNodeTexWave", Scale=1.0, Distortion=1.5, Detail=2.0); w.wave_type = "BANDS"; w.bands_direction = "X"
            nt.links.new(tex_coords(nt, (scale, scale, scale)), w.inputs["Vector"])
            n = node(nt, "ShaderNodeTexNoise", Scale=1.0, Detail=1.0, Roughness=0.3); nt.links.new(vd, n.inputs["Vector"])
            a1 = node(nt, "ShaderNodeMath"); a1.operation = "GREATER_THAN"; a1.inputs[1].default_value = M.get("column", 0.55)
            nt.links.new(w.outputs["Fac"], a1.inputs[0])
            a2 = node(nt, "ShaderNodeMath"); a2.operation = "GREATER_THAN"; a2.inputs[1].default_value = M.get("threshold", 0.48)
            nt.links.new(n.outputs["Fac"], a2.inputs[0])
            mu = node(nt, "ShaderNodeMath"); mu.operation = "MULTIPLY"
            nt.links.new(a1.outputs[0], mu.inputs[0]); nt.links.new(a2.outputs[0], mu.inputs[1]); fac = mu.outputs[0]
        else:
            w = node(nt, "ShaderNodeTexWave", Scale=1.0, Distortion=0.4); w.wave_type = "BANDS"; w.bands_direction = "X"
            nt.links.new(v, w.inputs["Vector"]); fac = w.outputs["Fac"]
        col = mix_rgb(nt, fac, lin(rgb), lin(rgb2))
        nt.links.new(col, I["Base Color"])
        fib = node(nt, "ShaderNodeTexNoise", Scale=900.0, Detail=2.0); nt.links.new(tex_coords(nt), fib.inputs["Vector"])
        bump(nt, bsdf, fib.outputs["Fac"], 0.25, 0.002)
        I["Roughness"].default_value = 0.95; I["Sheen Weight"].default_value = 0.4
    elif kind in ("plaster", "concrete", "terrazzo"):
        v = tex_coords(nt, (scale, scale, scale))
        n = node(nt, "ShaderNodeTexNoise", Scale=3.0, Detail=10.0, Roughness=0.65); nt.links.new(v, n.inputs["Vector"])
        a = 0.03 if kind == "plaster" else 1.0
        if kind == "plaster":
            col = mix_rgb(nt, n.outputs["Fac"], lin(tuple(min(255, c * (1 + a)) for c in rgb)), lin(tuple(c * (1 - a) for c in rgb)))
        else:
            col = mix_rgb(nt, n.outputs["Fac"], lin(rgb), lin(rgb2))
        if kind == "terrazzo":
            vo = node(nt, "ShaderNodeTexVoronoi", Scale=1000.0 / M.get("chip_mm", 160.0)); vo.feature = "F1"
            vin = tex_coords(nt)
            nd = node(nt, "ShaderNodeTexNoise", Scale=6.0, Detail=4.0); nt.links.new(vin, nd.inputs["Vector"])
            mixv = node(nt, "ShaderNodeVectorMath"); mixv.operation = "ADD"
            sc = node(nt, "ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs["Scale"].default_value = M.get("warp", 0.06)
            nt.links.new(nd.outputs["Color"], sc.inputs[0]); nt.links.new(vin, mixv.inputs[0]); nt.links.new(sc.outputs[0], mixv.inputs[1])
            nt.links.new(mixv.outputs[0], vo.inputs["Vector"])
            th = node(nt, "ShaderNodeMath"); th.operation = "GREATER_THAN"; th.inputs[1].default_value = M.get("chip_share", 0.82)
            nt.links.new(vo.outputs["Color"], th.inputs[0]) if False else None
            sep = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], sep.inputs[0])
            nt.links.new(sep.outputs[0], th.inputs[0])
            if M.get("chip_metal"):
                mm = node(nt, "ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = 0.9
                nt.links.new(th.outputs[0], mm.inputs[0]); nt.links.new(mm.outputs[0], I["Metallic"])
            col = mix_rgb(nt, th.outputs[0], col, lin(M.get("chip", (200, 160, 90))))
        nt.links.new(col, I["Base Color"])
        fine = node(nt, "ShaderNodeTexNoise", Scale=400.0, Detail=4.0); nt.links.new(tex_coords(nt), fine.inputs["Vector"])
        bump(nt, bsdf, fine.outputs["Fac"], 0.06 if kind == "plaster" else 0.18, 0.001)
    elif kind == "leaf":
        v = tex_coords(nt, (8, 8, 8))
        n = node(nt, "ShaderNodeTexNoise", Scale=3.0, Detail=3.0); nt.links.new(v, n.inputs["Vector"])
        nt.links.new(mix_rgb(nt, n.outputs["Fac"], lin(rgb), lin(rgb2)), I["Base Color"])
        I["Subsurface Weight"].default_value = 0.15; I["Coat Weight"].default_value = 0.2
        I["Roughness"].default_value = rough
    elif kind == "brushed":
        n = node(nt, "ShaderNodeTexNoise", Scale=1.0, Detail=12.0)
        nt.links.new(tex_coords(nt, (2, 600, 600)), n.inputs["Vector"])
        bump(nt, bsdf, n.outputs["Fac"], 0.05, 0.0003)
    elif kind in ("glass", "frosted"):
        I["Transmission Weight"].default_value = 1.0; I["IOR"].default_value = 1.47
        I["Roughness"].default_value = 0.0 if kind == "glass" else rough
    elif kind == "ceramic":
        I["Coat Weight"].default_value = 0.6; I["Coat Roughness"].default_value = 0.05
    elif kind == "emit":
        I["Emission Color"].default_value = lin(rgb); I["Emission Strength"].default_value = M.get("strength", 5.0)
    elif kind == "screen":
        I["Coat Weight"].default_value = 0.8; I["Coat Roughness"].default_value = 0.03
        if M.get("strength"):
            I["Emission Color"].default_value = lin(M.get("glow", (40, 60, 90))); I["Emission Strength"].default_value = M["strength"]
    elif kind == "plastic":
        I["Specular IOR Level"].default_value = 0.5
    elif kind == "projected":                            # colour from the photo through the part's UVs
        img = IMAGES.get(M["image"])
        if img is None:
            img = IMAGES[M["image"]] = bpy.data.images.load(M["image"])
        tx = node(nt, "ShaderNodeTexImage"); tx.image = img; tx.extension = "EXTEND"; tx.interpolation = "Cubic"
        uvn = node(nt, "ShaderNodeUVMap")
        nt.links.new(uvn.outputs["UV"], tx.inputs["Vector"])
        # the photo saw only faces turned toward its camera: elsewhere (sides, backs) use the sampled colour
        geo = node(nt, "ShaderNodeNewGeometry")
        cpos = node(nt, "ShaderNodeCombineXYZ", X=M["camera"]["pos"][0] / 1000, Y=M["camera"]["pos"][1] / 1000,
                    Z=M["camera"]["pos"][2] / 1000)
        to_cam = node(nt, "ShaderNodeVectorMath", operation="SUBTRACT")
        nt.links.new(cpos.outputs["Vector"], to_cam.inputs[0]); nt.links.new(geo.outputs["Position"], to_cam.inputs[1])
        nrm = node(nt, "ShaderNodeVectorMath", operation="NORMALIZE"); nt.links.new(to_cam.outputs["Vector"], nrm.inputs[0])
        dot = node(nt, "ShaderNodeVectorMath", operation="DOT_PRODUCT")
        nt.links.new(nrm.outputs["Vector"], dot.inputs[0]); nt.links.new(geo.outputs["True Normal"], dot.inputs[1])
        ramp = node(nt, "ShaderNodeMapRange", **{"From Min": 0.30, "From Max": 0.60})
        nt.links.new(dot.outputs["Value"], ramp.inputs["Value"])
        mix = node(nt, "ShaderNodeMix", data_type="RGBA")
        mix.inputs[6].default_value = lin(rgb)
        nt.links.new(ramp.outputs["Result"], mix.inputs["Factor"])
        nt.links.new(tx.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], I["Base Color"])
        I["Specular IOR Level"].default_value = M.get("spec", 0.35)
        I["Metallic"].default_value = M.get("metallic", 0.0)
    if M.get("alpha") is not None:
        I["Alpha"].default_value = M["alpha"]
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


# ---------------------------------------------------------------------------------------------- geometry
def build_parts(clay=False):
    mats = {}
    clay_mat = make_material("clay", {"kind": "plain", "rgb": (226, 224, 220), "rough": 0.7}) if clay else None
    for name, M in SPEC["materials"].items():
        mats[name] = clay_mat or make_material(name, M)
    col = bpy.data.collections.new(SPEC["name"][:60]); bpy.context.scene.collection.children.link(col)
    n_tris = 0
    for p in SPEC["parts"]:
        V = DATA[f"v{p['i']}"].astype(np.float64); F = DATA[f"f{p['i']}"]
        me = bpy.data.meshes.new(p["label"][:60])
        me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
        me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
        me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, 3))
        me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
        me.update(calc_edges=True); me.validate(clean_customdata=False)
        if f"n{p['i']}" in DATA.files:                 # shade with the CAD surface's own normals
            try:
                me.normals_split_custom_set_from_vertices([tuple(n) for n in DATA[f"n{p['i']}"].astype(float)])
            except Exception as e:
                log("custom normals not set:", e)
        if f"uv{p['i']}" in DATA.files:
            UV = DATA[f"uv{p['i']}"]
            vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
            me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV[vi].ravel())
        ob = bpy.data.objects.new(p["label"][:60], me)
        ob.matrix_world = Matrix(p["matrix"])
        ob.data.materials.append(mats[p["material"]])
        col.objects.link(ob)
        n_tris += len(F)
    log(f"{len(SPEC['parts'])} parts, {n_tris} triangles, {len(mats)} materials")


def bbox():
    lo, hi = (np.array(v) / 1000.0 for v in SPEC["bbox_mm"])
    return lo, hi


def aim(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera():
    c = SPEC["camera"]
    cd = bpy.data.cameras.new("Camera"); ob = bpy.data.objects.new("Camera", cd)
    bpy.context.scene.collection.objects.link(ob); bpy.context.scene.camera = ob
    cd.clip_start, cd.clip_end = 0.01, 500
    lo, hi = bbox()
    if c["kind"] == "photo":
        cd.sensor_fit = "HORIZONTAL"; cd.angle = math.radians(c["fov_x_deg"])
        cd.shift_x, cd.shift_y = c.get("shift", [0, 0])
        M = Matrix(c["matrix"]).to_4x4(); M.translation = Vector(np.array(c["location_mm"]) / 1000.0)
        ob.matrix_world = M
    else:
        cd.lens = c.get("lens", 60); cd.sensor_width = 36
        tgt = np.array(c["target_mm"]) / 1000.0 if c.get("target_mm") else (lo + hi) / 2
        r = np.linalg.norm(hi - lo) / 2
        W, H = SPEC["size"]
        fov = 2 * math.atan(18 / cd.lens) if W >= H else 2 * math.atan(18 * W / H / cd.lens)
        dist = r / math.sin(fov / 2) * c.get("margin", 1.08)
        a, e = math.radians(c["az"]), math.radians(c["el"])
        if c.get("location_mm"):                       # an explicit viewpoint (inside a room, say)
            ob.location = Vector(np.array(c["location_mm"]) / 1000.0)
        else:
            ob.location = Vector(tgt + dist * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)]))
        aim(ob, tgt)
    if SPEC.get("dof"):
        cd.dof.use_dof = True; cd.dof.focus_distance = SPEC["dof"]["focus_m"]; cd.dof.aperture_fstop = SPEC["dof"].get("fstop", 4.0)
    return ob


def lights():
    lo, hi = bbox(); ctr = (lo + hi) / 2; size = np.linalg.norm(hi - lo)
    L = SPEC["lights"]
    if SPEC.get("studio"):                               # key, fill, rim + a seamless backdrop
        L = L + [
            {"kind": "area", "location_mm": list((ctr + size * np.array([-0.9, -1.2, 1.3])) * 1000), "energy": 110 * size ** 2,
             "size_mm": 1000 * size * 0.9, "rgb": (255, 246, 236), "target_mm": list(ctr * 1000), "shape": "DISK", "size_y_mm": None},
            {"kind": "area", "location_mm": list((ctr + size * np.array([1.3, -0.6, 0.7])) * 1000), "energy": 35 * size ** 2,
             "size_mm": 1000 * size * 1.2, "rgb": (236, 242, 255), "target_mm": list(ctr * 1000), "shape": "DISK", "size_y_mm": None},
            {"kind": "area", "location_mm": list((ctr + size * np.array([0.6, 1.4, 1.1])) * 1000), "energy": 70 * size ** 2,
             "size_mm": 1000 * size * 0.6, "rgb": (255, 255, 255), "target_mm": list(ctr * 1000), "shape": "DISK", "size_y_mm": None}]
        floor = bpy.data.meshes.new("backdrop")
        R = size * 6; z = lo[2]
        vs, fs = [], []
        prof = [(-R, 0)] + [(R * 0.35 + R * 0.25 * math.sin(t), R * 0.25 * (1 - math.cos(t))) for t in np.linspace(0, math.pi / 2, 12)]
        for j, (y, h) in enumerate(prof):
            vs += [(ctr[0] - R, ctr[1] + y, z + h), (ctr[0] + R, ctr[1] + y, z + h)]
        for j in range(len(prof) - 1):
            fs.append((2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2))
        floor.from_pydata(vs, [], fs); floor.update()
        ob = bpy.data.objects.new("backdrop", floor); bpy.context.scene.collection.objects.link(ob)
        m = make_material("backdrop", {"kind": "plain", "rgb": SPEC.get("backdrop_rgb", (236, 236, 234)), "rough": 0.85})
        ob.data.materials.append(m)
        for poly in floor.polygons:
            poly.use_smooth = True
    for i, l in enumerate(L):
        kind = l["kind"].upper()
        ld = bpy.data.lights.new(f"light {i}", kind)
        ld.energy = l["energy"]; ld.color = lin(l["rgb"])[:3]
        if kind == "AREA":
            ld.shape = l.get("shape") or "RECTANGLE"; ld.size = l["size_mm"] / 1000.0
            if l.get("size_y_mm"):
                ld.size_y = l["size_y_mm"] / 1000.0
        elif kind in ("POINT", "SPOT"):
            ld.shadow_soft_size = l["size_mm"] / 2000.0
            if kind == "SPOT":
                ld.spot_size = math.radians(l.get("spot_deg", 60))
        elif kind == "SUN":
            ld.angle = math.radians(l["size_mm"])
        ob = bpy.data.objects.new(f"light {i}", ld); bpy.context.scene.collection.objects.link(ob)
        ob.location = Vector(np.array(l["location_mm"]) / 1000.0)
        if l.get("target_mm") is not None and kind != "POINT":
            aim(ob, np.array(l["target_mm"]) / 1000.0)


def world():
    w = bpy.data.worlds.new("World"); bpy.context.scene.world = w; w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    spec = SPEC.get("world")
    if isinstance(spec, dict) and spec.get("kind") == "sky":
        sky = w.node_tree.nodes.new("ShaderNodeTexSky")
        for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "PREETHAM"):
            try:
                sky.sky_type = t
                break
            except TypeError:
                continue
        for k, v in (("sun_elevation", math.radians(spec.get("sun_elevation_deg", 35))),
                     ("sun_rotation", math.radians(spec.get("sun_rotation_deg", 0))), ("air_density", spec.get("air", 1.0))):
            try:
                setattr(sky, k, v)
            except Exception:
                pass
        w.node_tree.links.new(sky.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = spec.get("strength", 0.3)
    else:
        r, g, b, s = spec if spec else ((0.9, 0.9, 0.92, 0.12) if SPEC.get("studio") else (0.8, 0.8, 0.82, 0.25))
        bg.inputs["Color"].default_value = (r, g, b, 1); bg.inputs["Strength"].default_value = s


def ground():
    f = SPEC.get("floor")
    if not f:
        return
    me = bpy.data.meshes.new("ground"); R = f.get("size_mm", 60000) / 1000.0; z = f.get("z_mm", 0) / 1000.0
    cx, cy = f.get("centre_mm", (0, 0))
    cx, cy = cx / 1000.0, cy / 1000.0
    me.from_pydata([(cx - R, cy - R, z), (cx + R, cy - R, z), (cx + R, cy + R, z), (cx - R, cy + R, z)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("ground", me); bpy.context.scene.collection.objects.link(ob)
    ob.data.materials.append(make_material("ground", SPEC["materials"].get(f.get("material"), {"kind": "concrete", "rgb": (120, 120, 118)})))


def animate(cam_ob):
    """Keyframes from SPEC["animation"]: each tracked part at T(frame) @ its built matrix; the camera along its path."""
    A = SPEC["animation"]
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, A["frames"]
    sc.render.fps = A["fps"]
    tracks = {k: DATA[v] for k, v in A["tracks"].items()}
    by_label = {ob.name: ob for ob in bpy.data.objects}
    n = 0
    for p in SPEC["parts"]:
        k = p.get("track")
        if not k:
            continue
        ob = by_label.get(p["label"][:60])
        if ob is None:
            continue
        ob.rotation_mode = "QUATERNION"
        M0 = Matrix(p["matrix"])
        T = tracks[k]
        for f in range(A["frames"]):
            ob.matrix_world = Matrix(T[min(f, len(T) - 1)].tolist()) @ M0
            ob.keyframe_insert("location", frame=f + 1)
            ob.keyframe_insert("rotation_quaternion", frame=f + 1)
        n += 1
    if A.get("camera"):
        cam_ob.rotation_mode = "QUATERNION"
        for f, c in enumerate(A["camera"]):
            cam_ob.location = Vector(np.array(c["location_mm"]) / 1000.0)
            cam_ob.rotation_quaternion = (Vector(np.array(c["target_mm"]) / 1000.0) - cam_ob.location).to_track_quat("-Z", "Y")
            cam_ob.data.lens = c.get("lens", cam_ob.data.lens)
            cam_ob.keyframe_insert("location", frame=f + 1)
            cam_ob.keyframe_insert("rotation_quaternion", frame=f + 1)
            cam_ob.data.keyframe_insert("lens", frame=f + 1)
    # every frame has its own key, so frames show exactly the given poses whatever the interpolation (Blender 4.4+
    # keeps f-curves inside layered actions; nothing to change here)
    log(f"animation: {A['frames']} frames at {A['fps']} fps, {n} moving parts")


s = setup()
build_parts(SPEC.get("clay"))
cam_ob = camera(); lights(); world(); ground()
if SPEC.get("animation"):
    animate(cam_ob)
    log(f"scene built in {time.time() - T0:.1f} s; rendering {SPEC['animation']['frames']} frames of "
        f"{SPEC['size'][0]}x{SPEC['size'][1]}, {SPEC['samples']} samples")
    s.render.filepath = OUT
    s.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(animation=True)
    log(f"rendered the animation in {time.time() - T0:.1f} s")
else:
    log(f"scene built in {time.time() - T0:.1f} s; rendering {SPEC['size'][0]}x{SPEC['size'][1]}, {SPEC['samples']} samples")
    s.render.filepath = OUT
    s.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    log(f"rendered {OUT} in {time.time() - T0:.1f} s")
if BLEND:
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    log("saved", BLEND)
