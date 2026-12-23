"""Model, export and the consistency check on a tiny scene."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "cad-anything", "scripts"))
from cadanything.model import Model, Evidence
from cadanything import shapes as S
from cadanything.check import check
from cadanything.mesh import export
from cadanything.overlay import px_text


def scene(cup_z=750.0):
    m = Model("tiny")
    m.add("Table | top", S.box(1000, 600, 30, at=(0, 0, 720)), "oak", Evidence("typical", "desk height", 20))
    for x in (-450, 450):
        for y in (-250, 250):
            m.add(f"Table | leg {x} {y}", S.box(40, 40, 720, at=(x, y, 0)), "steel")
    m.add("Cup", S.cyl(40, 95, at=(0, 0, cup_z)), "ceramic_white")
    return m


class ModelCheck(unittest.TestCase):
    def test_clean_scene(self):
        r = check(scene())
        self.assertEqual(r["penetrations"], []); self.assertEqual(r["floating"], []); self.assertEqual(r["unsupported"], [])

    def test_sunken_cup(self):
        r = check(scene(cup_z=720.0))
        self.assertTrue(any("Cup" in p[:2] for p in r["penetrations"]))

    def test_floating_cup(self):
        r = check(scene(cup_z=900.0))
        self.assertIn("Cup", [o for o, _ in r["floating"]])

    def test_evidence_and_exports(self):
        m = scene()
        md = m.evidence_markdown()
        self.assertIn("| Table | typical |", md); self.assertIn("| Cup | UNTAGGED |", md)
        with tempfile.TemporaryDirectory() as d:
            for ext in ("step", "glb", "stl"):
                p = export(m, os.path.join(d, f"tiny.{ext}"))
                self.assertGreater(os.path.getsize(p), 1000)


class EdgeText(unittest.TestCase):
    def test_capped_value(self):
        self.assertEqual(px_text(25.0, 25.0, 0), ">= 25 (cap)")
        self.assertEqual(px_text(12.04, 25.0), "  12.0")


if __name__ == "__main__":
    unittest.main()
