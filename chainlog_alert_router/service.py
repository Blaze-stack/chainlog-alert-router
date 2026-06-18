from __future__ import annotations

import logging
import time
from typing import Any

from .dedup import DedupStore
from .outputs import Output, send_alerts
from .rules import evaluate_rules
from .sources import poll_sources

LOGGER = logging.getLogger(__name__)


def run_once(config: dict[str, Any], outputs: list[Output]) -> dict[str, int]:
    settings = config.get("settings", {})
    timeout_seconds = int(settings.get("timeout_seconds", 10))
    max_alerts_per_run = int(settings.get("max_alerts_per_run", 10))
    state_file = str(settings.get("state_file", ".chainlog-alert-router-state.json"))
    dedup_ttl_seconds = int(settings.get("dedup_ttl_seconds", 3600))

    events = poll_sources(config["sources"], timeout_seconds=timeout_seconds)
    alerts = evaluate_rules(events, config["rules"])

    store = DedupStore(state_file, ttl_seconds=dedup_ttl_seconds)
    fresh_alerts = []
    duplicates = 0
    for alert in alerts:
        if store.is_duplicate(alert.dedup_key):
            duplicates += 1
            continue
        fresh_alerts.append(alert)
        if len(fresh_alerts) >= max_alerts_per_run:
            break

    if fresh_alerts:
        send_alerts(outputs, fresh_alerts)
        for alert in fresh_alerts:
            store.mark(alert.dedup_key)
    store.save()

    return {
        "events": len(events),
        "matched": len(alerts),
        "sent": len(fresh_alerts),
        "duplicates": duplicates,
    }


def run_loop(config: dict[str, Any], outputs: list[Output], stop_after: int | None = None) -> None:
    settings = config.get("settings", {})
    interval_seconds = max(5, int(settings.get("interval_seconds", 60)))
    iterations = 0
    while True:
        try:
            stats = run_once(config, outputs)
            LOGGER.info("poll complete: %s", stats)
        except Exception:
            LOGGER.exception("poll failed")
        iterations += 1
        if stop_after is not None and iterations >= stop_after:
            return
        time.sleep(interval_seconds)
