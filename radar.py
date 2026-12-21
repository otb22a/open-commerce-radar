"""Offline CSV inventory reconciliation. Python 3.10+, standard library only."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import re
import sys
import unicodedata

__version__ = "0.1.0"
MAX_ROWS = 100_000
MAX_QUANTITY = 10**12


def normalize_sku(value: str) -> str:
    # Preserve case and leading zeroes: distinct identifiers must stay distinct.
    return unicodedata.normalize("NFC", value).strip()


def read_inventory(path: Path) -> tuple[dict[str, int], list[dict]]:
    records: dict[str, int] = {}
    issues = []
    seen: set[str] = set()
    invalid: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        headers = reader.fieldnames or []
        if len(headers) != len(set(headers)) or not {"sku", "quantity"} <= set(headers):
            raise ValueError(f"{path.name}: expected unique headers including sku,quantity")
        for number, row in enumerate(reader, 2):
            if number > MAX_ROWS + 1:
                raise ValueError(f"{path.name}: exceeds {MAX_ROWS} rows")
            sku = normalize_sku(row.get("sku") or "")
            raw = (row.get("quantity") or "").strip()
            duplicate = bool(sku and sku in seen)
            if sku:
                seen.add(sku)
            reason = None
            if None in row or any(v is None for v in row.values()):
                reason = "malformed_row"
            elif not sku:
                reason = "missing_sku"
            elif duplicate:
                reason = "duplicate_sku"
            elif not re.fullmatch(r"[0-9]{1,13}", raw) or int(raw) > MAX_QUANTITY:
                reason = "invalid_quantity"
            if reason:
                issues.append({"row": number, "sku": sku, "reason": reason})
                if sku:
                    invalid.add(sku)
                    records.pop(sku, None)
                continue
            if sku not in invalid:
                records[sku] = int(raw)
    return records, issues


def reconcile(expected: dict[str, int], counted: dict[str, int], blocked=()) -> list[dict]:
    excluded = set(blocked)
    rows = []
    for sku in sorted((expected.keys() | counted.keys()) - excluded):
        e, c = expected.get(sku), counted.get(sku)
        if e is None:
            status = "missing_expected"
        elif c is None:
            status = "missing_counted"
        elif c == e:
            status = "matched"
        else:
            status = "difference"
        rows.append({"sku": sku, "expected": e, "counted": c,
                     "difference": c-e if c is not None and e is not None else None,
                     "status": status})
    return rows


def audit(expected_path: Path, counted_path: Path) -> dict:
    expected, e_issues = read_inventory(expected_path)
    counted, c_issues = read_inventory(counted_path)
    issues = [dict(i, source=source) for source, items in
              (("expected", e_issues), ("counted", c_issues)) for i in items]
    rows = reconcile(expected, counted, (i["sku"] for i in issues if i["sku"]))
    return {"version": __version__, "results": rows, "issues": issues,
            "summary": {status: sum(r["status"] == status for r in rows)
                        for status in ("matched", "difference", "missing_expected", "missing_counted")},
            "needs_review": bool(issues) or any(r["status"] != "matched" for r in rows)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected", type=Path)
    parser.add_argument("counted", type=Path)
    parser.add_argument("--output", type=Path, help="Write JSON report (new file only)")
    args = parser.parse_args(argv)
    try:
        result = audit(args.expected, args.counted)
        report = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(report)
        else:
            print(report, end="")
        return 1 if result["needs_review"] else 0
    except (OSError, ValueError, UnicodeError, csv.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
