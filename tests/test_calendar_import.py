import unittest
from calendar_import import parse_ics

class CalendarImportTests(unittest.TestCase):
    def test_imports_all_day_as_review_only(self):
        source="""BEGIN:VCALENDAR
BEGIN:VEVENT
UID:abc-123
DTSTART;VALUE=DATE:20270510
SUMMARY:Sri Ramanuja Thirunakshatram
DESCRIPTION:Acharya\\, observance
END:VEVENT
END:VCALENDAR
"""
        rows=parse_ics(source,authority="Parakala Matham",source_url="https://example.org/calendar.ics",
            source_label="Official calendar",source_year="2027",region="India")
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["date"],"2027-05-10")
        self.assertEqual(rows[0]["title"],"Sri Ramanuja Thirunakshatram")
        self.assertEqual(rows[0]["review_status"],"needs_review")
        self.assertFalse(rows[0]["announcement_eligible"])
        self.assertEqual(rows[0]["description"],"Acharya, observance")

    def test_unfolds_long_lines(self):
        source="BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:x\r\nDTSTART;VALUE=DATE:20270101\r\nSUMMARY:Long\r\n  festival title\r\nEND:VEVENT\r\nEND:VCALENDAR"
        rows=parse_ics(source,authority="A",source_url="https://example.org/a.ics",
            source_label="A",source_year="2027",region="India")
        self.assertEqual(rows[0]["title"],"Long festival title")

    def test_timed_events_are_flagged_for_timezone_review(self):
        source="BEGIN:VCALENDAR\nBEGIN:VEVENT\nUID:x\nDTSTART;TZID=Asia/Kolkata:20270510T090000\nSUMMARY:Utsavam\nEND:VEVENT\nEND:VCALENDAR"
        rows=parse_ics(source,authority="A",source_url="https://example.org/a.ics",
            source_label="A",source_year="2027",region="India")
        self.assertEqual(rows[0]["date_kind"],"timed_ics_local_date_requires_timezone_review")
