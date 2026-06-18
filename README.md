# Chainlog Alert Router

Deployable Python rule engine that polls Chainlog, Search, and Status-style JSON endpoints and sends deduped alerts to console JSON, a Discord webhook, and/or a Chainlog `alerts.route` event.

## Features

- CLI service loop with `once` and `loop` modes.
- JSON config, plus YAML config when `PyYAML` is installed.
- Rule examples: kind equality, severity threshold, message contains, monitor down, failed EdgePower job.
- Outputs: console JSON, Discord webhook, Chainlog event POST.
- Local state-file dedup with TTL and `max_alerts_per_run` rate guard.
- No shell command execution and no credential printing.

## Install

```powershell
python -m pip install .
```

For YAML config support:

```powershell
python -m pip install ".[yaml]"
```

## Run

```powershell
chainlog-alert-router --config config.example.json --mode once --dry-run
chainlog-alert-router --config config.example.json --mode loop
```

`--dry-run` replaces configured outputs with console JSON.

## Config

See [config.example.json](config.example.json). Keep secrets out of source control. Webhook URLs and Chainlog tokens should be injected by your deployment environment.

Important safeguards:

- `settings.dedup_ttl_seconds` prevents repeated alerts for the same rule/event fingerprint.
- `settings.max_alerts_per_run` caps output volume from one poll cycle.
- Loop interval has a minimum of 5 seconds.
- Discord output disables broad mentions with `allowed_mentions: {"parse": []}`.

## Docker

```powershell
docker build -t chainlog-alert-router .
docker run --rm -v ${PWD}\config.example.json:/app/config.json chainlog-alert-router --config /app/config.json --mode once --dry-run
```

## Test

```powershell
python -m unittest discover -s tests
```
