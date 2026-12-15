import unittest
from event_logic import announcement_key, is_excluded, select_announcements, validate_event

def ev(event_id, title, date="2027-05-10", **kw):
    item = {
        "event_id": event_id, "claim_id": "claim-" + event_id + title[:4],
        "date": date, "title": title, "canonical_name": "Canonical " + event_id,
        "category": "Ācārya Thirunakṣatram", "source": "Authority calendar",
        "review_status": "verified", "date_basis": "source_published_civil_date",
        "region": "Andhra Pradesh", "relationship": {"type": "standalone", "parent_event_id": None}
    }
    item.update(kw)
    return item

class EventIdentityTests(unittest.TestCase):
    def test_aliases_same_identity_and_date_group(self):
        a = ev("ramanuja", "Bhagavad Ramanuja Thirunakshatram")
        b = ev("ramanuja", "Ramanuja Thirunakshatram — Matham listing", source="Matham calendar")
        result = select_announcements([a, b], "2027-05-10")
        self.assertEqual(len(result), 1)
        self.assertEqual(len(result[0]["sources"]), 2)

    def test_distinct_events_same_date_both_survive(self):
        result = select_announcements([
            ev("ramanuja", "Ramanuja Thirunakshatram"),
            ev("periya-parakala", "Periya Parakala Thirunakshatram")
        ], "2027-05-10")
        self.assertEqual(len(result), 2)

    def test_same_title_different_event_ids_both_survive(self):
        result = select_announcements([
            ev("event-a", "Annual Utsavam"),
            ev("event-b", "Annual Utsavam")
        ], "2027-05-10")
        self.assertEqual(len(result), 2)

    def test_same_identity_different_dates_are_separate_claims(self):
        a = ev("ramanuja", "Ramanuja Thirunakshatram", "2027-05-10")
        b = ev("ramanuja", "Ramanuja Thirunakshatram", "2027-05-11", source="Another regional calendar")
        self.assertNotEqual(announcement_key(a), announcement_key(b))
        self.assertEqual(len(select_announcements([a, b], "2027-05-10")), 1)
        self.assertEqual(len(select_announcements([a, b], "2027-05-11")), 1)

    def test_parent_and_component_are_not_merged(self):
        parent = ev("brahmotsavam", "Brahmotsavam")
        child = ev("kalyanotsavam", "Kalyanotsavam", relationship={"type":"component","parent_event_id":"brahmotsavam"})
        self.assertEqual(len(select_announcements([parent, child], "2027-05-10")), 2)

    def test_unreviewed_events_are_withheld(self):
        result = select_announcements([ev("pending", "Unverified event", review_status="needs_review")], "2027-05-10")
        self.assertEqual(result, [])

    def test_ekadashi_and_dwadashi_are_excluded(self):
        self.assertTrue(is_excluded(ev("e1", "Ekadashi observance", category="Festival")))
        self.assertTrue(is_excluded(ev("d1", "Dvādaśī observance", category="Festival")))
        self.assertFalse(is_excluded(ev("x1", "Dhanurmasam commencement", category="Festival")))

    def test_missing_identity_fails_closed(self):
        bad = ev("x", "No identity")
        del bad["event_id"]
        with self.assertRaises(ValueError):
            select_announcements([bad], "2027-05-10")

    def test_bad_date_fails_validation(self):
        bad = ev("x", "Bad date", "2027-02-30")
        self.assertIn("invalid:date", validate_event(bad))

    def test_noncanonical_date_format_fails_validation(self):
        bad = ev("x", "Bad date format", "20270510")
        self.assertTrue(any(x.startswith("invalid:date_format") for x in validate_event(bad)))

if __name__ == "__main__":
    unittest.main()
