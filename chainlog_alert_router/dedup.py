from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any


class DedupStore:
    def __init__(self, path: str | Path, ttl_seconds: int = 3600) -> None:
        self.path = Path(path)
        self.ttl_seconds = ttl_seconds
        self.seen: dict[str, float] = {}
        self._load()

    def is_duplicate(self, key: str) -> bool:
        self.prune()
        timestamp = self.seen.get(key)
        if timestamp is None:
            return False
        return (time.time() - timestamp) < self.ttl_seconds

    def mark(self, key: str) -> None:
        self.seen[key] = time.time()

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "version": 1,
            "ttl_seconds": self.ttl_seconds,
            "seen": self.seen,
        }
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
        tmp.replace(self.path)

    def prune(self) -> None:
        now = time.time()
        self.seen = {
            key: timestamp
            for key, timestamp in self.seen.items()
            if (now - timestamp) < self.ttl_seconds
        }

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            data: dict[str, Any] = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self.seen = {}
            return
        seen = data.get("seen", {})
        if isinstance(seen, dict):
            self.seen = {
                str(key): float(value)
                for key, value in seen.items()
                if isinstance(value, (int, float))
            }
