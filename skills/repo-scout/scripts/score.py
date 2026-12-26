#!/usr/bin/env python3
"""Transparent weighted score intervals, no automatic claims about repository quality."""
import argparse
import json
import math
from pathlib import Path


def evaluate(data):
    weights = data["weights"]
    if not weights or any(not isinstance(w, (int, float)) or isinstance(w, bool) or not math.isfinite(w) or w <= 0 for w in weights.values()) or not math.isclose(sum(weights.values()), 100):
        raise ValueError("Weights must be numeric, positive and sum to 100.")
    gates = data["required_gates"]
    if len(set(gates)) != len(gates):
        raise ValueError("Required gates must be unique.")
    results = []
    for c in data["candidates"]:
        notes = c["criteria"]
        statuses = c["gates"]
        if set(notes) != set(weights):
            raise ValueError("Each candidate must include every weighted criterion (use null if unknown).")
        if set(statuses) != set(gates) or any(s not in ("pass", "fail", "unknown") for s in statuses.values()):
            raise ValueError("Each candidate must explicitly address every gate with pass/fail/unknown.")
        coverage = 0.0
        low = 0.0
        unknown = []
        for key, weight in weights.items():
            entry = notes[key]
            if not isinstance(entry, dict):
                raise ValueError("Criteria must be objects with score and evidence.")
            value = entry.get("score")
            if value is None:
                unknown.append(key)
                continue
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or not 0 <= value <= 5:
                raise ValueError("Known score must be 0..5.")
            if not entry.get("evidence"):
                raise ValueError(f"Known score {key} needs evidence.")
            coverage += weight
            low += weight * value / 5
        gate_status = "excluded" if "fail" in statuses.values() else "blocked_pending_verification" if "unknown" in statuses.values() else "eligible"
        results.append({"name": c["name"], "gate_status": gate_status, "gates": statuses,
                        "score_low": round(low, 3), "score_high": round(low + (100 - coverage), 3),
                        "coverage": round(coverage, 3), "unknown_criteria": unknown})
    return {"weights": weights, "results": results,
            "note": "Intervals show missing evidence, not confidence probabilities. No winner is auto-selected; check gates and overlap, then justify decision."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    args = p.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        print(json.dumps(evaluate(data), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
