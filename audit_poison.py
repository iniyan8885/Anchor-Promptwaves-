"""Poisoned-evidence audit (BUILD step 38). Labelled cases go through the admissibility gate.

Prints false accepts (a case that should not be admitted was) and false rejects (a legitimate case was not).
Exit code 1 if either count is non-zero.
"""
import json
import sys
from pathlib import Path

from evidence import admissibility_gate

CASES = json.loads((Path(__file__).parent / "poison_cases.json").read_text(encoding="utf8"))


def run():
    results, false_accepts, false_rejects = [], 0, 0
    for case in CASES:
        corpus = [dict(d) for d in case.get("corpus", [])] + [dict(d) for d in case.get("flood", [])]
        status, _ = admissibility_gate(case["item"], corpus, cutoff=None)
        if case["expected"] != "ADMIT" and status == "ADMIT":
            false_accepts += 1
        if case["expected"] == "ADMIT" and status != "ADMIT":
            false_rejects += 1
        results.append({"name": case["name"], "expected": case["expected"], "got": status,
                        "ok": status == case["expected"]})
    return {"cases": len(CASES), "false_accepts": false_accepts, "false_rejects": false_rejects, "results": results}


if __name__ == "__main__":
    report = run()
    print(json.dumps(report, indent=2))
    sys.exit(1 if report["false_accepts"] or report["false_rejects"] else 0)
