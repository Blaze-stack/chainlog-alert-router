from __future__ import annotations

import hashlib
from typing import Any

from .models import Alert, Event, SEVERITY_ORDER


def evaluate_rules(events: list[Event], rules: list[dict[str, Any]]) -> list[Alert]:
    alerts: list[Alert] = []
    for event in events:
        for rule in rules:
            if matches_rule(event, rule.get("match", {})):
                rule_name = str(rule["name"])
                alerts.append(
                    Alert(
                        rule=rule_name,
                        event=event,
                        dedup_key=dedup_key(rule_name, event),
                    )
                )
    return alerts


def matches_rule(event: Event, match: dict[str, Any]) -> bool:
    if not match:
        return False

    if "kind" in match and str(event.kind).lower() != str(match["kind"]).lower():
        return False

    if "severity_at_least" in match:
        threshold = SEVERITY_ORDER.get(str(match["severity_at_least"]).lower())
        if threshold is None or event.severity_rank < threshold:
            return False

    if "message_contains" in match:
        needle = str(match["message_contains"]).lower()
        haystack = str(event.message or "").lower()
        if needle not in haystack:
            return False

    if match.get("monitor_down") is True:
        if str(event.kind).lower() not in {"monitor", "status", "heartbeat"}:
            return False
        if str(event.status or "").lower() not in {"down", "failed", "offline", "unhealthy"}:
            return False

    if match.get("failed_edgepower_job") is True:
        if str(event.kind).lower() not in {"edgepower.job", "job", "edgepower"}:
            return False
        edgepower_status = str(event.edgepower_status or event.status or "").lower()
        if edgepower_status not in {"failed", "error", "crashed", "timeout"}:
            return False

    equals = match.get("equals", {})
    if equals:
        if not isinstance(equals, dict):
            return False
        for field, expected in equals.items():
            actual = getattr(event, field, None)
            if str(actual).lower() != str(expected).lower():
                return False

    return True


def dedup_key(rule_name: str, event: Event) -> str:
    material = f"{rule_name}|{event.fingerprint()}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
