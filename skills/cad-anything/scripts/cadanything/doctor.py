"""Check the environment for CAD-Anything: what is installed, what is optional, and the one-line fix for what is missing.

    python -m cadanything.doctor            # or: cadanything-doctor
    python -m cadanything.doctor --quick    # skip the slower probes (Blender's GPU list)

Required: Python 3.11 or 3.12, cadquery (with a working OpenCascade kernel), numpy, scipy, trimesh, opencv, matplotlib, pillow.
Optional: Blender 4.2+ (photo-real renders and videos), imageio-ffmpeg (videos), pycolmap (structure from motion
for video sources), SAM 3 (object outlines from text prompts; its own environment), an NVIDIA GPU.
Exit code 1 when a required item fails. No network calls.
"""
from __future__ import annotations

import argparse
import importlib
import os
import platform
import shutil
import subprocess
import sys
import time

OK, MISSING, OPTIONAL, WARN = "OK", "MISSING", "not installed", "WARN"

REQUIRED = [  # (import name, pip name, minimum version)
    ("cadquery", "cadquery", "2.4"),
    ("numpy", "numpy", "1.24"),
    ("scipy", "scipy", "1.10"),
    ("trimesh", "trimesh", "4"),
    ("cv2", "opencv-python-headless", "4.8"),
    ("matplotlib", "matplotlib", "3.7"),
    ("PIL", "pillow", "10"),
]


def _ver_tuple(v):
    out = []
    for p in str(v).split("."):
        num = "".join(ch for ch in p if ch.isdigit())
        if not num:
            break
        out.append(int(num))
    return tuple(out)


def _version(mod):
    for attr in ("__version__", "VERSION", "version"):
        v = getattr(mod, attr, None)
        if isinstance(v, str):
            return v
    try:
        from importlib.metadata import version
        return version(mod.__name__)
    except Exception:
        return "?"


def check_python():
    v = platform.python_version()
    if sys.version_info < (3, 11):
        return ("Python", MISSING, v, "install Python 3.11 or 3.12")
    if sys.version_info >= (3, 13):
        return ("Python", WARN, v, "not tested: CI tests 3.11 and 3.12")
    return ("Python", OK, v, "")


def check_required():
    rows = []
    for imp, pip, minimum in REQUIRED:
        try:
            mod = importlib.import_module(imp)
        except Exception as e:                                   # noqa: BLE001
            rows.append((pip, MISSING, f"import failed: {type(e).__name__}", f"pip install \"{pip}>={minimum}\""))
            continue
        v = _version(mod)
        if _ver_tuple(v) and _ver_tuple(v) < _ver_tuple(minimum):
            rows.append((pip, MISSING, f"{v} < {minimum}", f"pip install -U \"{pip}>={minimum}\""))
        else:
            rows.append((pip, OK, v, ""))
    return rows


def check_kernel():
    """Make a filleted box, cut a hole, tessellate it: proves OpenCascade works, not only that it imports."""
    try:
        import cadquery as cq
        t = time.time()
        s = cq.Workplane("XY").box(40, 30, 20).edges("|Z").fillet(3).faces(">Z").workplane().hole(8).val()
        verts, tris = s.tessellate(0.2, 0.3)
        ok = s.isValid() and len(tris) > 20
        return ("CAD kernel (OpenCascade)", OK if ok else MISSING, f"box + fillet + hole + mesh in {time.time() - t:.2f} s",
                "" if ok else "reinstall cadquery: pip install --force-reinstall cadquery")
    except Exception as e:                                       # noqa: BLE001
        return ("CAD kernel (OpenCascade)", MISSING, f"{type(e).__name__}: {e}"[:70], "pip install --force-reinstall cadquery")


def check_package():
    try:
        import cadanything
        from cadanything.knownsize import Catalogue
        n = len(Catalogue.default().items)
        return ("cadanything + known sizes", OK if n > 0 else MISSING, f"{n} known sizes in the catalogue",
                "" if n else "reinstall: pip install -e . (data/known_sizes.json missing)")
    except Exception as e:                                       # noqa: BLE001
        return ("cadanything + known sizes", MISSING, f"{type(e).__name__}: {e}"[:70], "pip install -e .  (from the repository root)")


