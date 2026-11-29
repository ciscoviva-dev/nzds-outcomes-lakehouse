"""Unit and data-integrity tests for the exported Next.js JSON bundle."""

import json
import sys
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
if str(APP) not in sys.path:
    sys.path.insert(0, str(APP))

from scripts import etl  # noqa: E402

PIPELINE_DIR = APP.parent / "pipeline"
if str(PIPELINE_DIR) not in sys.path:
    sys.path.insert(0, str(PIPELINE_DIR))

from tests.test_lakehouse import TestStandaloneDeltaLakehouse  # noqa: E402, F401
IND_PATH = APP / "src" / "data" / "indicators.json"
ROWS_PATH = APP / "src" / "data" / "rows.json"
MANIFEST_PATH = APP / "src" / "data" / "manifest.json"


class TestEtlOutput(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ind = json.loads(IND_PATH.read_text(encoding="utf-8"))
        cls.rows = json.loads(ROWS_PATH.read_text(encoding="utf-8"))
        cls.manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

    def test_baseline_and_extended_counts(self):
        baseline = [i for i in self.ind["indicators"] if i.get("tier") != "extended"]
        extended = [i for i in self.ind["indicators"] if i.get("tier") == "extended"]
        self.assertEqual(len(baseline), 45)
        self.assertEqual(len(extended), 16)
        self.assertEqual(len(self.ind["excluded"]), 5)
        self.assertEqual(sum(i["suppressed"] for i in baseline), 109)
        self.assertEqual(len(self.rows["dims"]["geos"]), 21)
        self.assertEqual(self.manifest["engine"], "python-deltalake")

    def test_excluded_measures_have_no_comparison_arm(self):
        for ex in self.ind["excluded"]:
            self.assertNotIn("Disabled", ex["statuses"])
            self.assertNotIn("Non-disabled", ex["statuses"])
            self.assertTrue(ex["name"])
            self.assertTrue(ex["area"])

    def test_slug_is_deterministic_and_bounded(self):
        s1 = etl.slug("Percentage of adults with high or very high psychological distress in the past 4 weeks")
        s2 = etl.slug("Percentage of adults with high or very high psychological distress in the past 4 weeks")
        self.assertEqual(s1, s2)
        self.assertLessEqual(len(s1), 70)
        self.assertEqual(etl.slug("Good health in adults"), "good-health-in-adults")

    def test_date_key_ordering(self):
        self.assertLess(etl.date_key("2022/23"), etl.date_key("2023/24"))
        self.assertLess(etl.date_key("2024 Q1"), etl.date_key("2024 Q2"))
        self.assertLess(etl.date_key("2024 Q4"), etl.date_key("2025 Q1"))


if __name__ == "__main__":
    unittest.main()
