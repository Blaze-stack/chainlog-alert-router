from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


SEVERITY_ORDER = {
    "debug": 0,
    "info": 1,
    "notice": 2,
    "warning": 3,
    "warn": 3,
    "error": 4,
    "critical": 5,
    "fatal": 5,
}


@dataclass(frozen=True)
class Event:
    """Normalized event shape used by sources, rules, and outputs."""

    source: str
    kind: str
    severity: str = "info"
    message: str = ""
    monitor: str | None = None
    status: str | None = None
    job: str | None = None
    edgepower_status: str | None = None
    timestamp: str | None = None
    url: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def severity_rank(self) -> int:
        return SEVERITY_ORDER.get(str(self.severity).lower(), 1)

    def fingerprint(self) -> str:
        parts = [
            self.source,
            self.kind,
            self.severity,
            self.message,
            self.monitor or "",
            self.status or "",
            self.job or "",
            self.edgepower_status or "",
        ]
        return "|".join(str(part).strip().lower() for part in parts)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "kind": self.kind,
            "severity": self.severity,
            "message": self.message,
            "monitor": self.monitor,
            "status": self.status,
            "job": self.job,
            "edgepower_status": self.edgepower_status,
            "timestamp": self.timestamp,
            "url": self.url,
            "raw": self.raw,
        }


@dataclass(frozen=True)
class Alert:
    rule: str
    event: Event
    dedup_key: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule": self.rule,
            "dedup_key": self.dedup_key,
            "event": self.event.to_dict(),
        }
