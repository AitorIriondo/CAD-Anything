"""Grade a drawing run: every dimension of drawing.png within 0.5 mm. Outer sizes on the STEP's mesh, hole and corner
radii and hole positions from its cylindrical faces (B-rep), in a frame centred on the plate."""
import importlib.util

import numpy as np

from common import Verdict, extent, load_step

TOL = 0.5
_spec = importlib.util.spec_from_file_location("bracket_drawing", __import__("pathlib").Path(__file__).with_name(
    "make_drawing.py"))
_mod = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_mod)
S = _mod.STATED


def cylinders(solid):
    """[(radius, axis point, axis direction, is a hole)] of every cylindrical face."""
    from OCP.BRepAdaptor import BRepAdaptor_Surface
    out = []
    for f in solid.Faces():
        if f.geomType() != "CYLINDER":
            continue
        c = BRepAdaptor_Surface(f.wrapped).Cylinder()
        loc, d = c.Location(), c.Axis().Direction()
        p, n = np.array([loc.X(), loc.Y(), loc.Z()]), np.array([d.X(), d.Y(), d.Z()])
        mid = f.Center()                                   # centre of mass of the face
        q = np.array([mid.x, mid.y, mid.z]) - p
        off = np.linalg.norm(q - (q @ n) * n)              # ~0 for a full cylinder (a hole), > 0 for a corner arc
        out.append((c.Radius(), p, n, off < 0.25 * c.Radius()))
    return out


def grade(out):
    v = Verdict("drawing-bracket")
    step = out / "bracket.step"
    if not v.check("bracket.step exists", step.exists(), str(step)):
        return v
    solids = load_step(step)
    if not v.check("one solid", len(solids) == 1, f"{len(solids)} solids"):
        return v
    s = solids[0]
    lo, hi = extent(s, 0.02)
    size = hi - lo
    order = np.argsort(-size)                                # length, width, thickness by size
    L, W, T = size[order]
    for name, got in (("length", L), ("width", W), ("thickness", T)):
        v.check(f"{name} {S[name]:g}", abs(got - S[name]) <= TOL, f"{got:.2f}")
    centre = (lo + hi) / 2
    cyl = cylinders(s)
    holes = [c for c in cyl if c[3]]
    arcs = [c for c in cyl if not c[3]]
    small = [c for c in holes if abs(2 * c[0] - S["hole_d"]) <= TOL]
    bore = [c for c in holes if abs(2 * c[0] - S["bore_d"]) <= TOL]
    v.check(f"4 holes dia {S['hole_d']:g}", len(small) == 4, f"diameters {sorted(round(2 * c[0], 2) for c in holes)}")
    v.check(f"bore dia {S['bore_d']:g}", len(bore) == 1, f"{len(bore)} found")
    v.check(f"4 corners R{S['corner_r']:g}", sum(abs(c[0] - S["corner_r"]) <= TOL for c in arcs) == 4,
            f"radii {sorted(round(c[0], 2) for c in arcs)}")
    ax_l, ax_w = order[0], order[1]

    def plan(p):                                             # axis point in the plate's own (length, width) frame
        return np.array([p[ax_l] - centre[ax_l], p[ax_w] - centre[ax_w]])
    if bore:
        v.check("bore centred", np.linalg.norm(plan(bore[0][1])) <= TOL, f"{plan(bore[0][1]).round(2).tolist()}")
    pattern = sorted(holes, key=lambda c: abs(2 * c[0] - S["hole_d"]))[:4]    # graded apart from their size
    if len(pattern) == 4:
        P = np.array([plan(c[1]) for c in pattern])
        quad = len({(np.sign(x), np.sign(y)) for x, y in P}) == 4
        for k, key in ((0, "hole_pitch_x"), (1, "hole_pitch_y")):
            pitch = P[P[:, k] > 0, k].mean() - P[P[:, k] < 0, k].mean() if quad else float("nan")
            v.check(f"hole pitch {S[key]:g}", quad and abs(pitch - S[key]) <= TOL, f"{pitch:.2f}")
        v.check("hole pattern centred", quad and np.abs(P.mean(0)).max() <= TOL, f"{P.mean(0).round(2).tolist()}")
    return v
