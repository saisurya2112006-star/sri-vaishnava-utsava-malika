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
        self.assertGreaterEqual(len(self.events),61, 'The reviewed calendar must retain the original baseline records.')
        self.assertGreaterEqual(sum(e["review_status"]=="verified" for e in self.events),17)
        pending=[e for e in self.events if e["review_status"]=="needs_review"]
        self.assertTrue(all(e["identity_status"]=="needs_review" for e in pending))
        self.assertTrue(all(e["verification"]["status"]=="pending" for e in pending))

    def test_unreviewed_records_have_distinct_provisional_ids(self):
        ids=[e["event_id"] for e in self.events if e["identity_status"]=="needs_review"]
        self.assertEqual(len(ids),len(set(ids)))

    def test_every_claim_has_a_unique_id(self):
        claims=[e["claim_id"] for e in self.events]
        self.assertEqual(len(claims),len(set(claims)))

    def test_entire_legacy_dataset_passes_structural_validation(self):
        self.assertEqual(validate_dataset(self.events),[])

    def test_verified_records_have_complete_audit(self):
        approved=[e for e in self.events if e["review_status"]=="verified"]
        self.assertGreaterEqual(len(approved),17)
        for event in approved:
            self.assertTrue(event["source_url"])
            self.assertEqual(event["verification"]["status"],"verified")
            self.assertTrue(event["verification"]["verified_by"])
            self.assertTrue(event["verification"]["verified_at"])

    def test_sourced_pending_records_can_be_announced(self):
        for event in self.events:
            if event["review_status"]=="needs_review":
                result=select_announcements([event],event["date"])
                if event.get("source_url"):
                    self.assertEqual(len(result),1,msg=f"Sourced pending event was withheld: {event['title']}")
                else:
                    self.assertEqual(result,[],msg=f"Event without source was announced: {event['title']}")

if __name__=="__main__":
    unittest.main()
