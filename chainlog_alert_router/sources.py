from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from .models import Event


class SourceError(RuntimeError):
    pass


def poll_sources(sources: list[dict[str, Any]], timeout_seconds: int = 10) -> list[Event]:
    events: list[Event] = []
    for source in sources:
        events.extend(poll_source(source, timeout_seconds=timeout_seconds))
    return events


def poll_source(source: dict[str, Any], timeout_seconds: int = 10) -> list[Event]:
    url = str(source["url"])
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "chainlog-alert-router/0.1",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise SourceError(f"Failed to poll source {source.get('name')}: {exc}") from exc

    return parse_source_payload(source, payload)


def parse_source_payload(source: dict[str, Any], payload: Any) -> list[Event]:
    source_name = str(source["name"])
    source_type = str(source.get("type", "chainlog")).lower()
    records = _extract_records(payload)
    return [_record_to_event(source_name, source_type, record) for record in records]


def _extract_records(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if not isinstance(payload, dict):
        return []

    for key in ("events", "results", "items", "monitors", "checks", "jobs", "alerts"):
        value = payload.get(key)
        if isinstance(value, list):
            return [item for item in value if isinstance(item, dict)]

    return [payload]


def _record_to_event(source_name: str, source_type: str, record: dict[str, Any]) -> Event:
    kind = _first(record, "kind", "type", "event", "category") or source_type
    status = _first(record, "status", "state", "health")
    severity = _first(record, "severity", "level", "priority") or _severity_from_status(status)
    message = _first(record, "message", "msg", "summary", "title", "description") or ""
    monitor = _first(record, "monitor", "monitor_name", "check", "name")
    job = _first(record, "job", "job_id", "job_name", "edgepower_job")
    edgepower_status = _first(record, "edgepower_status", "job_status", "result")
    timestamp = _first(record, "timestamp", "time", "created_at", "updated_at")
    url = _first(record, "url", "href", "link")
    return Event(
        source=source_name,
        kind=str(kind),
        severity=str(severity),
        message=str(message),
        monitor=str(monitor) if monitor is not None else None,
        status=str(status) if status is not None else None,
        job=str(job) if job is not None else None,
        edgepower_status=str(edgepower_status) if edgepower_status is not None else None,
        timestamp=str(timestamp) if timestamp is not None else None,
        url=str(url) if url is not None else None,
        raw=record,
    )


def _first(record: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in record and record[key] not in {None, ""}:
            return record[key]
    return None


def _severity_from_status(status: Any) -> str:
    normalized = str(status or "").lower()
    if normalized in {"down", "failed", "offline", "unhealthy", "error"}:
        return "error"
    return "info"
