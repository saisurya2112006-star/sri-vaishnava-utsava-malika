import importlib.util, unittest
from pathlib import Path
spec=importlib.util.spec_from_file_location("parakala_import",Path(__file__).resolve().parents[1]/"parakala_import.py")
mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
class ParakalaParserTests(unittest.TestCase):
    def test_extracts_only_mutt_observances(self):
        html=(Path(__file__).parent/"fixtures"/"parakala_sample.html").read_text(encoding="utf-8")
        rows=mod.parse_page(html,city_key="warangal",city_label="Warangal, Telangana, India",page_url="https://www.mypanchang.com/parakala?locid=1252948&yr=2027")
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[0]["date"],"2027-05-04")
        self.assertTrue(all(x["review_status"]=="needs_review" for x in rows))
        self.assertTrue(all(x["announcement_eligible"] is False for x in rows))
    def test_parses_official_mutt_date_table_as_review_only(self):
        html='<table><tr><th>Tirunakshatra</th><th>Acharyan Name</th><th>Aradhana</th></tr><tr><td>11 Jan 2027</td><td>Ghantavatara</td><td>21 Jul 2026</td></tr></table>'
        rows=mod.parse_official_dates(html,"https://www.parakalamatham.org/thirunakshatra-aradhana-dates-india/")
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["date"],"2027-01-11")
        self.assertEqual(rows[0]["title"],"Ghantavatara Thirunakshatram")
        self.assertFalse(rows[0]["announcement_eligible"])
    def test_rejects_general_festival(self):
        html='<a href="/x">May 14, 2027 Friday Ekadashi</a>'
        self.assertEqual(mod.parse_page(html,city_key="w",city_label="Warangal",page_url="https://example.com"),[])
if __name__=="__main__": unittest.main()
