import unicodedata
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

    def test_requested_2027_alvar_and_acharya_dates_are_verified(self):
        ids={"svm-event-ee406406","svm-event-9738cc76","svm-event-3172ae76","svm-event-f492a84c","svm-event-b4eeeaef","svm-event-7ce3a51c","svm-event-andal-2027-08-05","svm-event-88f79437","svm-event-859f4a3e","svm-event-d7a1d47d","svm-event-faced002","svm-event-3994d768","svm-event-thondaradippodi-2027-12-26","svm-event-e48e5a96","svm-event-13e1d5bb","svm-event-0b2befc8"}
        by_id={e["event_id"]:e for e in self.events}
        self.assertTrue(ids.issubset(by_id))
        for event_id in ids:self.assertEqual(by_id[event_id]["review_status"],"verified",msg=event_id)

    def test_requested_avatar_dates_verified_and_four_pending(self):
        ids={"svm-avatar-rama-navami-2027","svm-pending-20270518-060","svm-avatar-krishna-jayanti-2027","svm-avatar-vamana-jayanti-2027"}
        by_id={e["event_id"]:e for e in self.events}
        self.assertTrue(ids.issubset(by_id))
        for event_id in ids:self.assertEqual(by_id[event_id]["review_status"],"verified")
        rules=json.loads((ROOT/"festival_rules.json").read_text(encoding="utf-8"))
        for rule_id in ("matsya-jayanti","kurma-jayanti","hayagriva-jayanti","varaha-jayanti"):
            rule=next(r for r in rules["rules"] if r["rule_id"]==rule_id)
            self.assertEqual(rule["review_status"],"needs_review")
        for e in self.events:
            title=unicodedata.normalize("NFKD",e.get("title","")).encode("ascii","ignore").decode().lower()
            if any(token in title for token in ("matsya","kurma","hayagriva","varaha")):self.assertEqual(e["review_status"],"needs_review")

    def test_andavan_january_fifth_highlight_is_merged_without_duplicates(self):
        url="https://www.andavan.org/srivaishnavacalendar/"
        for event_id in ("svm-event-ee406406","svm-event-periyanambi-2027"):
            e=next(x for x in self.events if x["event_id"]==event_id)
            self.assertEqual(e["date"],"2027-01-05")
            self.assertEqual(e["review_status"],"verified")
            self.assertTrue(any(s.get("source_url")==url for s in e.get("sources",[])))

    def test_sourced_pending_records_are_eligible_without_manual_approval(self):
        for event in self.events:
            if event["review_status"]=="needs_review":
                result=select_announcements([event],event["date"])
                if event["source_url"]:
                    self.assertEqual(len(result),1,msg=f"Sourced event was withheld: {event['title']}")
                else:
                    self.assertEqual(result,[],msg=f"Event without a source was announced: {event['title']}")

if __name__=="__main__":
    unittest.main()
