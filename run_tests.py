#!/usr/bin/env python3
"""Replay each observation prefix against manually defined expected judgments."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


BASE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("validate_timeline", BASE / "validate_timeline.py")
assert SPEC and SPEC.loader
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


def load(name: str):
    return json.loads((BASE / "fixtures" / name).read_text(encoding="utf-8"))


def safe_judge(case, events):
    try:
        return CHECKER.judge(case, events)
    except CHECKER.InvalidObservation:
        return "invalid", "none"


def check(cases, oracle, judge):
    differences = []
    for case in cases:
        for index, expected in enumerate(oracle[case["case_id"]], start=1):
            actual = list(judge(case, case["events"][:index]))
            if actual != expected:
                differences.append((case["case_id"], index, expected, actual))
    return differences


def always_wait(case, events):
    return "pending", "none"


def terminal_is_acceptance(case, events):
    if any(e["kind"] == "task" and e["data"]["status"] == "completed" for e in events):
        return "accept", "completed_candidate"
    return safe_judge(case, events)


def any_readback_is_acceptance(case, events):
    if any(e["kind"] == "readback" for e in events):
        return "accept", "completed_candidate"
    return safe_judge(case, events)


def cancel_ack_is_abort(case, events):
    if any(e["kind"] == "cancel_ack" for e in events):
        return "not_accepted", "aborted_candidate"
    return safe_judge(case, events)


def stop_without_inventory_is_abort(case, events):
    if any(e["kind"] == "stop_observed" for e in events):
        return "not_accepted", "aborted_candidate"
    return safe_judge(case, events)


def handoff_ack_is_acceptance(case, events):
    if any(e["kind"] == "handoff_ack" for e in events):
        return "accept", "completed_candidate"
    return safe_judge(case, events)


def main():
    positives = load("positive_cases.json")
    adversarial = load("adversarial_cases.json")
    cases = positives + adversarial
    oracle = load("expected_judgments.json")
    ids = [c["case_id"] for c in cases]
    if len(set(ids)) != len(ids) or set(ids) != set(oracle):
        raise ValueError("case IDs and expected judgments differ")
    for c in cases:
        if len(c["events"]) != len(oracle[c["case_id"]]):
            raise ValueError("missing oracle for " + c["case_id"])

    failures = check(cases, oracle, safe_judge)
    failed_ids = {row[0] for row in failures}
    for c in cases:
        case_id = c["case_id"]
        sequence = " -> ".join("/".join(pair) for pair in oracle[case_id])
        print(f"{case_id}: {'FAIL' if case_id in failed_ids else 'PASS'} ({sequence})")
    for row in failures:
        print("MISMATCH", row)

    # Deliberately defective checkers use the exact same vectors and oracle.
    # A control succeeds only if its specific target checkpoint detects it.
    controls = [
        ("always-pending", always_wait, ("C2", 4)),
        ("terminal-is-acceptance", terminal_is_acceptance, ("C1", 2)),
        ("any-readback-is-acceptance", any_readback_is_acceptance, ("C2", 3)),
        ("cancel-ack-is-abort", cancel_ack_is_abort, ("C3", 4)),
        ("stop-without-inventory-is-abort", stop_without_inventory_is_abort, ("C3", 6)),
        ("handoff-ack-is-acceptance", handoff_ack_is_acceptance, ("C4", 2)),
    ]
    detected = 0
    for name, checker, target in controls:
        differences = check(cases, oracle, checker)
        caught = any(row[:2] == target for row in differences)
        detected += int(caught)
        print(f"CONTROL {name}: {'DETECTED' if caught else 'MISSED'}; target={target}; mismatches={len(differences)}")

    # A missing required key is a fixture/implementation error, rather than
    # a domain-level invalid observation with an expected judgment.
    broken = dict(positives[0]["events"][0])
    del broken["data"]
    try:
        safe_judge(positives[0], [broken])
    except KeyError:
        error_propagates = True
    else:
        error_propagates = False
    print(f"INPUT ERROR PROPAGATION: {'PASS' if error_propagates else 'FAIL'}")

    checkpoints = sum(len(c["events"]) for c in cases)
    passed = not failures and detected == len(controls) and error_propagates
    print(f"SUMMARY positives={len(positives)-len(failed_ids.intersection(c['case_id'] for c in positives))}/{len(positives)} "
          f"adversarial={len(adversarial)-len(failed_ids.intersection(c['case_id'] for c in adversarial))}/{len(adversarial)} "
          f"checkpoints={checkpoints-len(failures)}/{checkpoints} controls={detected}/{len(controls)} "
          f"RESULT={'PASS' if passed else 'FAIL'}")
    return int(not passed)


if __name__ == "__main__":
    sys.exit(main())
