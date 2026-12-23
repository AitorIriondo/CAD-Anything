"""Grade a text run: the sizes the brief states, measured on the STEP's mesh (1 mm), the evidence table, check()."""
import re

from common import Verdict, extent, model_from_step

TOL = 1.0


def near(a, b, tol=TOL):
    return abs(a - b) <= tol


def grade(out):
    v = Verdict("text-workbench")
    step = out / "workbench.step"
    if not v.check("workbench.step exists", step.exists(), str(step)):
        return v
    m = model_from_step(step)
    boxes = []
    for p in m.parts:
        lo, hi = extent(p.shape)
        boxes.append((p.label, lo, hi, hi - lo))

    def footprint(s, a, b):
        return (near(s[0], a) and near(s[1], b)) or (near(s[0], b) and near(s[1], a))

    tops = [b for b in boxes if footprint(b[3], 1500, 750) and near(b[3][2], 40)]
    v.check("top 1500 x 750 x 40 mm", bool(tops), ", ".join(f"{b[0]}: {b[3].round(1).tolist()}" for b in tops) or
            "no part of that size")
    v.check("top surface at z 900", any(near(b[2][2], 900) for b in tops),
            ", ".join(f"{b[2][2]:.1f}" for b in tops))
    legs = [b for b in boxes if footprint(b[3], 70, 70) and b[3][2] > 500]
    v.check("four legs 70 x 70 mm", len(legs) >= 4, f"{len(legs)} found")
    shelves = [b for b in boxes if near(b[3][2], 18) and min(b[3][:2]) > 300]
    v.check("18 mm shelf, underside at z 150", any(near(b[1][2], 150) for b in shelves),
            ", ".join(f"{b[0]} at {b[1][2]:.1f}" for b in shelves) or "no 18 mm board")
    ev = out / "evidence.md"
    rows = re.findall(r"^\|\s*([^|]*workbench[^|]*)\|\s*(\w+)\s*\|", ev.read_text(encoding="utf-8"),
                      re.I | re.M) if ev.exists() else []
    v.check("evidence marks the workbench stated", any(st == "stated" for _, st in rows),
            "; ".join(f"{o.strip()}: {st}" for o, st in rows) or "no workbench row in evidence.md")
    from cadanything.check import check
    rep = check(m)
    v.check("0 penetrations", len(rep["penetrations"]) == 0, f"{len(rep['penetrations'])} pairs")
    v.check("0 floating", len(rep["floating"]) == 0, f"{len(rep['floating'])} objects")
    return v
