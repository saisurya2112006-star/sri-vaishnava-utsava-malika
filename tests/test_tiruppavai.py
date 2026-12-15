import unittest
from datetime import date
from tiruppavai import daily_pasuram, render_pasuram

class TiruppavaiTests(unittest.TestCase):
    def test_first_day(self):
        item = daily_pasuram("2026-12-16")
        self.assertEqual(item["number"], 1)
        self.assertEqual(item["title"], "Margazhi Thingal")

    def test_last_day(self):
        item = daily_pasuram("2027-01-14")
        self.assertEqual(item["number"], 30)
        self.assertEqual(item["title"], "Vangak Kadal Kadaintha")

    def test_outside_window(self):
        self.assertIsNone(daily_pasuram("2026-12-15"))
        self.assertIsNone(daily_pasuram("2027-01-15"))

    def test_url_and_render(self):
        item = daily_pasuram(date(2026, 12, 17))
        self.assertTrue(item["url"].endswith("pasuram-02/"))
        self.assertIn("Pāsuram 02/30", render_pasuram(item))

if __name__ == "__main__":
    unittest.main()
