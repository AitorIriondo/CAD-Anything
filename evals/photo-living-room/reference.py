"""Reference solution: the shipped example's measurements and its model, rebuilt and exported into `out`."""
import importlib.util
import shutil

from common import ROOT

EXAMPLE = ROOT / "examples" / "living-room"


def solve(out):
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(EXAMPLE / "measurements.json", out / "measurements.json")
    spec = importlib.util.spec_from_file_location("living_room_build", EXAMPLE / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from cadanything.mesh import export
    export(mod.build(), out / "living-room.step")
