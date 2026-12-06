"""Export minimal, sanitized HTTP observations for documented WEB-001/WEB-002.

Reads existing lab logs; does not contact the lab or execute test traffic.
The candidate manifest is NOT a final attack-ground-truth assertion.
"""

from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import gzip
import ipaddress
import json
import os
from pathlib import Path
import re
import sys
import stat
import zlib

EXPECTED = (
    ("WEB-001", "page_view", "2026-10-24T17:47:34Z", "GET", "/vulnerabilities/sqli/", 200),
    ("WEB-001", "normal_query", "2026-10-24T17:47:42Z", "GET", "/vulnerabilities/sqli/?id=1&Submit=Submit", 200),
    ("WEB-001", "sqli_test_input", "2026-10-24T17:47:48Z", "GET", "/vulnerabilities/sqli/?id=1%27&Submit=Submit", 200),
    ("WEB-002", "page_view", "2026-10-24T18:03:56Z", "GET", "/vulnerabilities/exec/", 200),
    ("WEB-002", "normal_post_by_experiment_order", "2026-10-24T18:04:31Z", "POST", "/vulnerabilities/exec/", 200),
    ("WEB-002", "test_post_by_experiment_order", "2026-10-24T18:04:50Z", "POST", "/vulnerabilities/exec/", 200),
)
NGINX = re.compile(
    r'^(?P<client>\S+) \S+ \S+ \[(?P<stamp>[^\]]+)\] '
    r'"(?P<method>[A-Z]+) (?P<uri>\S+) HTTP/(?P<version>[0-9.]+)" '
    r'(?P<status>\d{3}) (?P<size>\d+|-)(?=\s|$)'
)
# Restrict output to the two documented request paths; any other URI is excluded.
PATHS = {row[4] for row in EXPECTED}


def parse_time(value: str) -> datetime:
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("timestamp has no timezone")
    return result.astimezone(timezone.utc)


def _outside_git(path):
    if not path.is_absolute() or path != path.resolve(strict=False):
        raise ValueError("canonical absolute private path required")
    if any((p / ".git").exists() or (p / ".git").is_symlink()
           for p in (path, *path.parents)):
        raise ValueError("private input/output must be outside Git")


def _input_stamp(path):
    _outside_git(path)
    info = path.lstat()
    if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
            or info.st_mode & 0o077 or not info.st_mode & 0o400
            or info.st_nlink != 1):
        raise ValueError("private owned regular input required")
    return (info.st_dev, info.st_ino, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _snapshot(paths):
    result = {}
    seen = set()
    for path in paths:
        stamp = _input_stamp(path)
        if stamp[:2] in seen:
            raise ValueError("duplicate input file")
        seen.add(stamp[:2])
        result[path] = stamp
    return result


def open_log(path: Path):
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8", errors="strict")
    return path.open("rt", encoding="utf-8", errors="strict")


def parse_nginx(paths: list[Path]) -> list[dict]:
    result = []
    for path in paths:
        with open_log(path) as stream:
            for number, raw in enumerate(stream, 1):
                match = NGINX.match(raw)
                if not raw.strip():
                    continue
                if not match:
                    raise ValueError("unsupported Nginx record")
                if match["uri"] not in PATHS:
                    continue
                try:
                    stamp = datetime.strptime(match["stamp"], "%d/%b/%Y:%H:%M:%S %z")
                except ValueError as exc:
                    raise ValueError(f"{path.name}:{number}: bad nginx timestamp") from exc
                result.append(dict(
                    source=f"{path.name}:{number}", stamp=stamp.astimezone(timezone.utc),
                    client=match["client"], method=match["method"], uri=match["uri"],
                    version=match["version"], status=int(match["status"]), size=match["size"],
                ))
    return result


def parse_suricata(paths: list[Path]) -> list[dict]:
    result = []
    for path in paths:
        with open_log(path) as stream:
            for number, raw in enumerate(stream, 1):
                if not raw.strip():
                    continue
                try:
                    event = json.loads(raw)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"{path.name}:{number}: invalid EVE JSON") from exc
                if (not isinstance(event, dict)
                        or not isinstance(event.get("event_type"), str)
                        or not event["event_type"]):
                    raise ValueError("invalid EVE record")
                if event["event_type"] != "http":
                    continue
                http = event.get("http")
                if not isinstance(http, dict) or not isinstance(http.get("url"), str):
                    raise ValueError("invalid EVE HTTP record")
                if http["url"] not in PATHS:
                    continue
                try:
                    stamp = parse_time(event["timestamp"])
                    method, uri, status = http["http_method"], http["url"], http["status"]
                    source_ip, target_ip = event["src_ip"], event["dest_ip"]
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError(f"{path.name}:{number}: malformed EVE HTTP event") from exc
                if (not isinstance(method, str) or not method
                        or type(status) is not int or not 100 <= status <= 599):
                    raise ValueError(f"{path.name}:{number}: bad EVE method or status")
                result.append(dict(
                    source=f"{path.name}:{number}", stamp=stamp,
                    method=method, uri=uri, status=status,
                    client=source_ip, server=target_ip, flow=event.get("flow_id"),
                ))
    return result


def match(expected, observed: list[dict], kind: str, tolerance: float) -> list[dict]:
    used = set()
    matched = []
    for index, row in enumerate(expected):
        _, _, stamp, method, uri, status = row
        reference_time = parse_time(stamp)
        candidates = [i for i, item in enumerate(observed)
                      if item["method"] == method and item["uri"] == uri
                      and abs((item["stamp"] - reference_time).total_seconds()) <= tolerance]
        if len(candidates) != 1 or candidates[0] in used:
            raise ValueError(f"{kind}: expected row {index + 1} ({method} {uri} at {stamp}) "
                             f"matched {len(candidates)} records; review original logs")
        index_found = candidates[0]
        used.add(index_found)
        event = observed[index_found]
        if event["status"] != status:
            raise ValueError(f"{kind}: HTTP status differs from experiment notes for row {index + 1}")
        matched.append(event)
    return matched


