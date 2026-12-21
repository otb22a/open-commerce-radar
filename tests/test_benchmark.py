import unittest
from research.benchmark import cases, baseline, evaluate

class BenchmarkTests(unittest.TestCase):
    def test_reproducible_and_balanced(self):
        data = list(cases(23, 3))
        self.assertEqual(data, list(cases(23, 3)))
        self.assertEqual(len(data), 24)
        self.assertEqual(len({c["id"] for c in data}), 24)

    def test_baseline_agrees_with_generated_truth(self):
        data = list(cases(23, 2))
        result = evaluate(data, {c["id"]: baseline(c) for c in data})
        self.assertEqual(result["exact_accuracy"], 1)
        self.assertEqual(result["uncorroborated_quantity_fields"], 0)

    def test_missing_predictions_count_as_errors(self):
        data = list(cases(23, 1))
        self.assertEqual(evaluate(data, {})["exact_accuracy"], 0)

    def test_invented_zero_is_flagged(self):
        data = [c for c in cases(23, 1) if c["scenario"] == "zero_vs_missing"]
        pred = {data[0]["id"]: dict(status="matched", expected=0, counted=0, difference=0)}
        result = evaluate(data, pred)
        self.assertEqual(result["uncorroborated_quantity_fields"], 2)
        self.assertEqual(result["exact_matches"], 0)

    def test_boolean_is_not_integer(self):
        data = [c for c in cases(23, 1) if c["scenario"] == "zero_vs_missing"]
        pred = {data[0]["id"]: dict(status="missing_counted", expected=False, counted=None, difference=None)}
        self.assertEqual(evaluate(data, pred)["exact_matches"], 0)

    def test_unknown_ids_fail(self):
        with self.assertRaises(ValueError):
            evaluate(list(cases(23, 1)), {"unknown": {}})
