#!/usr/bin/env python3
"""Synthetic application-level acceptance checker, separate from MCP and Core validation."""

from __future__ import annotations

import hashlib


STATUS = {"working", "input_required", "completed", "failed", "cancelled"}
TERMINAL = {"completed", "failed", "cancelled"}
ROLES = {
    "handoff_sent": "requester",
    "handoff_ack": "executor",
    "start": "executor",
    "task": "executor",
    "baseline_readback": "reader",
    "readback": "reader",
    "cancel_requested": "requester",
    "cancel_ack": "executor",
    "stop_observed": "observer",
    "effect_inventory": "observer",
}


class InvalidObservation(ValueError):
    """Explicit violation of the normalized fixture contract."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise InvalidObservation(message)


def digest(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def readback_matches(case: dict, observed: dict) -> bool:
    return (
        observed["revision"] == case["expected_revision"]
        and digest(observed["content"]) == case["expected_sha256"]
    )


def judge(case: dict, events: list[dict]) -> tuple[str, str]:
    """Return report acceptance recommendation and possible Core closure projection.

    Actor names and observations are trusted synthetic fixture inputs. No real
    identity, authorization, provenance or MCP-wire validation is performed.
    """
    actors = case["actors"]
    require(len(set(actors.values())) == len(actors) == 4, "roles must be distinct")
    require(set(actors) == {"requester", "executor", "reader", "observer"}, "roles")
    sent = acknowledged = started = requested = cancel_ack = stopped = False
    task_status = None
    result = None
    result_tick = None
    readback = None
    matching_readback_seen = False
    baseline_report = None
    unexplained_readback = False
    inventory = None
    observed_effects: set[str] = set()
    inventory_conflict = False
    unresolved_obligations: set[str] = set()
    ack_before_stop = False
    continuing_after_stop = False
    previous = 0

    for event in events:
        kind = event["kind"]
        tick = event["tick"]
        require(type(tick) is int and tick > previous, "non-increasing observation time")
        previous = tick
        require(event["work_id"] == case["work_id"], "wrong work identity")
        require(event["attempt_id"] == case["attempt_id"], "wrong attempt identity")
        require(kind in ROLES, "unknown observation kind")
        require(event["actor"] == actors[ROLES[kind]], "untrusted observation actor")
        data = event["data"]

        if kind == "handoff_sent":
            require(case["handoff"] and not sent and not started, "handoff send order")
            sent = True
        elif kind == "handoff_ack":
            require(sent and not acknowledged and not started, "handoff acknowledgement order")
            acknowledged = True
        elif kind == "start":
            require(not started and (not case["handoff"] or acknowledged), "start order")
            require(task_status not in TERMINAL, "start observation after terminal task")
            started = True
        elif kind == "task":
            require(data["task_id"] == case["task_id"], "wrong protocol task")
            status = data["status"]
            require(status in STATUS, "unknown MCP task state")
            require(task_status not in TERMINAL, "terminal task revised")
            task_status = status
            if stopped and status in {"working", "input_required"}:
                continuing_after_stop = True
            if status == "completed":
                result = data["result"]
                require(type(result["isError"]) is bool, "invalid tool error flag")
                require(isinstance(result["revision"], str), "invalid result revision")
                result_tick = tick
            else:
                require("result" not in data, "result outside completed task")
        elif kind in {"baseline_readback", "readback"}:
            require(data["report_id"] == case["report_id"], "wrong report")
            require(data["scope"] == case["scope"], "wrong readback scope")
            require(isinstance(data["revision"], str), "invalid readback revision")
            require(isinstance(data["content"], str), "invalid report content")
            fingerprint = (data["revision"], digest(data["content"]))
            if kind == "baseline_readback":
                require(not started and baseline_report is None, "baseline must be a single pre-start observation")
                baseline_report = fingerprint
            else:
                readback = (tick, data)
                matching_readback_seen |= readback_matches(case, data)
                # After the start observation, an unclassified report at the
                # same location may be a delivered effect missing from the
                # inventory, whether it becomes available before or after the
                # stop observation. An unchanged pre-start report supplies no
                # observed difference; the separate complete inventory remains
                # necessary.
                if started and fingerprint != baseline_report:
                    unexplained_readback = True
        elif kind == "cancel_requested":
            require(data["task_id"] == case["task_id"], "wrong cancellation target")
            require(started and not requested and task_status not in TERMINAL, "cancel request order")
            requested = True
        elif kind == "cancel_ack":
            require(data["task_id"] == case["task_id"], "wrong cancellation ack target")
            require(requested and not cancel_ack, "cancel acknowledgement order")
            cancel_ack = True
        elif kind == "stop_observed":
            require(started and requested and not stopped, "stop observation order")
            stopped = True
            ack_before_stop = cancel_ack
        elif kind == "effect_inventory":
            require(stopped and data["scope"] == case["scope"], "inventory before stop or wrong scope")
            require(type(data["complete"]) is bool, "invalid effect completeness")
            for key in ("effects", "open_obligations"):
                require(isinstance(data[key], list) and all(isinstance(x, str) for x in data[key]), key)
            require(set(data["effects"]) <= {"draft_written", "report_delivered", "unknown"}, "effect vocabulary")
            known_effects = set(data["effects"]) - {"unknown"}
            # A complete inventory cannot silently retract known effects.
            # A complete inventory containing an unknown effect is contradictory.
            # This fixture has no correction/withdrawal or obligation resolution event.
            if data["complete"] and (
                not observed_effects <= known_effects or "unknown" in data["effects"]
            ):
                inventory_conflict = True
            observed_effects.update(known_effects)
            unresolved_obligations.update(data["open_obligations"])
            inventory = data

    if requested:
        # C3 covers an acknowledged cancel followed by independently observed
        # stop, a retained draft effect, and no delivery or cleanup in scope.
        # Competing terminal reports or delivery evidence need another policy.
        if result is not None and result["isError"]:
            return "not_accepted", "none"
        if (
            task_status in {"completed", "failed"}
            or matching_readback_seen
            or continuing_after_stop
            or unexplained_readback
        ):
            return "pending", "none"
        if (
            ack_before_stop and stopped and inventory and inventory["complete"]
            and not inventory_conflict
            and set(inventory["effects"]) == {"draft_written"}
            and observed_effects == {"draft_written"}
            and not unresolved_obligations
        ):
            return "not_accepted", "aborted_candidate"
        return "pending", "none"

    if result is None:
        return "pending", "none"
    if result["isError"]:
        return "not_accepted", "none"
    if not started or readback is None or readback[0] <= result_tick:
        return "pending", "none"
    observed = readback[1]
    if (
        result["revision"] != case["expected_revision"]
        or not readback_matches(case, observed)
    ):
        return "not_accepted", "none"
    return "accept", "completed_candidate"
