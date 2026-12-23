"""Grids, solids from masks and print removal, on synthetic scenes with known answers."""
import math, os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "cad-anything", "scripts"))
from cadanything.camera import Camera
from cadanything.grid import fit_grid
from cadanything.frommask import extrude_on_plane, lathe_standing
from cadanything.model import Model
from cadanything import shapes as S
from cadanything.render_fast import from_camera

W, H, F = 1600, 1200, 1800.0


def mask_of(shape, cam):
    m = Model("t"); m.add("Thing | body", shape, "grey")
    _, depth, ids = from_camera(m, cam)
    return ids >= 0


class GridTest(unittest.TestCase):
    def test_hidden_dots_and_perspective(self):
        cam = Camera.look((0, 0, 1500), 4, -6, F, W, H, 1)
        rng = np.random.default_rng(1)
        pts = []
        for i in range(30):
            for j in range(20):
                if rng.random() < 0.25:                       # a quarter hidden behind things
                    continue
                pts.append(cam.project((-460 + 32 * i, 3000, 1800 - 32 * j)))
        pts = np.array(pts) + rng.normal(0, 0.3, (len(pts), 2))
        g = fit_grid(pts)
        self.assertGreater(len(g.idx), 0.95 * len(pts))
        self.assertLess(g.rms_px, 0.6)


class FromMaskTest(unittest.TestCase):
    def test_lathe_recovers_a_can(self):
        cam = Camera.look((0, 0, 1600), 0, -12, F, W, H)
        can = S.cyl(33, 205, at=(150, 2400, 900))
        s, info = lathe_standing(cam, mask_of(can, cam), 900.0)
        self.assertAlmostEqual(info["r_max"], 33, delta=3)
        self.assertAlmostEqual(info["height"], 205, delta=8)
        self.assertLess(math.dist(info["axis"], (150, 2400)), 20)

    def test_extrusion_on_a_wall(self):
        cam = Camera.look((0, 0, 1600), 5, -4, F, W, H)
        card = S.bx(-100, 100, 2990, 3000, 1300, 1400)          # 200 x 100 mm card on a wall at y = 3000
        s, area = extrude_on_plane(cam, mask_of(card, cam), (0, 3000, 0), (0, -1, 0), (1, 0, 0), 10)
        self.assertAlmostEqual(area, 200 * 100, delta=200 * 100 * 0.04)
        bb = s.val().BoundingBox()
        self.assertAlmostEqual(bb.xmin, -100, delta=4); self.assertAlmostEqual(bb.zmax, 1400, delta=4)


class RoundedAndColourTest(unittest.TestCase):
    def test_rounded_card_keeps_its_outline(self):
        from cadanything.frommask import rounded_extrusion
        cam = Camera.look((0, 0, 1600), 5, -4, F, W, H)
        card = S.bx(-100, 100, 2990, 3000, 1300, 1400)
        s, area, rounded = rounded_extrusion(cam, mask_of(card, cam), (0, 3000, 0), (0, -1, 0), (1, 0, 0), 12)
        self.assertTrue(rounded and s.isValid())
        bb = s.BoundingBox()
        self.assertAlmostEqual(bb.xmin, -100, delta=8); self.assertAlmostEqual(bb.xmax, 100, delta=8)   # within 4 px at 3 m
        self.assertAlmostEqual(bb.ymax - bb.ymin, 12, delta=0.5)
        flat, _, _ = rounded_extrusion(cam, mask_of(card, cam), (0, 3000, 0), (0, -1, 0), (1, 0, 0), 12, round_r=0.0)
        self.assertLess(s.Volume(), 0.99 * flat.Volume())       # the edges are rounded off

    def test_palette_removes_the_cast(self):
        from cadanything.colour import Palette
        img = np.zeros((100, 200, 3), np.uint8)
        img[:, :100] = (200, 150, 110)                           # a grey wall under warm light
        img[:, 100:] = (180, 60, 40)                             # a red thing under the same light
        pal = Palette(img, neutral=[(0, 0, 100, 100)])
        r, g, b = pal.light_rgb(); self.assertGreater(r, b)
        wall = pal.of(np.pad(np.ones((100, 100), bool), ((0, 0), (0, 100))))
        self.assertLess(max(wall) - min(wall), 3)                # grey again
        red = pal.of(np.pad(np.ones((100, 100), bool), ((0, 0), (100, 0))))
        self.assertGreater(red[0], 2 * red[1])


class UnprintTest(unittest.TestCase):
    def test_letters_vanish(self):
        import cv2
        from cadanything.phototex import unprint_objects
        img = np.full((300, 400, 3), 200, np.uint8)
        cv2.rectangle(img, (50, 50), (350, 250), (200, 30, 30), -1)
        cv2.putText(img, "BRAND", (80, 170), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (255, 255, 255), 5)
        m = np.zeros((300, 400), bool); m[50:251, 50:351] = True
        out = unprint_objects(img, [m])
        white = (out[m] > 240).all(1).mean()
        self.assertLess(white, 0.01)                             # no letter pixels left


if __name__ == "__main__":
    unittest.main()


class DrawingLayoutTest(unittest.TestCase):
    def test_dimensions_never_overlap(self):
        import itertools
        import matplotlib
        matplotlib.use("Agg")
        from cadanything.gadrawing import DrawingSet, Layout
        shape = S.bx(0, 4000, -900, 900, 0, 1400).union(S.bx(800, 3000, -700, 700, 1400, 1800)).val()
        ds = DrawingSet("Test block", "T-1", scale=25)
        sh = ds.sheet("GA")
        side = sh.view("SIDE", shape, "left_side", at=(40, 180))
        front = sh.view("FRONT", shape, "front", at=(270, 180))
        side.ground(0)
        for a, b, lab in (((0, 0, 0), (800, 0, 0), "{v:.0f}"), ((800, 0, 0), (3000, 0, 0), "{v:.0f}"),
                          ((3000, 0, 0), (4000, 0, 0), "{v:.0f}"), ((0, 0, 0), (4000, 0, 0), "LENGTH {v:.0f}")):
            side.dim(a, b, "below", lab)
        side.dim((4000, 0, 0), (4000, 0, 1800), "left", "H {v:.0f}")
        front.dim((0, -900, 0), (0, 900, 0), "below", "W {v:.0f}")
        front.dim((0, -700, 1800), (0, 700, 1800), "above", "ROOF {v:.0f}")
        ann = side.own[1:] + front.own[1:]            # the annotations (not the view boxes, not the ground)
        ann = [r for r in ann if r[3] - r[1] < 30 or r[2] - r[0] < 30]
        for a, b in itertools.combinations(ann, 2):
            self.assertFalse(Layout._hit(a, b, -0.05), f"{a} overlaps {b}")
        import matplotlib.pyplot as plt
        plt.close("all")
