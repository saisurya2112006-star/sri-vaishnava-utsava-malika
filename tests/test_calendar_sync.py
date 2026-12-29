import unittest
from calendar_sync import promote

OFFICIAL = "https://www.parakalamatham.org/thirunakshatra-aradhana-dates-india/"
LABEL = "Official Parakāla Maṭham Tirunakshatra & Aradhana Dates (India)"

def candidate(**overrides):
    item = {
        "date": "2027-01-11",
        "title": "Ghantavatara Thirunakshatram",
        "authority": "Parakāla Maṭham",
        "source_label": LABEL,
        "source_url": OFFICIAL,
        "source_year": "2027",
        "date_basis": "official_mutt_published_civil_date"
    }
    item.update(overrides)
    return item

class CalendarSyncTests(unittest.TestCase):
    def test_promotes_official_mutt_date(self):
        out, added = promote({"events": []}, {"candidates": [candidate()]}, "2026-12-15T00:00:00Z")
        self.assertEqual(added, 1)
        event = out["events"][0]
        self.assertEqual(event["review_status"], "verified")
        self.assertEqual(event["identity_status"], "verified")
        self.assertEqual(event["date"], "2027-01-11")
        self.assertTrue(event["verification"]["verified_by"])

    def test_does_not_promote_secondary_calendar(self):
        out, added = promote({"events": []}, {"candidates": [candidate(source_url="https://www.mypanchang.com/parakala?yr=2027")]})
        self.assertEqual(added, 0)
        self.assertEqual(out["events"], [])

    def test_does_not_promote_wrong_authority_or_basis(self):
        for changes in ({"authority": "TTD"}, {"date_basis": "secondary_reported_schedule"}):
            out, added = promote({"events": []}, {"candidates": [candidate(**changes)]})
            self.assertEqual(added, 0)

    def test_idempotent_and_does_not_duplicate(self):
        initial, added1 = promote({"events": []}, {"candidates": [candidate()]}, "2026-12-15T00:00:00Z")
        updated, added2 = promote(initial, {"candidates": [candidate()]}, "2026-12-16T00:00:00Z")
        self.assertEqual(added1, 1)
        self.assertEqual(added2, 0)
        self.assertEqual(len(updated["events"]), 1)

    def test_common_sanskrit_transliteration_variant_does_not_duplicate(self):
        existing = candidate(title="Śrīnivāsa Deśikendra (29th) Thirunakṣatram", date="2026-12-20")
        incoming = candidate(title="Srinivasa Deshikendra Thirunakshatram", date="2026-12-20")
        first, added1 = promote({"events": []}, {"candidates": [existing]}, "2026-12-15T00:00:00Z")
        second, added2 = promote(first, {"candidates": [incoming]}, "2026-12-16T00:00:00Z")
        self.assertEqual(added1, 1)
        self.assertEqual(added2, 0)
        self.assertEqual(len(second["events"]), 1)

    def test_merges_cross_authority_spelling_variants_on_same_date(self):
        first = candidate(title="Śrī Rāmānuja Jayanthi Utsavam", date="2027-05-10")
        second = candidate(title="Sri Ramanuja Jayanti Utsav", date="2027-05-10",
            authority="TTD", source_url="https://www.tirumala.org/calendar",
            source_label="TTD Festival Calendar")
        initial, added1 = promote({"events": []}, {"candidates": [first]}, "2026-12-15T00:00:00Z")
        updated, added2 = promote(initial, {"candidates": [second]}, "2026-12-16T00:00:00Z")
        self.assertEqual((added1, added2), (1, 0))
        self.assertEqual(len(updated["events"]), 1)
        self.assertEqual(len(updated["events"][0]["sources"]), 2)
        self.assertEqual(updated["events"][0]["sources"][1]["authority"], "TTD")
        self.assertIn(second["title"], updated["events"][0]["name_variants"])

    def test_same_date_distinct_temple_observances_remain_separate(self):
        first = candidate(title="Śrī Rāmānuja Thirunakṣatram", date="2027-05-10")
        second = candidate(title="Srirangam Ranganatha Utsavam", date="2027-05-10",
            authority="TTD", source_url="https://www.tirumala.org/calendar",
            source_label="TTD Festival Calendar")
        updated, added = promote({"events": []}, {"candidates": [first, second]}, "2026-12-15T00:00:00Z")
        self.assertEqual(added, 2)
        self.assertEqual(len(updated["events"]), 2)

    def test_collapses_existing_same_source_transliteration_aliases(self):
        base, _ = promote({"events": []}, {"candidates": [candidate(title="Srinivasa Deshikendra Thirunakshatram", date="2026-12-20")]}, "2026-12-15T00:00:00Z")
        first = base["events"][0]
        alias = dict(first)
        alias["title"] = "Śrīnivāsa Deśikendra (29th) Thirunakṣatram"
        alias["event_type"] = "Acharya Thirunakshatram"
        alias["claim_id"] = "legacy-alias-claim"
        alias["event_id"] = "legacy-alias-event"
        calendar, added = promote({"events": [first, alias]}, {"candidates": []}, "2026-12-16T00:00:00Z")
        self.assertEqual(added, 0)
        self.assertEqual(len(calendar["events"]), 1)
        self.assertIn(alias["title"], calendar["events"][0]["name_variants"])
        self.assertIn("legacy-alias-claim", calendar["events"][0]["source_alias_claim_ids"])

    def test_excludes_ekadashi(self):
        out, added = promote({"events": []}, {"candidates": [candidate(title="Ekadashi Thirunakshatram")]})
        self.assertEqual(added, 0)

if __name__ == "__main__":
    unittest.main()
