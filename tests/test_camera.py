"""Camera and photo metrology on synthetic cameras with known answers."""
import math, os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "cad-anything", "scripts"))
from cadanything.camera import Camera, vp_from_lines, calibrate_two_vps, pitch_roll_from_verticals, horizon_pitch

W, H, F = 3000, 2000, 1800.0


class CameraTest(unittest.TestCase):
    def test_project_ray_roundtrip(self):
        c = Camera.look((100, -3000, 1450), 12, -9, F, W, H, roll_deg=3)
        p = np.array([400.0, 200.0, 750.0])
        u, v = c.project(p)
        d = c.ray(u, v)
        q = c.pos + d * np.linalg.norm(p - c.pos)
        self.assertLess(np.linalg.norm(q - p), 1e-6)

    def test_angles(self):
        for hd, pt, rl in ((0, 0, 0), (30, -19, 0), (-120, 8, 4), (175, -35, -6)):
            h2, p2, r2 = Camera.look((0, 0, 1500), hd, pt, F, W, H, rl).angles()
            self.assertAlmostEqual(((h2 - hd + 180) % 360) - 180, 0, 6); self.assertAlmostEqual(p2, pt, 6); self.assertAlmostEqual(r2, rl, 6)

    def test_roll_sign(self):
        c = Camera.look((0, 0, 1500), 0, 0, F, W, H, 5)
        u1, v1 = c.project((1000, 5000, 1500)); u0, v0 = c.project((-1000, 5000, 1500))
        self.assertLess(v1, v0)           # camera turned clockwise: the scene's right side rises in the image

    def test_verticals_level_camera(self):
        c = Camera.look((0, 0, 1600), 0, 0, F, W, H, 3)
        segs = [c.project([(x, 4000, 0), (x, 4000, 2000)]) for x in (-1500, 1200)]
        p, r = pitch_roll_from_verticals(segs, F, W, H)
        self.assertAlmostEqual(p, 0, delta=0.05); self.assertAlmostEqual(r, 3, delta=0.05)

    def test_ground_point_and_height(self):
        c = Camera.look((0, 0, 1710), 30, -19, F, W, H)
        u, v = c.project((1000, 1600, 0)); x, y = c.ground_point(u, v, 0)
        self.assertAlmostEqual(x, 1000, 6); self.assertAlmostEqual(y, 1600, 6)
        ut, vt = c.project((1000, 1600, 750)); _, _, z = c.height_at(u, v, vt, 0, u_top=ut)
        self.assertAlmostEqual(z, 750, 3)

    def test_two_vanishing_points(self):
        c = Camera.look((0, 0, 1600), 25, -12, F, W, H, 2)
        A = [[(x, 4000 + k * 900, z), (x + 3000, 4000 + k * 900, z)] for k, (x, z) in enumerate(((-2000, 0), (-1500, 2400), (-2500, 800)))]
        B = [[(x, 2000, z), (x, 6000, z)] for x, z in ((2500, 0), (3000, 2400), (-2500, 1200))]
        r = calibrate_two_vps(vp_from_lines([c.project(a) for a in A]), vp_from_lines([c.project(b) for b in B]), W, H)
        self.assertAlmostEqual(r["f"], F, delta=1); self.assertAlmostEqual(r["pitch"], -12, delta=0.05)

    def test_verticals(self):
        c = Camera.look((0, 0, 1600), 10, -15, F, W, H, 3)
        segs = [c.project([(x, y, 0), (x, y, 2000)]) for x, y in ((-1500, 4000), (1200, 3500), (2500, 6000))]
        p, r = pitch_roll_from_verticals(segs, F, W, H)
        self.assertAlmostEqual(p, -15, delta=0.05); self.assertAlmostEqual(r, 3, delta=0.05)

    def test_horizon(self):
        c = Camera.look((0, 0, 1600), 0, -7, F, W, H)
        u, v = c.project((0, 1e9, 1600))
        self.assertAlmostEqual(horizon_pitch(v, F, H), -7, 4)

    def test_fit(self):
        true = Camera.look((300, -3500, 1450), 5, -8, F, W, H, 1.5)
        X = np.array([(x, y, z) for x in (-800, 0, 900) for y in (0, 600) for z in (0, 750, 1500)], float)
        U = true.project(X) + np.random.default_rng(1).normal(0, 0.7, (len(X), 2))
        c, rms = Camera.fit(true.with_(pos=(500, -3200, 1300), f=1600, heading_deg=0, pitch_deg=-4), X, U)
        self.assertLess(rms, 1.5); self.assertAlmostEqual(c.f, F, delta=40); self.assertLess(np.linalg.norm(c.pos - true.pos), 60)


    def test_ground_point_clip(self):
        c = Camera.look((0, 0, 1500), 0, -10, F, W, H)
        with self.assertRaises(ValueError):
            c.ground_point(W / 2, 10, 0)                  # above the horizon: the ray never meets the floor
        x, y = c.ground_point(W / 2, 10, 0, clip=1e5)      # inside an optimizer: a far, finite point instead
        self.assertTrue(np.isfinite([x, y]).all()); self.assertTrue(5e4 < math.hypot(x, y) <= 1e5)   # 1e5 mm along the ray
        u, v = c.project((300, 4000, 0))
        self.assertEqual(c.ground_point(u, v, 0, clip=1e5), c.ground_point(u, v, 0))   # a normal ray is unchanged


if __name__ == "__main__":
    unittest.main()
