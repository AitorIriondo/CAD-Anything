"""Known-size scaling: a synthetic scene whose true scale is known."""
import os, sys, unittest
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "cad-anything", "scripts"))
from cadanything.knownsize import Ref, scale_from, Catalogue, check_holdouts

TRUE = 1234.0          # mm per model unit


def meas(key, noise=0.0, cat=Catalogue.default()):
    return cat[key]["value"] / TRUE * (1 + noise)


class KnownSize(unittest.TestCase):
    def test_recovers_scale_and_flags_a_wrong_identification(self):
        refs = [Ref("door_leaf_height", meas("door_leaf_height", 0.01), "door"),
                Ref("desk_height", meas("desk_height", -0.015), "desk"),
                Ref("a4_long", meas("a4_long", 0.004), "sheet"),
                Ref("eur_pallet_length", meas("eur_pallet_length", 0.002), "pallet"),
                Ref("monitor_24_width", meas("monitor_27_width"), "a 27 in monitor taken for a 24 in"),
                Ref("chair_seat_height", meas("chair_seat_height", 0.02), "chair", holdout=True)]
        r = scale_from(refs)
        self.assertLess(abs(r.scale / TRUE - 1), 0.01)
        self.assertEqual([x.ref.label for x in r.outliers], ["a 27 in monitor taken for a 24 in"])
        self.assertTrue(r.passed)
        self.assertIn("Hold-out checks", r.markdown())

    def test_holdout_fails_when_wrong(self):
        refs = [Ref("a4_long", meas("a4_long")), Ref("id_card_width", meas("id_card_width")),
                Ref("door_leaf_height", meas("door_leaf_height") * 1.3, "wrong door", holdout=True)]
        r = scale_from(refs)
        self.assertFalse(r.passed)

    def test_uncertainty_shrinks_with_more_references(self):
        one = scale_from([Ref("door_leaf_height", meas("door_leaf_height"))])
        many = scale_from([Ref(k, meas(k)) for k in ("door_leaf_height", "desk_height", "counter_height", "chair_seat_height")])
        self.assertLess(many.rel_sigma, one.rel_sigma)

    def test_custom_size(self):
        r = scale_from([Ref("stated", 2.0, "sofa length from the text", value=2200.0)])
        self.assertAlmostEqual(r.scale, 1100.0, 6)


    def test_check_holdouts_from_another_solver(self):
        r = check_holdouts({"us_wall_plate_height": (114.9, "wall plate"), "ceiling_height_us_9ft": 2741,
                            "sticky_pad_side": 118}, rel_sigma=0.01)
        ok = {row.ref.key: row.ok for row in r.checks}
        self.assertTrue(ok["us_wall_plate_height"]); self.assertTrue(ok["ceiling_height_us_9ft"])
        self.assertFalse(ok["sticky_pad_side"]); self.assertFalse(r.passed)
        md = r.markdown()
        self.assertIn("wall plate: measured 115 mm, known 114.3 mm -> **passes**", md)
        self.assertIn("**FAILS**", md)
        # the widening by two sigmas of the solver's scale, as for the hold-outs of scale_from
        self.assertFalse(check_holdouts({"a4_long": 300.5}).passed)
        self.assertTrue(check_holdouts({"a4_long": 300.5}, rel_sigma=0.01).passed)

    def test_new_catalogue_entries_have_sources(self):
        cat = Catalogue.default()
        for k in ("us_wall_plate_height", "us_wall_plate_1gang_width", "us_wall_plate_2gang_width", "keyboard_104_width",
                  "macbook_pro_15_width", "macbook_pro_16_width", "ceiling_height_us_8ft", "ceiling_height_us_9ft",
                  "ceiling_height_us_10ft", "sticky_pad_side"):
            it = cat[k]
            self.assertTrue(it["source"]); self.assertLessEqual(it["lo"], it["value"]); self.assertLessEqual(it["value"], it["hi"])


if __name__ == "__main__":
    unittest.main()
