import json
import tempfile
import unittest
from pathlib import Path
from festival_candidates import build_candidates, matches, validate_rule

class FestivalCandidateTests(unittest.TestCase):
    def test_location_and_panchanga_conditions_are_respected(self):
        record={"tithi_number":9,"paksha":"śukla","nakshatra_number":8,"masa_number":0,"adhika_masa":False,"location_id":"tirupati"}
        self.assertTrue(matches(record,{"tithi_number":9,"paksha":"śukla","location_ids":["tirupati"]}))
        self.assertFalse(matches(record,{"tithi_number":9,"location_ids":["ahobilam"]}))
        self.assertFalse(matches(record,{"tithi_number":10}))

    def test_candidate_is_always_review_only(self):
        rule={"rule_id":"test-rule","title":"Test observance","event_type":"Jayanthi","category":"Sampradaya","authority":"Test authority","source_url":"https://example.org/calendar","source_label":"Test calendar","region":"Andhra Pradesh","condition":{"tithi_number":9,"location_ids":["tirupati"]},"review_status":"verified"}
        record={"civil_date":"2027-01-01","location_id":"tirupati","tithi_number":9,"paksha":"śukla","nakshatra_number":8,"masa_number":0,"adhika_masa":False}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"snapshot.json"
            p.write_text(json.dumps({"records":[record]}),encoding="utf-8")
            candidates=build_candidates({"rules":[rule]},[p])
        self.assertEqual(len(candidates),1)
        self.assertEqual(candidates[0]["review_status"],"needs_review")
        self.assertFalse(candidates[0]["announcement_eligible"])

    def test_missing_source_rejected(self):
        self.assertIn("missing_or_invalid:source_url",validate_rule({"rule_id":"bad"}))

if __name__=="__main__":
    unittest.main()