def check_blender(quick=False):
    rows = []
    try:
        from cadanything.render_blender import find_blender
        exe = find_blender()
    except Exception:
        exe = None
    if not exe:
        rows.append(("Blender (renders)", OPTIONAL, "not found", "install Blender 4.2+ or set BLENDER=<path to blender>"))
        return rows
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60)
        line = next((l for l in r.stdout.splitlines() if l.strip().startswith("Blender")), "Blender ?").strip()
    except Exception as e:                                       # noqa: BLE001
        line = f"version unknown ({type(e).__name__})"
    ver = _ver_tuple(line.replace("Blender", "").strip())
    good = bool(ver) and ver >= (4, 2)
    rows.append(("Blender (renders)", OK if good else WARN, f"{line} at {exe}",
                 "" if good else "Blender 4.2 or newer is recommended"))
    if quick:
        return rows
    expr = ("import bpy\n"
            "p = bpy.context.preferences.addons['cycles'].preferences\n"
            "found = []\n"
            "for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):\n"
            "    try:\n"
            "        p.compute_device_type = t; p.get_devices()\n"
            "        found += [t + ':' + d.name for d in p.devices if d.type == t]\n"
            "    except Exception:\n"
            "        pass\n"
            "print('CADANY_DEVICES', '|'.join(found))\n")
    try:
        r = subprocess.run([exe, "-b", "--factory-startup", "-noaudio", "--python-expr", expr], capture_output=True,
                           text=True, timeout=120)
        line = next((l for l in r.stdout.splitlines() if l.startswith("CADANY_DEVICES")), "")
        devs = [d for d in line.replace("CADANY_DEVICES", "").strip().split("|") if d]
        if devs:
            by_name = {}
            for d in devs:
                kind, _, name = d.partition(":")
                by_name.setdefault(name, []).append(kind)
            txt = "; ".join(f"{n} ({'/'.join(sorted(set(k)))})" for n, k in by_name.items())
            rows.append(("Blender GPU (Cycles)", OK, txt[:90], ""))
        else:
            rows.append(("Blender GPU (Cycles)", WARN, "no GPU device: renders run on the CPU", "slower, but works"))
    except Exception as e:                                       # noqa: BLE001
        rows.append(("Blender GPU (Cycles)", WARN, f"probe failed: {type(e).__name__}", "renders still work on the CPU"))
    return rows


def check_optional_modules():
    rows = []
    for imp, pip, use, extra in (("imageio_ffmpeg", "imageio-ffmpeg", "videos (render_animation, frames)", "render"),
                                 ("pycolmap", "pycolmap", "video sources (structure from motion)", "video"),
                                 ("pypdfium2", "pypdfium2", "PDF sources (examples/from-drawing)", "pdf")):
        try:
            mod = importlib.import_module(imp)
            info = ""
            if imp == "imageio_ffmpeg":
                try:
                    exe = mod.get_ffmpeg_exe()
                    info = f", ffmpeg {os.path.basename(exe)}"
                except Exception:
                    info = ", no ffmpeg binary"
            rows.append((f"{pip} ({use})", OK, f"{_version(mod)}{info}", ""))
        except Exception:
            rows.append((f"{pip} ({use})", OPTIONAL, "", f"pip install \"cad-anything[{extra}]\"  (or: pip install {pip})"))
    return rows


def check_sam3(repo=None, checkpoint=None):
    repo = repo or os.environ.get("SAM3_REPO")
    ckpt = checkpoint or os.environ.get("SAM3_CHECKPOINT")
    if not repo and not ckpt:
        return ("SAM 3 (outlines from text)", OPTIONAL, "SAM3_REPO / SAM3_CHECKPOINT not set",
                "optional: see scripts/segment_sam3.py (its own environment with PyTorch and a GPU)")
    parts = []
    ok = True
    if repo:
        has = os.path.isdir(os.path.join(repo, "sam3"))
        parts.append(f"repo {'found' if has else 'NOT found'}")
        ok &= has
    if ckpt:
        has = os.path.isfile(ckpt)
        parts.append(f"checkpoint {'found' if has else 'NOT found'}")
        ok &= has
    return ("SAM 3 (outlines from text)", OK if ok else WARN, ", ".join(parts), "" if ok else "check SAM3_REPO and SAM3_CHECKPOINT")


def check_gpu():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return ("NVIDIA GPU", OPTIONAL, "nvidia-smi not found", "optional: renders and SAM 3 are faster on a GPU")
    try:
        r = subprocess.run([exe, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"], capture_output=True,
                           text=True, timeout=20)
        line = r.stdout.strip().splitlines()[0] if r.stdout.strip() else "unknown"
        return ("NVIDIA GPU", OK, line[:70], "")
    except Exception as e:                                       # noqa: BLE001
        return ("NVIDIA GPU", WARN, f"nvidia-smi failed: {type(e).__name__}", "")


def run(quick=False, sam3_repo=None, sam3_checkpoint=None):
    rows = [check_python()] + check_required() + [check_kernel(), check_package()]
    n_required = len(rows)
    rows += check_blender(quick) + check_optional_modules() + [check_sam3(sam3_repo, sam3_checkpoint), check_gpu()]
    return rows, n_required


def format_table(rows):
    w0 = max(len(r[0]) for r in rows)
    w1 = max(len(r[1]) for r in rows)
    lines = []
    for name, status, info, fix in rows:
        line = f"  {name:<{w0}}  {status:<{w1}}  {info}"
        if fix and status != OK:
            line += f"\n  {'':<{w0}}  {'':<{w1}}  -> {fix}"
        lines.append(line)
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check the environment for CAD-Anything.")
    ap.add_argument("--quick", action="store_true", help="skip the slower probes (Blender's GPU list)")
    ap.add_argument("--sam3-repo", default=None)
    ap.add_argument("--sam3-checkpoint", default=None)
    a = ap.parse_args(argv)
    t = time.time()
    rows, n_req = run(a.quick, a.sam3_repo, a.sam3_checkpoint)
    print("CAD-Anything environment check\n")
    print("Required")
    print(format_table(rows[:n_req]))
    print("\nOptional")
    print(format_table(rows[n_req:]))
    failed = [r for r in rows[:n_req] if r[1] != OK]
    print(f"\n{'All required items are OK.' if not failed else f'{len(failed)} required item(s) failed.'} "
          f"({time.time() - t:.1f} s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
