"""Every library builder makes solids of the size it was asked for."""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "cad-anything", "scripts"))
from cadanything.model import Model
from cadanything.library import furniture as F, plants as PL


def size(parts):
    m = Model("t")
    for lb, s, mt in parts:
        m.add(lb, s, mt)
    lo, hi = m.bbox()
    return np.array(hi) - np.array(lo)


class Library(unittest.TestCase):
    def test_sideboard(self):
        s = size(F.sideboard(w=1800, d=400, h=780))
        self.assertTrue(np.allclose(s, (1800, 400, 780), atol=2))

    def test_seating_and_decor(self):
        for f, h in ((lambda: F.barrel_armchair(back_h=800), 800), (lambda: F.pouf_ribbed(h=430), 430),
                     (lambda: F.wine_glass(h=200), 200), (lambda: F.cocktail_shaker(h=280), 280),
                     (lambda: F.table_lamp(), None), (lambda: F.knot_sculpture(), None), (lambda: F.u_sculpture(h=200), 200)):
            s = size(f())
            self.assertTrue(np.all(s > 10))
            if h:
                self.assertAlmostEqual(s[2], h, delta=h * 0.03)

    def test_traced_leaf_spans_its_marks(self):
        base, tip = (0.0, 5000.0, 600.0), (300.0, 5000.0, 1300.0)
        leaf = PL.leaf_at(base, tip, 120)
        bb = leaf.BoundingBox()
        self.assertAlmostEqual(bb.zmax, 1300, delta=15); self.assertAlmostEqual(bb.zmin, 600, delta=40)
        self.assertLess(bb.ylen, 60)                    # its face is turned toward the camera (along -y)

    def test_plume_fibres(self):
        p = PL.plume_fibres((0, 0, 0), (0, 0, 400), 40, n=30)
        self.assertGreater(p.BoundingBox().zlen, 380)


if __name__ == "__main__":
    unittest.main()
