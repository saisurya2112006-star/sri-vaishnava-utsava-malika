import importlib.util, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("ahobila_public_import",Path(__file__).resolve().parents[1]/"ahobila_public_import.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class AhobilaPublicImportTests(unittest.TestCase):
    def test_extracts_dated_utsavam_as_review_only(self):
        html="<html><body><h3>100 Tada Uthsavam</h3><p>Jan 11, 2027 – Dasavathara Sannidhi Srirangam</p></body></html>"
        rows=mod.parse_public_notices(html)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["date"],"2027-01-11")
        self.assertEqual(rows[0]["title"],"100 Tada Uthsavam")
        self.assertEqual(rows[0]["review_status"],"needs_review")
        self.assertFalse(rows[0]["announcement_eligible"])
    def test_ignores_undated_or_unrelated_content(self):
        html="<p>Upcoming events</p><p>January 11, 2027 general meeting</p>"
        self.assertEqual(mod.parse_public_notices(html),[])
if __name__=="__main__": unittest.main()
