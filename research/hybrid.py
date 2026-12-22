"""Offline evidence gate; no model calls or gold labels used by the gate."""
import argparse
import json
if __package__:
    from .benchmark import baseline, cases, evaluate, read_predictions, FIELDS
else:
    from benchmark import baseline, cases, evaluate, read_predictions, FIELDS

REVIEW = dict(status="review", expected=None, counted=None, difference=None)

def verify(case, prediction):
    evidence = baseline({k: case[k] for k in ("sku", "expected_csv", "counted_csv")})
    valid = (isinstance(prediction, dict) and set(prediction) == set(FIELDS)
             and isinstance(prediction["status"], str)
             and all(prediction[k] is None or type(prediction[k]) is int for k in FIELDS[1:]))
    if valid and prediction == evidence:
        return dict(prediction), "confirmed"
    return dict(REVIEW), "abstained"

def compare(data, predictions):
    if predictions.keys() - {c["id"] for c in data}:
        raise ValueError("unknown prediction IDs")
    gated = {}
    decisions = {"confirmed": 0, "abstained": 0}
    for c in data:
        gated[c["id"]], decision = verify(c, predictions.get(c["id"]))
        decisions[decision] += 1
    return {"model_only": evaluate(data, predictions),
            "hybrid": evaluate(data, gated),
            "deterministic": evaluate(data, {c["id"]: baseline(c) for c in data}),
            "gate_decisions": decisions}

def self_test():
    data = list(cases(2028, 2))
    for c in data:
        p = baseline(c)
        assert verify(c, p) == (p, "confirmed")
        for bad in (None, {}, {**p, "expected": True}, {**p, "counted": 1000000}):
            assert verify(c, bad) == (REVIEW, "abstained")
    print("Gate regression checks passed on", len(data), "synthetic cases")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions")
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--repeats", type=int, default=20)
    args = parser.parse_args()
    if args.predictions:
        print(json.dumps(compare(list(cases(args.seed, args.repeats)),
                                 read_predictions(args.predictions)), indent=2))
    else:
        self_test()
