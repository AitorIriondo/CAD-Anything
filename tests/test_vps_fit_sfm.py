"""Vanishing points, lens distortion, silhouette pose fits, star bases and structure-from-motion helpers, on synthetic
data with known answers."""
import json, math, os, sys, tempfile, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "cad-anything", "scripts"))
from cadanything.camera import Camera
from cadanything import vps, fit, sfm

W, H, F = 3000, 2000, 1800.0


def vp_px(cam, d):
    """Image point of the world direction d."""
    q = cam.R @ np.asarray(d, float)
    return np.array([cam.f * q[0] / q[2] + cam.cx, cam.f * q[1] / q[2] + cam.cy])


def segs_to(vp, n, rng, length=120.0):
    """n segments whose lines pass through vp, scattered over the image."""
    out = []
    for _ in range(n):
        p = rng.uniform((200, 200), (W - 200, H - 200))
        d = (vp - p) / np.linalg.norm(vp - p)
        out.append(np.r_[p, p + length * d])
    return np.array(out)


class VanishingPoints(unittest.TestCase):
    def test_ransac_finds_the_strongest_direction(self):
        rng = np.random.default_rng(3)
        a, b = np.array([5200.0, 900.0]), np.array([-1800.0, 1100.0])
        S = np.vstack([segs_to(a, 80, rng), segs_to(b, 40, rng), rng.uniform(0, 2000, (30, 4))])
        v, inl, sc = vps.ransac_vp(S, iters=2000, tol_deg=0.5)
        self.assertLess(np.linalg.norm(v[:2] / v[2] - a), 5.0)
        self.assertGreaterEqual(inl[:80].sum(), 78)
        self.assertLessEqual(inl[80:120].sum(), 2)
        v2, _, _ = vps.ransac_vp(S[~inl], iters=2000, tol_deg=0.5)       # then the next one
        self.assertLess(np.linalg.norm(v2[:2] / v2[2] - b), 5.0)

    def test_segments_and_find_vps_on_a_drawn_image(self):
        import cv2
        img = np.full((800, 1200), 30, np.uint8)
        vp = np.array([2400.0, 380.0])
        for y in np.linspace(80, 720, 14):              # lines converging to a point right of the image
            d = (vp - (100, y)); d /= np.linalg.norm(d)
            p1 = np.array([100, y]) + 900 * d
            cv2.line(img, (100, int(round(y))), tuple(int(round(c)) for c in p1), 230, 3, cv2.LINE_AA)
        self.assertGreater(len(vps.segments(img, 40)), 10)
        q = vps.find_vps(img, n=1, k=1.0, min_len=40, tol_deg=0.6)[0]
        self.assertLess(np.linalg.norm(np.array(q["vp"]) - vp), 60)
        h = np.array(q["homog"])
        self.assertLess(np.linalg.norm(h[:2] / h[2] - vp), 60)          # homog is in full-size pixels too

    def test_principal_row_focal_and_camera(self):
        cam = Camera.look((0, 0, 1400), 28, -7, 5300.0, 7008, 4672)
        cam = Camera(cam.pos, cam.R, cam.f, cam.w, cam.h, cx=cam.w / 2, cy=2040.0)   # verticals straightened: cy moved
        vx, vy, vz = (vp_px(cam, d) for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
        cy, f = vps.principal_row_and_focal(vx, vy, vz, cam.w, cam.h, f0=5000)
        self.assertAlmostEqual(cy, 2040.0, delta=1.0)
        self.assertAlmostEqual(f, 5300.0, delta=2.0)
        c2 = vps.camera_from_vps(vx, vy, f, cam.w, cam.h, height=1400, cy=cy)
        P = np.array([[3000.0, 2000, 0], [5000, -1000, 750], [8000, 4000, 2500]])
        self.assertLess(np.abs(c2.project(P) - cam.project(P)).max(), 1.5)

    def test_k1_from_lines(self):
        rng = np.random.default_rng(5)
        c = np.array([W / 2, H / 2]); R = math.hypot(W, H) / 2; k1 = -0.06

        def distort(p):                                 # inverse of the division model, by fixed-point iteration
            q = p.copy()
            for _ in range(60):
                r2 = (((q - c) / R) ** 2).sum(1, keepdims=True)
                q = c + (p - c) * (1 + k1 * r2)
            return q
        S = np.vstack([segs_to(v, 60, rng, 90) for v in (np.array([9000.0, 900]), np.array([-6000.0, 1100]),
                                                        np.array([1600.0, -40000]))])
        D = np.c_[distort(S[:, :2]), distort(S[:, 2:])]
        np.testing.assert_allclose(vps.undistort_points(D[:, :2], k1, c, R), S[:, :2], atol=1e-6)
        right, _ = vps.line_support(D, k1, c, R, iters=800)
        none, _ = vps.line_support(D, 0.0, c, R, iters=800)
        self.assertGreater(right, 1.1 * none)


class PoseFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from cadanything import shapes as S
        cls.cam = Camera.look((0, 0, 1400), 0, -20, 1200.0, 1600, 1200)
        cls.parts = [("body", S.bx(-300, 300, -200, 200, 0, 700), "m"), ("arm", S.bx(250, 300, -200, 650, 0, 700), "m")]
        cls.VF = fit.mesh_of(cls.parts)
        cls.truth = (150.0, 4200.0, 25.0)
        cls.mask = fit.silhouette(*cls.VF, cls.cam, *cls.truth[:2], 0.0, cls.truth[2], (1200, 1600), 1.0)

    def test_recovers_place_and_turn(self):
        x, y, yaw, iou, iou0 = fit.fit_pose(self.parts, self.mask, self.cam, 0.0, 4450.0, 10.0, k=1.0, V_F=self.VF,
                                            steps=((100, 8), (40, 3), (10, 1)))
        self.assertGreater(iou, 0.95)
        self.assertGreater(iou, iou0)
        self.assertLess(math.hypot(x - 150, y - 4200), 40)
        self.assertLess(abs(yaw - 25), 3)
        self.assertGreater(fit.iou_at(self.VF, self.mask, self.cam, *self.truth, k=1 / 2), 0.97)
        holes = fit.silhouette(*self.VF, self.cam, *self.truth[:2], 0.0, self.truth[2], (1200, 1600), 1.0, fill="evenodd")
        self.assertLess(holes.sum(), 0.9 * self.mask.sum())     # the old single fillPoly: overlapping faces cancel

    def test_ignore_hidden_part(self):
        hide = np.zeros_like(self.mask); hide[:, :800] = True       # something in front covers the left half
        seen = self.mask & ~hide
        plain = fit.iou_at(self.VF, seen, self.cam, *self.truth, k=1 / 2)
        kind = fit.iou_at(self.VF, seen, self.cam, *self.truth, k=1 / 2, ignore=hide)
        self.assertGreater(kind, 0.95)
        self.assertGreater(kind, plain + 0.1)

    def test_nothing_behind_the_camera(self):
        s = fit.silhouette(*self.VF, self.cam, 0.0, -3000.0, 0.0, 0.0, (1200, 1600), 1.0)
        self.assertEqual(s.sum(), 0)


class StarBase(unittest.TestCase):
    def test_casters_and_star(self):
        import cv2
        cam = Camera.look((0, 0, 1400), 0, -25, 1500.0, 2000, 1500)
        c_true, turn, R = np.array([200.0, 3500.0]), 17.0, 320.0
        ang = np.radians(turn + 72 * np.arange(5))
        C = np.c_[c_true[0] + R * np.cos(ang), c_true[1] + R * np.sin(ang), np.zeros(5)]
        uv = cam.project(C)
        mask = np.zeros((1500, 2000), bool)
        top = cam.project([[c_true[0], c_true[1], 1000.0]])[0]
        hub = cam.project([[c_true[0], c_true[1], 100.0]])[0]
        cv2.rectangle(mask.view(np.uint8), (int(top[0] - 60), int(top[1])), (int(top[0] + 60), int(hub[1])), 1, -1)
        for p in uv:                                     # a spoke to every caster, and the caster wheel at its end
            cv2.line(mask.view(np.uint8), tuple(int(v) for v in hub), tuple(int(v) for v in p - (0, 8)), 1, 4)
            cv2.circle(mask.view(np.uint8), (int(p[0]), int(p[1] - 8)), 8, 1, -1)
        pts = fit.caster_points(mask)                    # the casters in the outline's bottom band: the near ones
        self.assertGreaterEqual(len(pts), 3)
        for p in pts:
            self.assertLess(np.min(np.linalg.norm(uv - p, axis=1)), 3)
        fw = cam.R[2]
        front = sorted(pts, key=lambda p: -p[1])[:3]
        c0, how = fit.base_centre(front, cam, fw, R=R)
        self.assertLess(np.linalg.norm(c0 - c_true), 80)
        c, t, rms = fit.fit_star(uv[np.argsort(-uv[:, 1])[:4]], cam, c0, R=R)   # four casters seen
        self.assertLess(np.linalg.norm(c - c_true), 15)
        self.assertLess(abs(((t - turn + 36) % 72) - 36), 1.5)
        self.assertLess(rms, 2.0)


class StructureFromMotion(unittest.TestCase):
    def test_fit_plane(self):
        rng = np.random.default_rng(2)
        n_true = np.array([0.1, -0.2, 1.0]); n_true /= np.linalg.norm(n_true)
        e1 = np.cross(n_true, [1, 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(n_true, e1)
        P = (rng.uniform(-5, 5, (400, 1)) * e1 + rng.uniform(-5, 5, (400, 1)) * e2 + 2 * n_true
             + rng.normal(0, 0.005, (400, 1)) * n_true)
        P = np.vstack([P, rng.uniform(-5, 5, (100, 3))])
        n, c, inl = sfm.fit_plane(P, tol=0.03)
        self.assertGreater(abs(n @ n_true), math.cos(math.radians(0.3)))
        self.assertAlmostEqual(c @ n_true, 2.0, delta=0.01)
        self.assertGreaterEqual(inl[:400].sum(), 395)

    def test_dominant_vertical_plane(self):
        rng = np.random.default_rng(4)
        wall = np.c_[rng.uniform(-4, 4, 300), np.full(300, 3.0) + rng.normal(0, 0.01, 300), rng.uniform(0, 2.5, 300)]
        side = np.c_[np.full(120, -2.0), rng.uniform(-3, 3, 120), rng.uniform(0, 2.5, 120)]
        floor = np.c_[rng.uniform(-4, 4, 500), rng.uniform(-3, 3, 500), rng.normal(0, 0.01, 500)]
        nn, k = sfm.dominant_vertical_plane(np.vstack([wall, side, floor]), (0, 0, 1), tol=0.05, iters=1500)
        self.assertGreater(abs(nn[1]), 0.999)          # the biggest wall, not the floor or the smaller wall
        self.assertGreaterEqual(k, 290)

    def _scene(self, d):
        R0 = Camera.look((0, 0, 0), 0, 0, 500, 640, 480).R
        # world points: a near box face and a far wall behind it, seen by one camera at the origin looking along +y
        near = np.array([[x, 2.0, z] for x in np.linspace(-0.3, 0.3, 7) for z in np.linspace(-0.3, 0.3, 7)])
        far = near * (6.0 / 2.0)                        # the same pixels, three times as far: hidden behind the box
        X = np.vstack([near, far])
        np.savez_compressed(d / "sfm.npz", frames=np.array([12]), R=np.array([R0]), t=np.zeros((1, 3)), X=X,
                            rgb=np.zeros((len(X), 3)), err=np.zeros(len(X)), track=np.full(len(X), 3),
                            params=np.array([500.0, 320.0, 240.0, 0.0]), size=np.array([640, 480]), scale=0.5,
                            model="SIMPLE_RADIAL")
        return sfm.SfM(d / "sfm.npz"), len(near)

    def test_sfm_visible_and_masks(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            s, n_near = self._scene(d)
            self.assertEqual(s.index(12), 0)
            np.testing.assert_allclose(s.centre(0), 0, atol=1e-12)
            uv, z = s.project(0, s.X[:1])
            self.assertAlmostEqual(z[0], 2.0)
            vis, uv, z = s.visible(0)
            self.assertEqual(sorted(vis.tolist()), list(range(n_near)))   # the far points are behind the near ones
            box = [100, 100, 540, 380]
            (d / "sam3_f0012.json").write_text(json.dumps({"box face": [{"score": 0.9, "box": box, "area": 1,
                                                          "contours": [[[100, 100], [540, 100], [540, 380], [100, 380]]]}],
                                                           "weak": [{"score": 0.2, "box": box, "area": 1,
                                                                     "contours": [[[0, 0], [639, 0], [639, 479]]]}]}))
            M = sfm.sam3_masks(d / "sam3_f0012.json", (480, 640))
            self.assertTrue(M["box face"][0][1][240, 320]); self.assertFalse(M["box face"][0][1][10, 10])
            pts = sfm.points_in_masks(s, [12], lambda fr: sfm.sam3_masks(d / f"sam3_f{fr:04d}.json", (480, 640)))
            self.assertEqual(pts["box face"], list(range(n_near)))
            self.assertNotIn("weak", pts)

    def test_video_frames(self):
        import cv2
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            vw = cv2.VideoWriter(str(d / "v.avi"), cv2.VideoWriter_fourcc(*"MJPG"), 10, (160, 120))
            for i in range(10):
                vw.write(np.full((120, 160, 3), i * 20, np.uint8))
            vw.release()
            out, n, total = sfm.video_frames(d / "v.avi", d / "frames", step=3, scale=0.5)
            self.assertEqual((n, total), (4, 10))
            self.assertEqual(sorted(p.name for p in out.glob("*.jpg")), ["f0000.jpg", "f0003.jpg", "f0006.jpg", "f0009.jpg"])
            self.assertEqual(cv2.imread(str(out / "f0003.jpg")).shape, (60, 80, 3))


if __name__ == "__main__":
    unittest.main()
