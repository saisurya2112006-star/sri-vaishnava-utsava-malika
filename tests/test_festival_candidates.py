import json
import tempfile
import unittest
from pathlib import Path
from festival_candidates import build_candidates, matches, validate_rule

ROOT = Path(__file__).resolve().parents[1]

class FestivalCandidateTests(unittest.TestCase):
    def test_location_and_panchanga_conditions_are_respected(self):
        record={"tithi_number":9,"paksha":"śukla","nakshatra_number":8,"masa_number":0,"adhika_masa":False,"location_id":"tirupati"}
        self.assertTrue(matches(record,{"tithi_number":9,"paksha":"śukla","location_ids":["tirupati"]}))
        self.assertFalse(matches(record,{"tithi_number":9,"location_ids":["ahobilam"]}))
        self.assertFalse(matches(record,{"tithi_number":10}))
        self.assertTrue(matches({**record,"tamil_month":"Chithirai"},{"tamil_month":"Chithirai","nakshatra_number":8}))
        self.assertFalse(matches({**record,"tamil_month":"Vaikasi"},{"tamil_month":"Chithirai"}))

    def test_candidate_is_always_review_only(self):
        rule={"rule_id":"test-rule","title":"Test observance","event_type":"Jayanthi","category":"Sampradaya","authority":"Test authority","source_url":"https://example.org/calendar","source_label":"Test calendar","region":"Andhra Pradesh","condition":{"tithi_number":9,"location_ids":["tirupati"]},"review_status":"verified"}
        record={"civil_date":"2027-01-01","location_id":"tirupati","tithi_number":9,"paksha":"śukla","nakshatra_number":8,"masa_number":0,"adhika_masa":False,"tamil_month":"Chithirai"}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"snapshot.json"
            p.write_text(json.dumps({"records":[record]}),encoding="utf-8")
            candidates=build_candidates({"rules":[rule]},[p])
        self.assertEqual(len(candidates),1)
        self.assertEqual(candidates[0]["review_status"],"needs_review")
        self.assertFalse(candidates[0]["announcement_eligible"])
        self.assertEqual(candidates[0]["panchanga_reference"]["tamil_month"],"Chithirai")

    def test_skipped_tithi_between_sunrises_is_retained_for_review(self):
        rule={"rule_id":"skipped-tithi","title":"Varaha Jayanti","event_type":"Avatar Jayanti","category":"Avatar","authority":"Test authority","source_url":"https://example.org/calendar","source_label":"Test calendar","region":"Andhra Pradesh","condition":{"tithi_number":3,"paksha":"śukla","masa_number":5,"adhika_masa":False,"allow_skipped_tithi":True},"review_status":"needs_review"}
        records=[
            {"civil_date":"2027-08-04","location_id":"tirupati","tithi_number":2,"paksha":"śukla","nakshatra_number":10,"masa_number":5,"adhika_masa":False,"tamil_month":"Aadi"},
            {"civil_date":"2027-08-05","location_id":"tirupati","tithi_number":4,"paksha":"śukla","nakshatra_number":11,"masa_number":5,"adhika_masa":False,"tamil_month":"Aadi"}
        ]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"snapshot.json"
            p.write_text(json.dumps({"records":records}),encoding="utf-8")
            candidates=build_candidates({"rules":[rule]},[p],year=2027)
        self.assertEqual(len(candidates),1)
        self.assertEqual(candidates[0]["date"],"2027-08-04")
        self.assertEqual(candidates[0]["tithi_selection"],"target_tithi_skipped_between_successive_sunrises")
        self.assertEqual(candidates[0]["review_status"],"needs_review")
        self.assertFalse(candidates[0]["announcement_eligible"])

    def test_avatar_skipped_tithi_flags_are_in_conditions(self):
        rules=json.loads((ROOT/"festival_rules.json").read_text(encoding="utf-8"))["rules"]
        required={"krishna-jayanti","narasimha-jayanti","varaha-jayanti","vamana-jayanti"}
        for rule in rules:
            if rule["rule_id"] in required:
                self.assertTrue(rule["condition"].get("allow_skipped_tithi"),rule["rule_id"])

    def test_missing_source_rejected(self):
        self.assertIn("missing_or_invalid:source_url",validate_rule({"rule_id":"bad"}))

    def test_year_filter_limits_candidates(self):
        rule={"rule_id":"year-rule","title":"Year test","event_type":"Test","category":"Test","authority":"Test","source_url":"https://example.org","source_label":"Test","region":"India","condition":{"tithi_number":9},"review_status":"needs_review"}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"snapshot.json"
            p.write_text(json.dumps({"records":[
                {"civil_date":"2027-01-01","location_id":"x","tithi_number":9},
                {"civil_date":"2028-01-01","location_id":"x","tithi_number":9}
            ]}),encoding="utf-8")
            found=build_candidates({"rules":[rule]},[p],year=2027)
        self.assertEqual([item["date"] for item in found],["2027-01-01"])

if __name__=="__main__":
    unittest.main()
