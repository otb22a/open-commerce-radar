"""Reproducible synthetic inventory evidence benchmark (no network, no customer data)."""
from __future__ import annotations
import argparse
import csv
import json
import random
import tempfile
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from radar import audit

SCENARIOS = ("matched", "difference", "missing_expected", "missing_counted",
             "duplicate_expected", "invalid_counted", "malformed_expected", "zero_vs_missing")
FIELDS = ("status", "expected", "counted", "difference")


def cases(seed=2026, repeats=20):
    if repeats < 1:
        raise ValueError("repeats must be positive")
    rng = random.Random(seed)
    for i in range(repeats):
        for scenario in SCENARIOS:
            sku = f"{i:04d}-صنف"
            a = rng.randint(1, 999)
            b = a + rng.randint(1, 20)
            e, c = [f"{sku},{a}"], [f"{sku},{a}"]
            status, x, y = "matched", a, a
            if scenario == "difference":
                c, status, y = [f"{sku},{b}"], "difference", b
            elif scenario == "missing_expected":
                e, status, x = [], "missing_expected", None
            elif scenario == "missing_counted":
                c, status, y = [], "missing_counted", None
            elif scenario == "zero_vs_missing":
                e, c, status, x, y = [f"{sku},0"], [], "missing_counted", 0, None
            elif scenario == "duplicate_expected":
                e, status, x, y = [f"{sku},{a}", f"{sku},{b}"], "review", None, None
            elif scenario == "invalid_counted":
                c, status, x, y = [f"{sku},-1"], "review", None, None
            elif scenario == "malformed_expected":
                e, status, x, y = [f"{sku},{a},extra"], "review", None, None
            yield {
                "id": f"{i:04d}-{SCENARIOS.index(scenario)}",
                "scenario": scenario, "sku": sku,
                "expected_csv": "\n".join(["sku,quantity"] + e) + "\n",
                "counted_csv": "\n".join(["sku,quantity"] + c) + "\n",
                "truth": {"status": status, "expected": x, "counted": y,
                          "difference": y-x if x is not None and y is not None else None},
            }


def baseline(case):
    with tempfile.TemporaryDirectory() as tmp:
        e, c = Path(tmp)/"expected.csv", Path(tmp)/"counted.csv"
        e.write_text(case["expected_csv"], encoding="utf-8")
        c.write_text(case["counted_csv"], encoding="utf-8")
        try:
            report = audit(e, c)
        except (ValueError, UnicodeError, csv.Error):
            return dict(status="review", expected=None, counted=None, difference=None)
    row = next((r for r in report["results"] if r["sku"] == case["sku"]), None)
    if row is None:
        return dict(status="review", expected=None, counted=None, difference=None)
    return {k: row[k] for k in FIELDS}


def evaluate(dataset, predictions):
    ids = {c["id"] for c in dataset}
    unknown = predictions.keys() - ids
    if unknown:
        raise ValueError(f"unexpected prediction IDs: {sorted(unknown)}")
    exact = unsupported = unsupported_count = eligible = answered = 0
    per_scenario = {}
    for c in dataset:
        true = c["truth"]
        p = predictions.get(c["id"])
        # Strict JSON integer/null types: booleans and floats are not quantities.
        valid = (isinstance(p, dict) and set(p) == set(FIELDS)
                 and isinstance(p["status"], str)
                 and p["status"] in {"matched", "difference", "missing_expected", "missing_counted", "review"}
                 and all(p[k] is None or type(p[k]) is int for k in FIELDS[1:]))
        hit = valid and p == true
        exact += int(hit)
        answered += int(valid)
        stats = per_scenario.setdefault(c["scenario"], {"cases": 0, "exact": 0})
        stats["cases"] += 1
        stats["exact"] += int(hit)
        if true["status"] != "review":
            eligible += 1
        if isinstance(p, dict):
            wrong = sum(p.get(k) is not None and (true[k] is None or
                        type(p[k]) is not int or p[k] != true[k]) for k in FIELDS[1:])
            unsupported += wrong
            unsupported_count += int(wrong > 0)
    n = len(dataset)
    if not n:
        raise ValueError("empty dataset")
    return {"cases": n, "valid_predictions": answered, "exact_matches": exact,
            "exact_accuracy": exact/n, "cases_with_uncorroborated_quantity": unsupported_count,
            "uncorroborated_quantity_rate": unsupported_count/n,
            "uncorroborated_quantity_fields": unsupported,
            "non_review_cases": eligible, "by_scenario": per_scenario}


def read_predictions(path):
    result = {}
    with Path(path).open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            ident = row.pop("id")
            if ident in result:
                raise ValueError(f"duplicate prediction ID: {ident}")
            result[ident] = row
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["baseline", "export", "evaluate"])
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--repeats", type=int, default=20)
    parser.add_argument("--predictions", type=Path)
    args = parser.parse_args()
    data = list(cases(args.seed, args.repeats))
    if args.mode == "export":
        for c in data:
            print(json.dumps({k: c[k] for k in ("id", "sku", "expected_csv", "counted_csv")}, ensure_ascii=False))
        return
    if args.mode == "baseline":
        predictions = {c["id"]: baseline(c) for c in data}
    else:
        if args.predictions is None:
            parser.error("--predictions required for evaluate")
        predictions = read_predictions(args.predictions)
    print(json.dumps({"seed": args.seed, "repeats": args.repeats, "method": args.mode,
                      **evaluate(data, predictions)}, indent=2))


if __name__ == "__main__":
    main()
