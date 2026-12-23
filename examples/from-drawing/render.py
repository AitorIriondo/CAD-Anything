"""Studio stills of the side bearing in Blender (cadanything.render_blender).

    python examples/from-drawing/render.py        # -> out/render.jpg, out/render_back.jpg (needs Blender)

The PNG files are kept local (.gitignore), and the JPEG copies (quality 90) are tracked for the README.

render.png: the casting on its back face, bearing face up, as it lies before it is bolted under the car body.
render_back.png: turned over onto the bearing face, so the open back shows the two pockets and the middle rib.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "skills" / "cad-anything" / "scripts"))
sys.path.insert(0, str(HERE))
from cadanything.model import Model, place           # noqa: E402
from cadanything.render_blender import render       # noqa: E402
from PIL import Image                                # noqa: E402

import build as B                                    # noqa: E402

if __name__ == "__main__":
    m = B.build()
    out = render(m, HERE / "out" / "render.png", camera={"az": -38, "el": 34, "lens": 85, "margin": 1.12},
                 size=(1600, 1200), samples=192, studio=True, tol=0.05, ang=0.12)
    p = m.parts[0]
    back = Model(m.name)
    back.add(p.label, place(p.shape, z=B.V["depth"] * B.IN, roll_deg=180), p.material)
    render(back, HERE / "out" / "render_back.png", camera={"az": 145, "el": 48, "lens": 85, "margin": 1.12},
           size=(1600, 1200), samples=192, studio=True, tol=0.05, ang=0.12)
    for name in ("render", "render_back"):
        png = HERE / "out" / f"{name}.png"
        Image.open(png).convert("RGB").save(png.with_suffix(".jpg"), quality=90)
        print("wrote", png.with_suffix(".jpg"))
