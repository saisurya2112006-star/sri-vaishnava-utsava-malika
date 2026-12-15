import unittest
from source_monitor import collect_urls,extract_title

class SourceMonitorTests(unittest.TestCase):
    def test_collects_source_urls_without_duplicates(self):
        payload={"sources":[
            {"authority":"Mutt","url":"https://example.org/calendar","calendar_url":"https://example.org/calendar","dated_calendar_url":"https://example.org/dates"},
            {"authority":"Temple","url":"https://temple.example/"}]}
        urls=collect_urls(payload)
        self.assertEqual(len(urls),3)
        self.assertEqual(next(x for x in urls if x["url"]=="https://example.org/calendar")["labels"],["Mutt [calendar_url]","Mutt [url]"])
    def test_ignores_non_http_and_missing_values(self):
        self.assertEqual(collect_urls({"sources":[{"authority":"x","url":"file:///tmp/a","calendar_url":None}]}),[])
    def test_extracts_html_title(self):
        self.assertEqual(extract_title(b"<html><title>  Calendar   2027 </title></html>"),"Calendar 2027")
    def test_title_missing(self):
        self.assertIsNone(extract_title(b"<html><body>no title</body></html>"))

if __name__=="__main__": unittest.main()
