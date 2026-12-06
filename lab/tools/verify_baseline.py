"""Offline BASE-001 Ground Truth consistency check (Python standard library only).

This checks correspondence of *sanitized observations* with a recorded lab
scenario. It is not an intrusion detector or proof of a causal relationship.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys


LAB_DIR = Path(__file__).resolve().parents[1]
DEFAULT_TRUTH = LAB_DIR / "scenarios/baseline/ground-truth.csv"
DEFAULT_NGINX = LAB_DIR / "samples/nginx/baseline-001.log"
DEFAULT_SURICATA = LAB_DIR / "samples/suricata/baseline-001.jsonl"

NGINX_RE = re.compile(
    r'^\S+ \S+ \S+ \[(?P<time>[^\]]+)\] '
    r'"(?P<method>[A-Z]+) (?P<path>\S+) HTTP/\d+(?:\.\d+)?" '
    r'(?P<status>\d{3})\b'
)
REQUIRED_COLUMNS = {
    "scenario_id", "timestamp_utc", "action", "label", "http_method",
    "request_path", "expected_sources", "note",
}


@dataclass(frozen=True)
class Request:
    timestamp: datetime
    method: str
    path: str
    status: int | None = None
    line: int = 0
    label: str | None = None
    expected_sources: frozenset[str] = frozenset()


@dataclass(frozen=True)
class Validation:
    expected: int
    nginx: int
    suricata: int
    ignored_eve: int
    issues: tuple[str, ...]

    @property
    def ok(self) -> bool:
        return not self.issues


def parse_utc(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("invalid timestamp") from exc
    if parsed.tzinfo is None:
        raise ValueError("timestamp is missing a UTC offset")
    if parsed.utcoffset().total_seconds() != 0:
        raise ValueError("expected UTC timestamp")
    return parsed.astimezone(timezone.utc)


def read_truth(path: Path) -> list[Request]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames or not REQUIRED_COLUMNS.issubset(reader.fieldnames):
            raise ValueError("ground truth CSV has missing required columns")
        result = []
        for line, row in enumerate(reader, start=2):
            if None in row or any(row.get(col) is None for col in REQUIRED_COLUMNS):
                raise ValueError(f"ground truth line {line}: wrong number of CSV fields")
            if row["scenario_id"] != "BASE-001" or row["label"] != "normal":
                raise ValueError(f"ground truth line {line}: unexpected scenario or label")
            sources = frozenset(s.strip() for s in row["expected_sources"].split("|"))
            if sources != {"nginx", "suricata"}:
                raise ValueError(f"ground truth line {line}: expected nginx|suricata")
            if not row["http_method"] or not row["request_path"].startswith("/"):
                raise ValueError(f"ground truth line {line}: malformed HTTP method/path")
            result.append(Request(
                timestamp=parse_utc(row["timestamp_utc"]), method=row["http_method"],
                path=row["request_path"], line=line, label=row["label"],
                expected_sources=sources,
            ))
    if not result:
        raise ValueError("ground truth CSV is empty")
    return result


def read_nginx(path: Path) -> list[Request]:
    events = []
    with path.open(encoding="utf-8") as file:
        for line, raw in enumerate(file, start=1):
            if not raw.strip():
                continue
            match = NGINX_RE.match(raw)
            if not match:
                raise ValueError(f"nginx line {line}: unsupported access log format")
            try:
                stamp = datetime.strptime(match["time"], "%d/%b/%Y:%H:%M:%S %z")
            except ValueError as exc:
                raise ValueError(f"nginx line {line}: invalid timestamp") from exc
            status = int(match["status"])
            if not 100 <= status <= 599:
                raise ValueError(f"nginx line {line}: invalid HTTP status")
            events.append(Request(
                timestamp=stamp.astimezone(timezone.utc),
                method=match["method"], path=match["path"],
                status=status, line=line,
            ))
    return events


def read_suricata(path: Path) -> tuple[list[Request], int]:
    events = []
    ignored = 0
    with path.open(encoding="utf-8") as file:
        for line, raw in enumerate(file, start=1):
            if not raw.strip():
                continue
            try:
                item = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Suricata line {line}: invalid JSON") from exc
            if not isinstance(item, dict):
                raise ValueError(f"Suricata line {line}: expected JSON object")
            if not isinstance(item.get("event_type"), str) or not item["event_type"]:
                raise ValueError(f"Suricata line {line}: invalid event_type")
            if item["event_type"] != "http":
                ignored += 1
                continue
            http = item.get("http")
            if not isinstance(http, dict):
                raise ValueError(f"Suricata line {line}: missing http object")
            try:
                timestamp = parse_utc(item["timestamp"])
                method, path, status = http["http_method"], http["url"], http["status"]
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"Suricata line {line}: missing/invalid HTTP fields") from exc
            if not isinstance(method, str) or not isinstance(path, str) or not path.startswith("/"):
                raise ValueError(f"Suricata line {line}: invalid HTTP method/path")
            if type(status) is not int or status < 100 or status > 599:
                raise ValueError(f"Suricata line {line}: invalid HTTP status")
            events.append(Request(timestamp, method, path, status, line))
    return events, ignored


def verify(
    truth: list[Request], nginx: list[Request], suricata: list[Request],
    tolerance_seconds: float = 2.0, ignored_eve: int = 0,
) -> Validation:
    if (isinstance(tolerance_seconds, bool)
            or not isinstance(tolerance_seconds, (int, float))
            or not 0 <= tolerance_seconds <= 60):
        raise ValueError("tolerance_seconds must be between 0 and 60")
    issues: list[str] = []
    matched_by_source: dict[str, dict[int, Request]] = {}

    for name, observed in (("nginx", nginx), ("suricata", suricata)):
        candidates = [
            [i for i, item in enumerate(observed)
             if item.method == expected.method and item.path == expected.path
             and abs((item.timestamp - expected.timestamp).total_seconds())
             <= tolerance_seconds]
            for expected in truth
        ]
        references = Counter(i for choices in candidates for i in choices)
        matched: dict[int, Request] = {}
        unmatched = set(range(len(observed)))
        for expected, choices in zip(truth, candidates):
            if not choices:
                issues.append(f"{name}: missing match for Ground Truth CSV line {expected.line}")
                continue
            if len(choices) != 1 or references[choices[0]] != 1:
                issues.append(f"{name}: ambiguous match for Ground Truth CSV line {expected.line}")
                continue
            index = choices[0]
            unmatched.remove(index)
            matched[expected.line] = observed[index]
        for i in sorted(unmatched):
            issues.append(f"{name}: unmatched extra HTTP event on input line {observed[i].line}")
        matched_by_source[name] = matched

    # Status is not present in the Ground Truth CSV: compare source observations,
    # without inferring the meaning of an HTTP 200 / 302 response.
    for expected in truth:
        web = matched_by_source["nginx"].get(expected.line)
        ids = matched_by_source["suricata"].get(expected.line)
        if web and ids and web.status != ids.status:
            issues.append(f"HTTP status mismatch for Ground Truth CSV line {expected.line}")

    return Validation(len(truth), len(nginx), len(suricata), ignored_eve, tuple(issues))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate BASE-001 sanitized HTTP observations")
    parser.add_argument("--ground-truth", type=Path, default=DEFAULT_TRUTH)
    parser.add_argument("--nginx", type=Path, default=DEFAULT_NGINX)
    parser.add_argument("--suricata", type=Path, default=DEFAULT_SURICATA)
    parser.add_argument("--tolerance-seconds", type=float, default=2.0)
    args = parser.parse_args(argv)
    try:
        truth = read_truth(args.ground_truth)
        nginx = read_nginx(args.nginx)
        suricata, ignored = read_suricata(args.suricata)
        result = verify(truth, nginx, suricata, args.tolerance_seconds, ignored)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("ERROR: invalid or unreadable BASE-001 input/configuration", file=sys.stderr)
        return 2

    print(f"BASE-001: Ground Truth={result.expected}, Nginx={result.nginx}, "
          f"Suricata HTTP={result.suricata}, ignored EVE non-HTTP={result.ignored_eve}")
    for issue in result.issues:
        print(f"FAIL: {issue}")
    if result.ok:
        print("PASS: all Ground Truth rows matched in both log sources; HTTP statuses agree")
        print("NOTE: correspondence is not proof of attack, identity, or causal linkage")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
