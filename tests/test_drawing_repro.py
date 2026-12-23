"""Drawings are reproducible: the same model gives the same PDF bytes, and the title-block date can be fixed."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "cad-anything", "scripts"))
from cadanything.model import Model
from cadanything import shapes as S
from cadanything.drawing import draw, sheet_date


class DrawingRepro(unittest.TestCase):
    def test_same_bytes_twice(self):
        m = Model("block")
        m.add("Block | body", S.box(120, 80, 40), "oak")
        m.add("Block | peg", S.cyl(10, 30, at=(0, 0, 40)), "oak")
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.pdf"), os.path.join(d, "b.pdf")
            draw(m, a, title="Block", number="T-001", date="2026-12-23")
            draw(m, b, title="Block", number="T-001", date="2026-12-23")
            with open(a, "rb") as fa, open(b, "rb") as fb:
                da, db = fa.read(), fb.read()
        self.assertNotIn(b"/CreationDate", da)
        self.assertEqual(da, db)

    def test_sheet_date(self):
        old = os.environ.pop("SOURCE_DATE_EPOCH", None)
        try:
            self.assertEqual(sheet_date("2026-12-23"), "2026-12-23")
            os.environ["SOURCE_DATE_EPOCH"] = "1766448000"          # 2025-12-23 00:00 UTC
            self.assertEqual(sheet_date("2026-12-23"), "2025-12-23")
        finally:
            os.environ.pop("SOURCE_DATE_EPOCH", None)
            if old is not None:
                os.environ["SOURCE_DATE_EPOCH"] = old


if __name__ == "__main__":
    unittest.main()