def render(nginx_events: list[dict], suricata_events: list[dict]):
    # These six requests were documented as one test client in a single lab;
    # do not silently collapse multiple real clients into one fake identity.
    def address(value):
        if not isinstance(value, str) or "%" in value:
            raise ValueError("invalid observed IP")
        return str(ipaddress.ip_address(value))
    clients = {address(event["client"]) for event in nginx_events + suricata_events}
    targets = {address(event["server"]) for event in suricata_events}
    for event in suricata_events:
        flow = event["flow"]
        if flow is not None and (type(flow) is not int or not 0 < flow < 2**64):
            raise ValueError("invalid Suricata flow_id")
    if len(clients) != 1 or len(targets) != 1 or clients & targets:
        raise ValueError("inconsistent source/target IP mapping; review manually")
    web2_flows = [event["flow"] for event in suricata_events[3:]]
    if any(flow is None for flow in web2_flows) or len(set(web2_flows)) != 1:
        raise ValueError("WEB-002 flow_id does not match documented single-flow observation")
    nginx_lines = []
    eve_lines = []
    manifest = []
    flow_alias = {}
    for row, web, eve in zip(EXPECTED, nginx_events, suricata_events):
        scenario, action, _, method, uri, status = row
        utc_web = web["stamp"].strftime("%d/%b/%Y:%H:%M:%S +0000")
        nginx_lines.append(
            f'192.0.2.10 - - [{utc_web}] "{method} {uri} HTTP/{web["version"]}" '
            f'{status} {web["size"]} "-" "-"'
        )
        flow = eve["flow"]
        # A synthetic ID preserves equal-flow grouping without copying raw IDs.
        if flow is not None and flow not in flow_alias:
            flow_alias[flow] = len(flow_alias) + 1
        clean = {
            "timestamp": eve["stamp"].isoformat(timespec="microseconds").replace("+00:00", "Z"),
            "event_type": "http", "src_ip": "192.0.2.10", "dest_ip": "192.0.2.20",
            "http": {"url": uri, "http_method": method, "status": status},
        }
        if flow is not None:
            clean["flow_id"] = flow_alias[flow]
        eve_lines.append(json.dumps(clean, ensure_ascii=False, separators=(",", ":")))
        manifest.append({
            "experiment_id": scenario, "action_from_notes": action,
            "nginx_time_utc": web["stamp"].isoformat().replace("+00:00", "Z"),
            "suricata_time_utc": eve["stamp"].isoformat().replace("+00:00", "Z"),
            "http_method": method, "request_path": uri, "http_status": status,
            "input_basis": "URI_in_logs" if method == "GET" else "experiment_sequence_only_POST_body_unobserved",
            "validation_scope": "request_correspondence_only_NOT_final_ground_truth",
        })
    return nginx_lines, eve_lines, manifest


def write_private(folder: Path, web_lines, eve_lines, manifest) -> None:
    # No parent creation, overwrite, or output inside a working tree.
    _outside_git(folder)
    parent = folder.parent.lstat()
    if (not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.geteuid()
            or parent.st_mode & 0o077 or parent.st_mode & 0o700 != 0o700):
        raise ValueError("existing private output parent required")
    import io
    temp = io.StringIO()
    writer = csv.DictWriter(temp, fieldnames=list(manifest[0]))
    writer.writeheader()
    writer.writerows(manifest)
    outputs = {
        "web-001-002-nginx.log": "\n".join(web_lines) + "\n",
        "web-001-002-suricata.jsonl": "\n".join(eve_lines) + "\n",
        "web-001-002-candidate-matches.csv": temp.getvalue(),
    }
    folder.mkdir(mode=0o700, exist_ok=False)
    created = []
    try:
        folder.chmod(0o700)
        for name, value in outputs.items():
            path = folder / name
            handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            created.append(path)
            with os.fdopen(handle, "w", encoding="utf-8", newline="") as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(value)
    except BaseException:
        for path in created:
            path.unlink()
        folder.rmdir()
        raise


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Sanitize WEB-001 / WEB-002 documented HTTP observations offline")
    parser.add_argument("--nginx", type=Path, nargs="+", required=True)
    parser.add_argument("--suricata", type=Path, nargs="+", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--tolerance-seconds", type=float, default=3.0)
    args = parser.parse_args(argv)
    if not 0 <= args.tolerance_seconds <= 10:
        parser.error("tolerance must be 0..10 seconds")
    try:
        if os.name != "posix":
            raise ValueError("POSIX private workspace required")
        inputs = [*args.nginx, *args.suricata]
        before = _snapshot(inputs)
        web = match(EXPECTED, parse_nginx(args.nginx), "Nginx", args.tolerance_seconds)
        eve = match(EXPECTED, parse_suricata(args.suricata), "Suricata", args.tolerance_seconds)
        web_lines, eve_lines, manifest = render(web, eve)
        if before != _snapshot(inputs):
            raise ValueError("input metadata changed during read")
        write_private(args.output_dir, web_lines, eve_lines, manifest)
    except (OSError, ValueError, TypeError, OverflowError, EOFError, zlib.error, RecursionError):
        print("FAIL: invalid, ambiguous, changed or unreadable input/output; review privately", file=sys.stderr)
        return 1
    print("PASS: 6 documented requests matched in each source (WEB-001=3, WEB-002=3)")
    print("Sanitized candidate files written to private output directory")
    print("POST body and auditd evidence remain unverified; do not call this final Ground Truth")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
