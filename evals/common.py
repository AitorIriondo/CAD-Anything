"""Shared helpers for the eval checks: load a STEP, measure it on its mesh, collect verdicts, print the result.

Every check is deterministic: it reads the files a run wrote (a STEP, a result.json, an evidence table) and compares
them with sizes that are stated in the task or measured in the repository's own examples. No subjective grading.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "cad-anything" / "scripts"))


class Verdict:
    def __init__(self, case):
        self.case, self.items, self.skipped = case, [], None

    def check(self, name, ok, detail=""):
        self.items.append((name, bool(ok), str(detail)))
        return bool(ok)

    def skip(self, why):
        self.skipped = why
        return self

    @property
    def passed(self):
        return self.skipped is None and bool(self.items) and all(ok for _, ok, _ in self.items)

    def report(self):
        lines = [f"== {self.case}"]
        if self.skipped:
            lines.append(f"EVAL SKIP {self.case}: {self.skipped}")
            return "\n".join(lines)
        for name, ok, detail in self.items:
            lines.append(f"  [{'ok' if ok else 'FAIL'}] {name}" + (f": {detail}" if detail else ""))
        lines.append(f"EVAL {'PASS' if self.passed else 'FAIL'} {self.case}")
        return "\n".join(lines)


def load_step(path):
    """The solids of a STEP file (CadQuery)."""
    import cadquery as cq
    shape = cq.importers.importStep(str(path))
    solids = []
    for v in shape.vals():
        solids += list(v.Solids()) if hasattr(v, "Solids") else [v]
    return solids


def extent(shape, tol=0.05):
    """True (min, max) of a shape, from a fine tessellation (B-spline bounding boxes can be loose)."""
    from cadanything.mesh import triangles
    V, F = triangles(shape, tol, 0.1)
    return V.min(0), V.max(0)


def model_from_step(path, name="eval"):
    """A cadanything Model rebuilt from a STEP written by cadanything.mesh.export: one part per assembly child,
    labelled as it was ("Object | part"; the "0001 " order prefix is dropped), so check() can run on any output."""
    import re
    import cadquery as cq
    from cadanything.model import Model
    m = Model(name)
    asm = cq.Assembly.importStep(str(path))

    def walk(a, loc):
        for c in a.children:
            here = loc * c.loc if c.loc is not None else loc
            if c.obj is not None:
                shapes = c.obj.vals() if hasattr(c.obj, "vals") else [c.obj]
                for s in shapes:
                    m.add(re.sub(r"^\d{4} ", "", c.name), s.moved(here), "default")
            walk(c, here)
    walk(asm, asm.loc)
    return m


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
