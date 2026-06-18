from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, TextIO

from .models import Alert


class OutputError(RuntimeError):
    pass


class Output:
    def send(self, alerts: list[Alert]) -> None:
        raise NotImplementedError


class ConsoleOutput(Output):
    def __init__(self, stream: TextIO | None = None) -> None:
        self.stream = stream or sys.stdout

    def send(self, alerts: list[Alert]) -> None:
        for alert in alerts:
            print(json.dumps(alert.to_dict(), sort_keys=True), file=self.stream)


class DiscordWebhookOutput(Output):
    def __init__(self, webhook_url: str, username: str = "Chainlog Alert Router") -> None:
        self.webhook_url = webhook_url
        self.username = username
        _validate_http_url(webhook_url, "Discord webhook")

    def send(self, alerts: list[Alert]) -> None:
        for alert in alerts:
            body = {
                "username": self.username,
                "content": _discord_message(alert),
                "allowed_mentions": {"parse": []},
            }
            _post_json(self.webhook_url, body)


class ChainlogOutput(Output):
    def __init__(self, url: str, token: str | None = None) -> None:
        self.url = url
        self.token = token
        _validate_http_url(url, "Chainlog output")

    def send(self, alerts: list[Alert]) -> None:
        for alert in alerts:
            body = {
                "kind": "alerts.route",
                "severity": alert.event.severity,
                "message": alert.event.message,
                "rule": alert.rule,
                "dedup_key": alert.dedup_key,
                "event": alert.event.to_dict(),
            }
            headers = {}
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"
            _post_json(self.url, body, headers=headers)


def build_outputs(configs: list[dict[str, Any]]) -> list[Output]:
    outputs: list[Output] = []
    for config in configs:
        output_type = config["type"]
        if output_type == "console":
            outputs.append(ConsoleOutput())
        elif output_type == "discord":
            outputs.append(
                DiscordWebhookOutput(
                    webhook_url=str(config["webhook_url"]),
                    username=str(config.get("username", "Chainlog Alert Router")),
                )
            )
        elif output_type == "chainlog":
            outputs.append(
                ChainlogOutput(
                    url=str(config["url"]),
                    token=config.get("token"),
                )
            )
    return outputs


def send_alerts(outputs: list[Output], alerts: list[Alert]) -> None:
    for output in outputs:
        output.send(alerts)


def _post_json(url: str, body: dict[str, Any], headers: dict[str, str] | None = None) -> None:
    data = json.dumps(body).encode("utf-8")
    request_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "chainlog-alert-router/0.1",
    }
    request_headers.update(headers or {})
    request = urllib.request.Request(url, data=data, headers=request_headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            if response.status >= 400:
                raise OutputError(f"Output endpoint returned HTTP {response.status}")
    except urllib.error.URLError as exc:
        raise OutputError("Failed to send alert output") from exc


def _discord_message(alert: Alert) -> str:
    event = alert.event
    pieces = [
        f"[{event.severity.upper()}] {alert.rule}",
        event.message or event.kind,
        f"source={event.source}",
    ]
    if event.monitor:
        pieces.append(f"monitor={event.monitor}")
    if event.job:
        pieces.append(f"job={event.job}")
    return " | ".join(pieces)[:1900]


def _validate_http_url(url: str, label: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise OutputError(f"{label} URL must be http(s)")
