import unittest
from ttd_import import YEAR_RE

class TTDYearDiscoveryTests(unittest.TestCase):
    def test_year_ranges(self):
        self.assertEqual(YEAR_RE.search("SRI PANCHANGAM 2027-2028").groups(),("2027","2028"))
        self.assertEqual(YEAR_RE.search("TTD Panchangam 2026–2027").groups(),("2026","2027"))
        self.assertEqual(YEAR_RE.search("TTD Panchangam 2027 to 2028").groups(),("2027","2028"))
        self.assertEqual(YEAR_RE.search("PANCHANGAM 2026–2027").groups(),("2026","2027"))
    def test_no_year_is_not_guessed(self):
        self.assertIsNone(YEAR_RE.search("TTD PANCHANGAM"))

if __name__ == "__main__":
    unittest.main()
