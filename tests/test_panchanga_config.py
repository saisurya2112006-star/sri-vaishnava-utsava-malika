import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

class PanchangaConfigurationTests(unittest.TestCase):
    def test_locations_are_distinct_and_have_coordinates(self):
        config=json.loads((ROOT/"panchanga_config.json").read_text(encoding="utf-8"))
        ids=[x["id"] for x in config["locations"]]
        self.assertEqual(len(ids),len(set(ids)))
        self.assertIn("tirupati",ids)
        self.assertNotIn("ahobilam",ids)
        self.assertIn("bhadrachalam",ids)
        for loc in config["locations"]:
            self.assertTrue(-90 <= loc["latitude"] <= 90)
            self.assertTrue(-180 <= loc["longitude"] <= 180)

    def test_festival_rules_fail_closed_by_default(self):
        rules=json.loads((ROOT/"festival_rules.json").read_text(encoding="utf-8"))
        self.assertFalse(rules["policy"]["auto_verify"])
        self.assertFalse(rules["policy"]["auto_announce"])
        self.assertEqual(len(rules["rules"]),23)
        self.assertTrue(all(rule["review_status"]=="needs_review" for rule in rules["rules"]))
        self.assertEqual(len({rule["rule_id"] for rule in rules["rules"]}),23)
