import csv
from pathlib import Path
import tempfile
import unittest
from radar import audit, read_inventory, reconcile, normalize_sku


class RadarTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def file(self, name, content):
        path = Path(self.tmp.name) / name
        path.write_text(content, encoding="utf-8")
        return path

    def test_normalization(self):
        self.assertEqual(normalize_sku(" 001 "), "001")
        self.assertNotEqual(normalize_sku("a"), normalize_sku("A"))

    def test_statuses(self):
        r = reconcile({"001": 2, "002": 5, "003": 1}, {"001": 2, "002": 1, "004": 0})
        self.assertEqual([x["status"] for x in r], ["matched", "difference", "missing_counted", "missing_expected"])
        self.assertEqual(r[1]["difference"], -4)
        self.assertIsNone(r[2]["difference"])

    def test_duplicate_blocks_both_sources(self):
        e = self.file("e.csv", "sku,quantity\n001,3\n001,5\n")
        c = self.file("c.csv", "sku,quantity\n001,3\n")
        r = audit(e, c)
        self.assertEqual(r["results"], [])
        self.assertEqual(r["issues"][0]["reason"], "duplicate_sku")
        self.assertTrue(r["needs_review"])

    def test_invalid_quantity(self):
        p = self.file("e.csv", "sku,quantity\nA,-1\nB,1.5\nC,0\nD,\n")
        records, issues = read_inventory(p)
        self.assertEqual(records, {"C": 0})
        self.assertEqual(len(issues), 3)

    def test_missing_headers(self):
        with self.assertRaises(ValueError):
            read_inventory(self.file("bad.csv", "product,stock\nA,1\n"))

    def test_matching_inventory(self):
        p = self.file("same.csv", "\ufeffsku,quantity\n001,0\n")
        self.assertFalse(audit(p, p)["needs_review"])

    def test_invalid_cannot_become_valid_later(self):
        p = self.file("bad.csv", "sku,quantity\nA,-1\nA,3\n")
        records, issues = read_inventory(p)
        self.assertEqual(records, {})
        self.assertEqual(len(issues), 2)

    def test_malformed_row(self):
        p = self.file("bad.csv", "sku,quantity\nA,1,extra\nB\n")
        records, issues = read_inventory(p)
        self.assertEqual(records, {})
        self.assertEqual(len(issues), 2)

if __name__ == "__main__":
    unittest.main()
