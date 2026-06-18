from __future__ import annotations

import argparse
import json
import logging
import sys

from .config import ConfigError, load_config
from .outputs import OutputError, build_outputs
from .service import run_loop, run_once


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Poll Chainlog/Search/Status sources and route alerts.")
    parser.add_argument("--config", required=True, help="Path to JSON/YAML config.")
    parser.add_argument("--mode", choices=["once", "loop"], default="once")
    parser.add_argument("--dry-run", action="store_true", help="Only print alerts as JSON.")
    parser.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    args = parser.parse_args(argv)

    logging.basicConfig(level=getattr(logging, args.log_level), format="%(levelname)s %(message)s")

    try:
        config = load_config(args.config)
        outputs_config = [{"type": "console"}] if args.dry_run else config["outputs"]
        outputs = build_outputs(outputs_config)
        if args.mode == "once":
            stats = run_once(config, outputs)
            print(json.dumps({"stats": stats}, sort_keys=True), file=sys.stderr)
            return 0
        run_loop(config, outputs)
        return 0
    except (ConfigError, OutputError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
