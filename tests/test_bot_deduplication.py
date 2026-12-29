import unittest
from bot import deduplicate_announcement_items

class BotAnnouncementDeduplicationTests(unittest.TestCase):
    def test_repeated_event_id_is_removed(self):
        items=[{"event_id":"e1","announcement_group_id":None},
               {"event_id":"e1","announcement_group_id":None},
               {"event_id":"e2","announcement_group_id":None}]
        self.assertEqual([x["event_id"] for x in deduplicate_announcement_items(items)],["e1","e2"])

    def test_repeated_announcement_group_is_removed_even_with_different_event_ids(self):
        items=[{"event_id":"e1","announcement_group_id":"g1"},
               {"event_id":"e2","announcement_group_id":"g1"},
               {"event_id":"e3","announcement_group_id":"g2"}]
        out=deduplicate_announcement_items(items)
        self.assertEqual([x["event_id"] for x in out],["e1","e3"])

if __name__=="__main__":
    unittest.main()
