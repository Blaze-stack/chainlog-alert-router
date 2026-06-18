from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class ConfigError(ValueError):
    pass


def load_config(path: str | Path) -> dict[str, Any]:
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {config_path}")

    text = config_path.read_text(encoding="utf-8")
    suffix = config_path.suffix.lower()
    if suffix == ".json":
        data = json.loads(text)
    elif suffix in {".yaml", ".yml"}:
        data = _load_yaml(text)
    else:
        raise ConfigError("Config must be .json, .yaml, or .yml")

    if not isinstance(data, dict):
        raise ConfigError("Config root must be an object")
    _validate_config(data)
    return data


def _load_yaml(text: str) -> dict[str, Any]:
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise ConfigError(
            "YAML config requires PyYAML. Install with: pip install 'chainlog-alert-router[yaml]'"
        ) from exc
    data = yaml.safe_load(text)
    return data or {}


def _validate_config(data: dict[str, Any]) -> None:
    sources = data.get("sources", [])
    rules = data.get("rules", [])
    outputs = data.get("outputs", [])
    if not isinstance(sources, list) or not sources:
        raise ConfigError("Config requires at least one source")
    if not isinstance(rules, list) or not rules:
        raise ConfigError("Config requires at least one rule")
    if not isinstance(outputs, list) or not outputs:
        raise ConfigError("Config requires at least one output")

    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            raise ConfigError(f"sources[{index}] must be an object")
        if not source.get("name") or not source.get("url"):
            raise ConfigError(f"sources[{index}] requires name and url")

    for index, rule in enumerate(rules):
        if not isinstance(rule, dict):
            raise ConfigError(f"rules[{index}] must be an object")
        if not rule.get("name"):
            raise ConfigError(f"rules[{index}] requires name")
        if "match" not in rule or not isinstance(rule["match"], dict):
            raise ConfigError(f"rules[{index}] requires match object")

    for index, output in enumerate(outputs):
        if not isinstance(output, dict):
            raise ConfigError(f"outputs[{index}] must be an object")
        if output.get("type") not in {"console", "discord", "chainlog"}:
            raise ConfigError(f"outputs[{index}] type must be console, discord, or chainlog")
