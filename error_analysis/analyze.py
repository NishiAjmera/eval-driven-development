"""Count only reviewed labels; never infer human approval."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

def analyze(rows):
    cases = set()
    categories = defaultdict(set)
    pending = 0
    for row in rows:
        if row.get("review_status") != "approved" or not row.get("reviewer"):
            pending += 1
            continue
        identity = row.get("trace_id") or row["case_id"]
        cases.add(identity)
        if row.get("assessment") == "fail" and row.get("category"):
            categories[row["category"]].add(identity)
    return {"reviewed_traces": len(cases), "pending_rows": pending,
            "categories": {k: {"count": len(v), "trace_ids": sorted(v),
                               "fraction": len(v)/len(cases)}
                           for k,v in sorted(categories.items())}}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("annotations", type=Path)
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    with a.annotations.open(newline="") as f:
        result = analyze(csv.DictReader(f))
    output = json.dumps(result, indent=2)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(output)
    print(output)
