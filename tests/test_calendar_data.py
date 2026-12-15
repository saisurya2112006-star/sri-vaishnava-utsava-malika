import json
import unittest
from pathlib import Path
from event_logic import select_announcements,validate_dataset

ROOT=Path(__file__).resolve().parents[1]

class LegacyCalendarSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload=json.loads((ROOT/"events.json").read_text(encoding="utf-8"))
        cls.events=cls.payload["events"]

    def test_all_legacy_records_are_present_and_unverified(self):
        self.assertEqual(len(self.events),52)
        self.assertTrue(all(e["review_status"]=="needs_review" for e in self.events))
        self.assertTrue(all(e["identity_status"]=="needs_review" for e in self.events))
        self.assertTrue(all(e["verification"]["status"]=="pending" for e in self.events))

    def test_unreviewed_records_have_distinct_provisional_ids(self):
        ids=[e["event_id"] for e in self.events]
        self.assertEqual(len(ids),len(set(ids)))

    def test_every_claim_has_a_unique_id(self):
        claims=[e["claim_id"] for e in self.events]
        self.assertEqual(len(claims),len(set(claims)))

    def test_entire_legacy_dataset_passes_structural_validation(self):
        self.assertEqual(validate_dataset(self.events),[])

    def test_no_legacy_record_can_be_announced(self):
        dates={e["date"] for e in self.events}
        for day in dates:
            self.assertEqual(select_announcements(self.events,day),[],msg=f"Unexpected eligible event on {day}")

if __name__=="__main__":
    unittest.main()
