import unittest
from research.expanded import expanded_cases, gate_metrics, stress_predictions, SCENARIOS
from research.benchmark import baseline, evaluate

class ExpandedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=list(expanded_cases())
        cls.preds={c['id']:baseline(c) for c in cls.data}

    def test_expanded_balanced_and_unique(self):
        self.assertEqual(len(self.data),1000)
        self.assertEqual(len({c['id'] for c in self.data}),1000)
        self.assertEqual(set(c['scenario'] for c in self.data),set(SCENARIOS))
        self.assertTrue(all(sum(c['scenario']==name for c in self.data)==50 for name in SCENARIOS))
        self.assertEqual(self.data,list(expanded_cases()))

    def test_expanded_baseline(self):
        result=evaluate(self.data,self.preds)
        self.assertEqual(result['exact_matches'],1000)
        self.assertEqual(result['uncorroborated_quantity_fields'],0)

    def test_gate_rejects_faults(self):
        result=gate_metrics(self.data,stress_predictions(self.data,self.preds))
        self.assertEqual(result['decisions']['abstained'],600)
        self.assertEqual(result['input']['cases_with_uncorroborated_quantity'],400)
        self.assertEqual(result['gated']['cases_with_uncorroborated_quantity'],0)
        self.assertEqual(result['decisions']['incorrect_abstention'],360)

    def test_invalid_source_abstention(self):
        for c in self.data:
            if c['scenario'] in ('broken_quote','wrong_headers'):
                self.assertEqual(self.preds[c['id']], c['truth'])
