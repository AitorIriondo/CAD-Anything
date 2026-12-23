"""Reference solution: the bracket plate from the drawing's dimensions, written with the package's exporter."""
import cadquery as cq

from cadanything.mesh import export
from cadanything.model import Model
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("bracket_drawing_ref", Path(__file__).with_name("make_drawing.py"))
_mod = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_mod)
S = _mod.STATED


def solve(out):
    out.mkdir(parents=True, exist_ok=True)
    px, py = S["hole_pitch_x"] / 2, S["hole_pitch_y"] / 2
    plate = (cq.Workplane("XY").box(S["length"], S["width"], S["thickness"], centered=(True, True, False))
             .edges("|Z").fillet(S["corner_r"])
             .faces(">Z").workplane().pushPoints([(x, y) for x in (-px, px) for y in (-py, py)])
             .hole(S["hole_d"])
             .faces(">Z").workplane().hole(S["bore_d"]))
    m = Model("Bracket plate")
    m.add("Bracket plate | plate", plate.val(), "steel")
    m.evidence("Bracket plate", "stated", "every size from the drawing")
    export(m, out / "bracket.step")
