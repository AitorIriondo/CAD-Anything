"""The environment check runs, finds the required packages of this environment and formats its table."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "skills", "cad-anything", "scripts"))
from cadanything import doctor


class DoctorTest(unittest.TestCase):
    def test_required_items_pass_here(self):
        rows, n_req = doctor.run(quick=True)
        req = rows[:n_req]
        self.assertTrue(any(r[0] == "cadquery" for r in req))
        failed = [r for r in req if r[1] != doctor.OK]
        self.assertEqual(failed, [], failed)

    def test_kernel_probe(self):
        name, status, info, fix = doctor.check_kernel()
        self.assertEqual(status, doctor.OK, info)

    def test_table_and_exit_code(self):
        rows = [("a", doctor.OK, "1.0", ""), ("b", doctor.MISSING, "", "pip install b")]
        txt = doctor.format_table(rows)
        self.assertIn("-> pip install b", txt)
        self.assertNotIn("-> \n", txt)

    def test_version_compare(self):
        self.assertLess(doctor._ver_tuple("2.3.1"), doctor._ver_tuple("2.4"))
        self.assertGreaterEqual(doctor._ver_tuple("2.8.0"), doctor._ver_tuple("2.4"))

    def test_pdf_extra_is_optional(self):
        rows = doctor.check_optional_modules()
        pdf = [r for r in rows if r[0].startswith("pypdfium2")]
        self.assertEqual(len(pdf), 1)
        self.assertIn(pdf[0][1], (doctor.OK, doctor.OPTIONAL))
        if pdf[0][1] == doctor.OPTIONAL:
            self.assertIn("cad-anything[pdf]", pdf[0][3])
        rows_req, n_req = doctor.run(quick=True)
        self.assertNotIn(pdf[0][0], [r[0] for r in rows_req[:n_req]])     # never a required item


if __name__ == "__main__":
    unittest.main()
