"""The model: CadQuery solids in millimetres, each with a material and the evidence for its size and place.

    from cadanything import Model, Evidence
    m = Model("living room")
    m.add("Armchair | seat", seat_shape, "fabric_orange", Evidence("measured", "seat top from 3 known sizes", 15))
    m.add("Armchair | back", back_shape, "fabric_orange")          # parts inherit their object's evidence
    m.evidence("Armchair", "estimated", "depth from a typical armchair", 60)

Conventions: millimetres, z up, the floor at z = 0. A label "Object | part" belongs to "Object"; a label without
" | " is its own object. Shapes are placed in the world (use `place`); the model keeps no hierarchy beyond that,
so every exporter and renderer sees the same thing.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cadquery as cq

STATUSES = ("measured", "stated", "estimated", "typical", "guessed")
STATUS_NOTE = {
    "measured": "placed or sized from the source by measurement (photo metrology, a solve, a drawing's dimension)",
    "stated": "given in the text or by the person",
    "estimated": "read from the source, but with one view or a weak cue",
    "typical": "a typical size of such an object (catalogue), not seen well enough to measure",
    "guessed": "not visible in the source; made up so the model is complete",
}


@dataclass
class Evidence:
    status: str
    basis: str = ""
    error_mm: float | None = None

    def __post_init__(self):
        if self.status not in STATUSES:
            raise ValueError(f"evidence status {self.status!r}: use one of {STATUSES}")


@dataclass
class Part:
    label: str
    shape: cq.Shape
    material: str
    evidence: Evidence | None = None

    @property
    def object(self):
        return self.label.split(" | ")[0]


def as_shape(s):
    """Workplane, Shape or list of them -> one cq.Shape."""
    if isinstance(s, cq.Workplane):
        vals = [v for v in s.vals() if isinstance(v, cq.Shape)]
        return vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)
    if isinstance(s, (list, tuple)):
        return cq.Compound.makeCompound([as_shape(x) for x in s])
    return s


def place(shape, x=0.0, y=0.0, z=0.0, yaw_deg=0.0, pitch_deg=0.0, roll_deg=0.0):
    """Rotate about the origin (roll about x, pitch about y, then yaw about z, degrees) and translate (mm)."""
    s = as_shape(shape)
    if roll_deg:
        s = s.rotate((0, 0, 0), (1, 0, 0), roll_deg)
    if pitch_deg:
        s = s.rotate((0, 0, 0), (0, 1, 0), pitch_deg)
    if yaw_deg:
        s = s.rotate((0, 0, 0), (0, 0, 1), yaw_deg)
    return s.translate(cq.Vector(x, y, z)) if (x or y or z) else s


@dataclass
class Model:
    name: str
    parts: list = field(default_factory=list)
    object_evidence: dict = field(default_factory=dict)
    sources: list = field(default_factory=list)       # [{"file": ..., "author": ..., "licence": ..., "url": ...}]
    scale: object = None                              # a knownsize.ScaleResult, when the scene was scaled
    notes: list = field(default_factory=list)
    local: dict = field(default_factory=dict)         # object -> its parts in its own frame (for drawings)

    def add(self, label, shape, material, evidence=None):
        self.parts.append(Part(label, as_shape(shape), material, evidence))
        return self.parts[-1]

    def extend(self, prefix, parts, x=0.0, y=0.0, z=0.0, yaw_deg=0.0, evidence=None):
        """Add a builder's parts [(label, shape, material)] (object coordinates, mm) as object `prefix`, placed."""
        for lb, s, mat in parts:
            self.add(f"{prefix} | {lb}", place(s, x, y, z, yaw_deg), mat)
        self.local.setdefault(prefix, []).extend((lb, as_shape(s), mat) for lb, s, mat in parts)
        if evidence:
            self.object_evidence[prefix] = evidence
        return self

    def evidence(self, obj, status, basis="", error_mm=None):
        self.object_evidence[obj] = Evidence(status, basis, error_mm)

    def _object_ev(self, obj):
        """The evidence of an object, or of its family ("Pendant 3" falls back to "Pendant")."""
        ev = self.object_evidence.get(obj)
        if ev is None:
            import re
            fam = re.sub(r"\s+\d+$", "", obj)
            ev = self.object_evidence.get(fam) if fam != obj else None
        return ev

    def evidence_of(self, part):
        return part.evidence or self._object_ev(part.object)

    def objects(self):
        out = {}
        for p in self.parts:
            out.setdefault(p.object, []).append(p)
        return out

    def bbox(self, parts=None):
        bb = cq.Compound.makeCompound([p.shape for p in (parts or self.parts)]).BoundingBox()
        return (bb.xmin, bb.ymin, bb.zmin), (bb.xmax, bb.ymax, bb.zmax)

    def triples(self):
        """[(label, shape, material)], the format of the drawing and check tools."""
        return [(p.label, p.shape, p.material) for p in self.parts]

    def object_model(self, obj):
        """One object in its own frame (as its builder made it), for drawings; falls back to world placement."""
        if obj not in self.local:
            return self.subset(obj)
        m = Model(obj, sources=self.sources, scale=self.scale)
        for lb, s, mat in self.local[obj]:
            m.parts.append(Part(f"{obj} | {lb}", s, mat))
        if obj in self.object_evidence:
            m.object_evidence[obj] = self.object_evidence[obj]
        return m

    def subset(self, prefix):
        m = Model(f"{self.name}: {prefix}", sources=self.sources, scale=self.scale)
        for p in self.parts:
            if p.object == prefix or p.label.startswith(prefix):
                m.parts.append(p)
        if prefix in self.object_evidence:
            m.object_evidence[prefix] = self.object_evidence[prefix]
        return m

    def evidence_table(self):
        """Rows (object, status, basis, error mm, size x y z mm) for every object; untagged objects say so."""
        rows = []
        for obj, parts in self.objects().items():
            ev = self._object_ev(obj) or next((p.evidence for p in parts if p.evidence), None)
            (x0, y0, z0), (x1, y1, z1) = self.bbox(parts)
            rows.append((obj, ev.status if ev else "UNTAGGED", ev.basis if ev else "", ev.error_mm if ev else None,
                         (x1 - x0, y1 - y0, z1 - z0)))
        order = {s: i for i, s in enumerate(STATUSES + ("UNTAGGED",))}
        return sorted(rows, key=lambda r: (order[r[1]], r[0]))

    def evidence_markdown(self):
        lines = [f"# {self.name}: how each object is known", ""]
        if self.scale is not None:
            lines += [self.scale.markdown(), ""]
        counts = {}
        for r in self.evidence_table():
            counts[r[1]] = counts.get(r[1], 0) + 1
        lines += ["Objects by evidence: " + ", ".join(f"{k} {v}" for k, v in counts.items()), "",
                  "| object | evidence | basis | error | size x × y × z (mm) |", "|---|---|---|---|---|"]
        for obj, st, basis, err, (sx, sy, sz) in self.evidence_table():
            e = "" if err is None else f"± {err:.0f} mm"
            lines.append(f"| {obj} | {st} | {basis} | {e} | {sx:.0f} × {sy:.0f} × {sz:.0f} |")
        lines += ["", "What the evidence words mean:", ""] + [f"- **{k}**: {v}." for k, v in STATUS_NOTE.items()]
        if self.sources:
            lines += ["", "## Sources", ""]
            for s in self.sources:
                lines.append("- " + ", ".join(f"{k}: {v}" for k, v in s.items()))
        if self.notes:
            lines += ["", "## Notes", ""] + [f"- {n}" for n in self.notes]
        return "\n".join(lines) + "\n"


def yaw_of(dx, dy):
    return math.degrees(math.atan2(dy, dx))
