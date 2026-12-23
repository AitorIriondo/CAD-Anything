"""Every library builder makes solids of the size it was asked for."""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "cad-anything", "scripts"))
from cadanything.model import Model
from cadanything.library import furniture as F, plants as PL, office as O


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


class OfficeLibrary(unittest.TestCase):
    def test_office_pieces(self):
        s = size(O.office_chair(back_h=490, back_w=520, seat_d=450))
        self.assertGreater(s[2], 900); self.assertAlmostEqual(s[0], 660, delta=60)     # five-star base of radius 330
        s = size(O.ring_desk(1500, 700, legs=[(0.0, 1300.0)]))
        self.assertTrue(np.allclose(s[:2], (3000, 3000), atol=5)); self.assertAlmostEqual(s[2], 740, delta=2)
        self.assertAlmostEqual(size(O.steel_window(1200, 2000))[2], 2000, delta=2)
        self.assertAlmostEqual(size(O.spiral_duct(3000, 200))[0], 3000, delta=5)
        self.assertGreater(size(O.mobile_whiteboard(1500, 1000, 800))[2], 1790)
        for f in (O.monitor, O.linear_pendant, O.drum_pendant):
            self.assertTrue(np.all(size(f()) > 10))

    def test_random_boards_cover_the_floor(self):
        b = O.random_boards((0, 6000), 0, 1000, 200, seed=3)
        s = size(b)
        self.assertTrue(np.allclose(s, (5998, 998, 20), atol=1))
        self.assertGreater(len(b), 5 * 2)                       # five rows, at least two boards each
        self.assertEqual(len({lb for lb, _, _ in b}), len(b))

    def test_office_plants(self):
        self.assertTrue(PL.monstera_leaf(400, seed=1, holes=False, slits=0).isValid())
        for parts, h in ((PL.monstera(1500, 900, 400, n=5, seed=2), 1500), (PL.palm(1800, 1000, 400, n=4, seed=2), 1800)):
            s = size(parts)
            self.assertGreaterEqual(sum(lb in ("leaf", "fronds") for lb, _, _ in parts), 4)
            self.assertLess(s[2], h * 1.1); self.assertGreater(s[2], h * 0.5)
        self.assertAlmostEqual(size(PL.planter(250, 500))[2], 500, delta=2)

    def test_split_monstera_leaf_is_valid(self):
        # the slits are wedges in an outline whose x only increases along each half, so a split leaf is a valid solid
        for s in range(6):
            for holes in (False, True):
                b = PL.monstera_leaf(400, seed=s, holes=holes)
                self.assertTrue(b.isValid())
                self.assertGreater(b.Volume(), 1e5)
        parts = PL.monstera(1500, 900, 400, n=5, seed=2)
        leaves = [s for lb, s, _ in parts if lb == "leaf"]
        self.assertEqual(len(leaves), 5)
        self.assertTrue(all(len(PL.cq.Workplane().add(s).faces().vals()) > 20 for s in leaves))   # slits and holes kept


class SitStandDesk(unittest.TestCase):
    def test_sizes_and_check(self):
        from cadanything.check import check
        parts = O.sit_stand_desk(width=1600, depth=800, height=1000)
        self.assertEqual(len(parts), 9)
        self.assertTrue(np.allclose(size(parts), (1600, 800, 1000), atol=1))
        m = Model("desk")
        m.extend("Desk", parts)
        r = check(m)
        self.assertEqual(r["penetrations"], []); self.assertEqual(r["floating"], []); self.assertEqual(r["unsupported"], [])
        self.assertEqual(len(O.sit_stand_desk(panel=False)), 8)
        with self.assertRaises(ValueError):
            O.sit_stand_desk(depth=500, foot_len=660)


if __name__ == "__main__":
    unittest.main()


class EvidenceFamilyTest(unittest.TestCase):
    def test_numbered_object_takes_family_evidence(self):
        import cadquery as cq
        from cadanything.model import Model
        m = Model("t")
        m.add("Pendant 3 | shade", cq.Workplane().box(10, 10, 10).val(), "plastic")
        m.add("Desk | top", cq.Workplane().box(10, 10, 10).val(), "plastic")
        m.evidence("Pendant", "guessed", "one hanging height", 800)
        rows = {r[0]: r[1] for r in m.evidence_table()}
        self.assertEqual(rows["Pendant 3"], "guessed")
        self.assertEqual(rows["Desk"], "UNTAGGED")
