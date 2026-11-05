"""Read Common Event JSONL and print conservative DET-002 results as JSONL.

Usage (from detection-correlation/):
    python -m detection_engine.cli --input path/to/events-nginx.jsonl
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .rules import detect_det002


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run DET-002 on Common Event JSONL")
    parser.add_argument("--input", type=Path, required=True, help="Normalized Event JSONL")
    args = parser.parse_args(argv)

    try:
        # Read and validate before printing so malformed input won't produce
        # a seemingly successful partial stream of Detection Results.
        events = []
        with args.input.open("r", encoding="utf-8") as file:
            for line_no, line in enumerate(file, start=1):
                if not line.strip():
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    raise ValueError(f"line {line_no}: invalid JSON") from None
                if not isinstance(record, dict):
                    raise ValueError(f"line {line_no}: expected JSON object")
                events.append(record)

        output = []
        for line_no, event in enumerate(events, start=1):
            try:
                detection = detect_det002(event)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"record {line_no}: {exc}") from exc
            if detection is not None:
                output.append(json.dumps(detection, ensure_ascii=False))

        for line in output:
            print(line)
        return 0
    except (OSError, ValueError) as exc:
        # Never log raw input; it can contain credentials or tokens.
        print(f"Detection failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
