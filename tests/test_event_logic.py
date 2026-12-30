import unittest
from event_logic import announcement_key,is_excluded,merge_matching_event,normalise_event_title,select_announcements,validate_dataset,validate_event

def ev(event_id,title,date="2027-05-10",**kw):
    item={"event_id":event_id,"claim_id":"claim-"+event_id+"-"+title[:4],"date":date,"title":title,"canonical_name":"Canonical "+event_id,"category":"Acharya Thirunakshatram","source":"Authority calendar","source_label":"Authority calendar","authority":"Test authority","source_url":"https://example.org/calendar","source_year":"2027","source_region":"Andhra Pradesh","event_type":"Acharya Thirunakshatram","date_basis":"source_published_civil_date","review_status":"verified","identity_status":"verified","announcement_group_id":None,"verification":{"status":"verified","method":"test fixture","verified_by":"test","verified_at":"2027-01-01T00:00:00Z"},"correction_history":[],"relationship":{"type":"standalone","parent_event_id":None}}
    item.update(kw);return item

class EventIdentityTests(unittest.TestCase):
    def test_merged_source_list_is_rendered_in_announcement_sources(self):
        a=ev("ramanuja","Ramanuja Jayanthi",sources=[
            {"authority":"Parakāla Maṭham","source_label":"Maṭham Calendar","source_url":"https://parakala.example/calendar"},
            {"authority":"TTD","source_label":"TTD Calendar","source_url":"https://ttd.example/calendar"}])
        out=select_announcements([a],"2027-05-10")
        self.assertEqual(len(out),1)
        self.assertEqual(len(out[0]["sources"]),2)
        self.assertTrue(any("TTD" in source for source in out[0]["sources"]))

    def test_alias_group_requires_explicit_group_id(self):
        a=ev("ramanuja","Bhagavad Ramanuja",announcement_group_id="ramanuja-2027")
        b=ev("ramanuja","Ramanuja listing",claim_id="claim-b",announcement_group_id="ramanuja-2027")
        out=select_announcements([a,b],"2027-05-10")
        self.assertEqual(len(out),1);self.assertEqual(len(out[0]["claim_ids"]),2)
    def test_same_event_id_is_listed_once_without_group(self):
        a=ev("same","First spelling");b=ev("same","Second spelling",claim_id="claim-second")
        self.assertEqual(len(select_announcements([a,b],"2027-05-10")),1)

    def test_title_normalisation_handles_transliteration_variants(self):
        self.assertEqual(normalise_event_title("Śrī Rāmānuja Jayanthi Utsavam"),
                         normalise_event_title("Sri Ramanuja Jayanti Utsav"))
        self.assertEqual(normalise_event_title("Toṇḍaraḍippoḍi Āḻvār Thirunakṣatram"),
                         normalise_event_title("Tondaradipodi Alvar Thirunatchathiram"))

    def test_cross_authority_source_claims_merge_by_date_and_normalized_title(self):
        existing=ev("ramanuja","Śrī Rāmānuja Jayanthi Utsavam",date="2027-05-10")
        existing["canonical_name"]=existing["title"]
        incoming={"date":"2027-05-10","title":"Sri Ramanuja Jayanti Utsav",
                  "authority":"TTD","source_url":"https://www.tirumala.org/calendar",
                  "source_label":"TTD Festival Calendar"}
        match=merge_matching_event([existing],incoming)
        self.assertIs(match,existing)
        self.assertEqual(len(existing["sources"]),2)
        self.assertEqual({source["authority"] for source in existing["sources"]},{"Test authority","TTD"})
        self.assertIn(incoming["title"],existing["name_variants"])

    def test_same_date_distinct_temple_observances_are_not_merged(self):
        existing=ev("ramanuja","Srirangam Ranganatha Utsavam",date="2027-05-10")
        incoming={"date":"2027-05-10","title":"Tirupati Venkateswara Utsavam",
                  "authority":"TTD","source_url":"https://www.tirumala.org/calendar",
                  "source_label":"TTD Festival Calendar"}
        self.assertIsNone(merge_matching_event([existing],incoming))
        self.assertNotIn("sources",existing)

    def test_generic_temple_specific_utsavam_from_different_sources_is_not_merged(self):
        existing=ev("a","Brahmotsavam",date="2027-05-10",authority="Srirangam Temple",
                    source_url="https://srirangam.example/calendar")
        incoming={"date":"2027-05-10","title":"Brahmotsavam","authority":"TTD",
                  "source_url":"https://ttd.example/calendar","source_label":"TTD Calendar"}
        self.assertIsNone(merge_matching_event([existing],incoming))

    def test_same_venue_temple_specific_utsavam_can_merge(self):
        existing=ev("a","Brahmotsavam",date="2027-05-10",authority="Srirangam Temple",
                    source_url="https://srirangam.example/calendar",temple_name="Sri Ranganathaswamy Temple")
        existing["canonical_name"]=existing["title"]
        incoming={"date":"2027-05-10","title":"Brahmotsavam","authority":"Srirangam Ashram",
                  "source_url":"https://andavan.example/calendar","source_label":"Ashram calendar",
                  "temple_name":"Sri Ranganathaswamy Temple"}
        self.assertIs(merge_matching_event([existing],incoming),existing)

    def test_distinct_named_observances_have_distinct_keys(self):
        self.assertNotEqual(normalise_event_title("Srirangam Ranganatha Utsavam"),
                            normalise_event_title("Tirupati Venkateswara Utsavam"))
    def test_announcement_group_cannot_merge_different_event_ids(self):
        a=ev("event-a","A",announcement_group_id="bad-group")
        b=ev("event-b","B",claim_id="claim-b",announcement_group_id="bad-group")
        self.assertTrue(any("announcement_group_spans_multiple_event_ids" in x for x in validate_dataset([a,b])))
    def test_distinct_events_same_date_both_survive(self):
        self.assertEqual(len(select_announcements([ev("a","Ramanuja"),ev("b","Periya Parakala")],"2027-05-10")),2)
    def test_same_title_different_ids_both_survive(self):
        self.assertEqual(len(select_announcements([ev("a","Annual Utsavam"),ev("b","Annual Utsavam")],"2027-05-10")),2)
    def test_same_event_different_dates_are_separate(self):
        a=ev("ramanuja","Ramanuja","2027-05-10");b=ev("ramanuja","Ramanuja","2027-05-11",claim_id="claim-next")
        self.assertNotEqual(announcement_key(a),announcement_key(b))
    def test_parent_component_not_merged(self):
        a=ev("festival","Brahmotsavam")
        b=ev("component","Kalyanotsavam",relationship={"type":"component","parent_event_id":"festival"})
        self.assertEqual(len(select_announcements([a,b],"2027-05-10")),2)
    def test_missing_parent_fails(self):
        a=ev("child","Child",relationship={"type":"component","parent_event_id":"missing"})
        self.assertTrue(any("missing_parent_event" in x for x in validate_dataset([a])))
    def test_parent_cycle_fails(self):
        a=ev("a","A",relationship={"type":"component","parent_event_id":"b"})
        b=ev("b","B",claim_id="claim-b",relationship={"type":"component","parent_event_id":"a"})
        self.assertTrue(any("parent_cycle" in x for x in validate_dataset([a,b])))
    def test_needs_review_event_with_source_is_announced_without_approval(self):
        a=ev("pending","Pending",review_status="needs_review",identity_status="needs_review",verification={"status":"pending"})
        self.assertEqual(len(select_announcements([a],"2027-05-10")),1)
    def test_needs_review_event_without_source_is_withheld(self):
        a=ev("pending","Pending",review_status="needs_review",identity_status="needs_review",verification={"status":"pending"},source_url=None)
        self.assertEqual(select_announcements([a],"2027-05-10"),[])
    def test_rejected_and_superseded_events_are_withheld(self):
        for status in ("rejected","superseded"):
            a=ev("pending","Pending",review_status=status,identity_status="needs_review",verification={"status":"pending"})
            self.assertEqual(select_announcements([a],"2027-05-10"),[])
    def test_verified_identity_must_be_verified(self):
        a=ev("pending","Pending",identity_status="needs_review")
        self.assertTrue(any("verified_event_identity_not_verified" in x for x in validate_dataset([a])))
    def test_exclusion_spellings(self):
        for name in ("Ekadashi","Ekadasi","Ekādaśī","Dwadashi","Dvadasi","Dvādaśī"):
            self.assertTrue(is_excluded(ev("x",name,category="Festival")))
        self.assertFalse(is_excluded(ev("x","Dhanurmasam",category="Festival")))
    def test_invalid_date(self): self.assertIn("invalid:date",validate_event(ev("x","Bad","2027-02-30")))
    def test_noncanonical_date(self): self.assertTrue(any("date_format" in x for x in validate_event(ev("x","Bad","20270510"))))
    def test_duplicate_claim_id_fails(self):
        a=ev("a","A");b=ev("b","B");b["claim_id"]=a["claim_id"]
        self.assertTrue(any("duplicate_claim_id" in x for x in validate_dataset([a,b])))

if __name__=="__main__": unittest.main()
