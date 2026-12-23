"""Ground truth from objects of known size: identify them in the source, measure them in model units, and let them
set the scale, then check the result on others that were kept out.

    from cadanything.knownsize import Ref, scale_from
    refs = [Ref("door_leaf_height", 1.86, "door"),                 # measured 1.86 (model units) for a known size
            Ref("desk_height", 0.69, "desk"),
            Ref("a4_long", 0.27, "sheet on the desk", holdout=True)]  # kept out: it must agree afterwards
    res = scale_from(refs)            # res.scale: mm per model unit, res.rel_sigma, res.outliers, res.checks
    print(res.markdown())

Each reference gives its own scale = known size / measured size. Its uncertainty combines the spread of the known
size (a standard: its tolerance taken as 2 sigma; a typical size: its range taken as uniform) and the measurement
(`rel_err` or `err`, default 2 %). The scales are combined on a log scale, weighted by 1 / sigma^2. A reference
whose own scale disagrees with the others by more than `z_max` combined sigmas is reported as an outlier and left
out (usually it is the wrong object: a cabinet taken for a door, a 27 in monitor for a 24 in). Hold-out references
never set the scale; each is predicted from it and passes when the prediction lies inside its known range widened
by two sigmas of the scale. Nothing here changes a known size to make a fit look better.

A joint solve (camera, room and objects in one least-squares fit) may set its own scale. Its hold-outs still go
through the catalogue: `check_holdouts({"us_wall_plate_height": 114.9, ...}, rel_sigma=0.01)` judges sizes in mm
from such a solver the same way and gives the same markdown table.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data" / "known_sizes.json"


class Catalogue:
    def __init__(self, items):
        self.items = items

    @classmethod
    def default(cls, extra=None):
        items = dict(json.loads(DATA.read_text(encoding="utf-8"))["items"])
        items.update(extra or {})
        return cls(items)

    def __getitem__(self, key):
        if key not in self.items:
            raise KeyError(f"{key!r} is not in the known-size catalogue; add it with a source (data/known_sizes.json)")
        return self.items[key]

    def rel_sigma(self, key):
        it = self[key]
        half = (it["hi"] - it["lo"]) / 2
        s = half / 2 if it["kind"] == "standard" else half / math.sqrt(3)
        return s / it["value"]


@dataclass
class Ref:
    key: str                     # catalogue key, or a custom size given with `value`
    measured: float              # in model units (metres of a provisional scale, camera heights, pixels on a plane)
    label: str = ""
    holdout: bool = False
    rel_err: float | None = None  # relative measurement error (default 2 %)
    err: float | None = None      # or an absolute one, in model units
    value: float | None = None    # mm, for a size that is not in the catalogue (e.g. stated in the text)
    value_rel_sigma: float = 0.005


@dataclass
class Row:
    ref: Ref
    known_mm: float
    scale: float
    rel_sigma: float
    z: float = 0.0
    role: str = "used"           # used | outlier | holdout
    predicted_mm: float | None = None
    ok: bool | None = None


@dataclass
class ScaleResult:
    scale: float                 # mm per model unit
    rel_sigma: float
    rows: list = field(default_factory=list)
    chi2_dof: float | None = None

    @property
    def used(self):
        return [r for r in self.rows if r.role == "used"]

    @property
    def outliers(self):
        return [r for r in self.rows if r.role == "outlier"]

    @property
    def checks(self):
        return [r for r in self.rows if r.role == "holdout"]

    @property
    def passed(self):
        return all(r.ok for r in self.checks)

    def markdown(self):
        if not self.used:                            # check_holdouts: sizes from another solver, no scale set here
            L = ["## Hold-out checks of sizes from another solver", "",
                 f"The solver's scale has ± {100 * self.rel_sigma:.1f} % (1 sigma); each size passes inside its known range "
                 "widened by two of those sigmas.", "",
                 "| reference | role | known (mm) | measured (mm) | known / measured | ± | z |", "|---|---|---|---|---|---|---|"]
            for r in self.rows:
                L.append(f"| {r.ref.label or r.ref.key} ({r.ref.key}) | {r.role} | {r.known_mm:g} | {r.ref.measured:.4g} | "
                         f"{r.scale:.4g} | {100 * r.rel_sigma:.1f} % | {r.z:+.1f} |")
            L += ["", "Hold-out checks:", ""]
            for r in self.checks:
                L.append(f"- {r.ref.label or r.ref.key}: measured {r.predicted_mm:.0f} mm, known {r.known_mm:g} mm -> "
                         + ("**passes**" if r.ok else "**FAILS**: look for a wrong identification or a measuring error"))
            return "\n".join(L)
        L = ["## Scale from known sizes", "",
             f"Scale **{self.scale:.4g} mm per model unit, ± {100 * self.rel_sigma:.1f} %** (1 sigma), from "
             f"{len(self.used)} reference(s)" + (f"; spread of the references {self.chi2_dof:.2f} x what their "
                                                  f"uncertainties predict" if self.chi2_dof is not None else "") + ".", "",
             "| reference | role | known (mm) | measured | its scale | ± | z |", "|---|---|---|---|---|---|---|"]
        for r in self.rows:
            L.append(f"| {r.ref.label or r.ref.key} ({r.ref.key}) | {r.role} | {r.known_mm:g} | {r.ref.measured:.4g} | "
                     f"{r.scale:.4g} | {100 * r.rel_sigma:.1f} % | {r.z:+.1f} |")
        if self.checks:
            L += ["", "Hold-out checks (not used for the scale):", ""]
            for r in self.checks:
                L.append(f"- {r.ref.label or r.ref.key}: predicted {r.predicted_mm:.0f} mm, known {r.known_mm:g} mm -> "
                         + ("**passes**" if r.ok else "**FAILS**: look for a wrong identification or a measuring error"))
        if self.outliers:
            L += ["", "Outliers, left out: " + "; ".join(f"{r.ref.label or r.ref.key} (z {r.z:+.1f})" for r in self.outliers)]
        return "\n".join(L)


def _known(ref, cat):
    if ref.value is not None:
        return ref.value, ref.value_rel_sigma, (ref.value * (1 - 2 * ref.value_rel_sigma), ref.value * (1 + 2 * ref.value_rel_sigma))
    it = cat[ref.key]
    return it["value"], cat.rel_sigma(ref.key), (it["lo"], it["hi"])


def _meas_rel(ref):
    if ref.err is not None:
        return abs(ref.err / ref.measured)
    return 0.02 if ref.rel_err is None else ref.rel_err


def scale_from(refs, catalogue=None, z_max=3.0):
    cat = catalogue or Catalogue.default()
    rows = []
    for r in refs:
        v, s_k, _ = _known(r, cat)
        rows.append(Row(r, v, v / r.measured, math.hypot(s_k, _meas_rel(r)), role="holdout" if r.holdout else "used"))

    def combine(rs):
        w = [1 / x.rel_sigma ** 2 for x in rs]
        m = sum(wi * math.log(x.scale) for wi, x in zip(w, rs)) / sum(w)
        return m, 1 / math.sqrt(sum(w))

    active = [r for r in rows if r.role == "used"]
    if not active:
        raise ValueError("no reference to set the scale (all are hold-outs)")
    while len(active) >= 3:                     # leave-one-out z of each reference; drop the worst if too far
        worst, wz = None, 0.0
        for r in active:
            m, s = combine([x for x in active if x is not r])
            z = (math.log(r.scale) - m) / math.hypot(r.rel_sigma, s)
            r.z = z
            if abs(z) > abs(wz):
                worst, wz = r, z
        if abs(wz) <= z_max:
            break
        worst.role = "outlier"
        active = [r for r in active if r.role == "used"]
    m, s = combine(active)
    for r in rows:
        r.z = (math.log(r.scale) - m) / math.hypot(r.rel_sigma, s) if r.role != "used" or len(active) < 3 else r.z
    chi2 = sum(((math.log(r.scale) - m) / r.rel_sigma) ** 2 for r in active) / (len(active) - 1) if len(active) > 1 else None
    res = ScaleResult(math.exp(m), s, rows, chi2)
    for r in res.checks:
        v, _, (lo, hi) = _known(r.ref, cat)
        r.predicted_mm = r.ref.measured * res.scale
        widen = 2 * res.rel_sigma * r.predicted_mm
        r.ok = lo - widen <= r.predicted_mm <= hi + widen
    return res


def check_holdouts(values, catalogue=None, rel_sigma=0.0):
    """Hold-out checks for sizes in mm that another solver produced (a joint fit of camera, room and objects).

    values: {key: mm}, {key: (mm, label)} or a list of Ref whose `measured` is in mm. rel_sigma: the relative 1-sigma
    uncertainty of that solver's scale. Each size passes when it lies inside its catalogue range widened by two
    sigmas, as the hold-outs of scale_from are judged. Returns a ScaleResult with scale 1 and only hold-out rows
    (`.passed`, `.checks`, `.markdown()`)."""
    cat = catalogue or Catalogue.default()
    if isinstance(values, dict):
        refs = [Ref(k, *(v if isinstance(v, (tuple, list)) else (v,)), holdout=True) for k, v in values.items()]
    else:
        refs = list(values)
    rows = []
    for r in refs:
        v, s_k, (lo, hi) = _known(r, cat)
        row = Row(r, v, v / r.measured, math.hypot(s_k, _meas_rel(r)), role="holdout")
        row.z = math.log(row.scale) / math.hypot(row.rel_sigma, rel_sigma)
        row.predicted_mm = float(r.measured)
        widen = 2 * rel_sigma * row.predicted_mm
        row.ok = lo - widen <= row.predicted_mm <= hi + widen
        rows.append(row)
    return ScaleResult(1.0, rel_sigma, rows, None)
