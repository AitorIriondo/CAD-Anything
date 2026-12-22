"""Redraw the drawings only (build the model, then draw the DRAWINGS objects)."""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "tools")); sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
import build as Bd
from cadanything.drawing import draw
m = Bd.build()
d = HERE / "out" / "drawings"
for obj, (num, cfg) in Bd.DRAWINGS.items():
    dm = Bd.drawing_model(m.object_model(obj), obj)
    for ext in ("pdf", "png"):
        draw(dm, d / f"{num}_{obj.lower().replace(' ', '-')}.{ext}", title=obj, number=num, cfg=cfg)
print("drawings done")
