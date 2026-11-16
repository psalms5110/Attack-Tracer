"""Read-only WEB-001 Suricata archive inventory and immutable binding checker.

This utility never modifies raw archives, manifests, application code, or DBs.
Its checks establish byte-level consistency, not authenticity of a Lab Run.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

WINDOW_START = "2026-10-24T17:46:12Z"
WINDOW_END = "2026-10-24T17:48:05Z"
BINDING_COLUMNS = (
    "archive_sha256", "raw_line_number", "raw_record_sha256",
    "event_timestamp_utc", "source_type", "sanitized_record_locator",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def utc(value: str) -> datetime:
    if not isinstance(value, str) or not value:
        raise ValueError("missing timestamp")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("timestamp lacks timezone")
    return stamp.astimezone(timezone.utc)


def canonical_timestamp(value: str) -> str:
    return utc(value).isoformat().replace("+00:00", "Z")


def classify_request(url: str) -> str | None:
    if not isinstance(url, str):
        return None
    parsed = urlsplit(url)
    if parsed.path.rstrip("/") != "/vulnerabilities/sqli":
        return None
    params = parse_qs(parsed.query, keep_blank_values=True)
    ids = params.get("id", [])
    if not ids:
        return "page"
    if ids == ["1"]:
        return "normal"
    if ids == ["1'"]:
        return "quote"
    return "other"


def scan_archive(path: Path, start: datetime, end: datetime) -> dict:
    """Return classification and hashes only; never print raw JSON or URLs."""
    if not path.is_file():
        raise ValueError("archive path is not a regular file")
    file_hash = sha256_file(path)  # Hash COMPRESSED bytes for .gz.
    rows = []
    malformed = 0
    timestamp_errors = 0
    total = 0
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as stream:
        for index, binary_line in enumerate(stream, 1):
            line = binary_line.rstrip(b"\r\n")
            if not line.strip():
                continue
            total += 1
            try:
                record = json.loads(line.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                malformed += 1
                continue
            if not isinstance(record, dict) or record.get("event_type") != "http":
                continue
            try:
                stamp = utc(record.get("timestamp"))
            except (ValueError, TypeError):
                timestamp_errors += 1
                continue
            if not (start <= stamp <= end):
                continue
            http = record.get("http")
            if not isinstance(http, dict):
                continue
            kind = classify_request(http.get("url"))
            if kind not in ("page", "normal", "quote"):
                continue
            rows.append({
                "archive_sha256": file_hash,
                "raw_line_number": index,
                "raw_record_sha256": hashlib.sha256(line).hexdigest(),
                "event_timestamp_utc": stamp.isoformat().replace("+00:00", "Z"),
                "source_type": "suricata",
                "request_kind": kind,
                "method_get": http.get("http_method") == "GET",
                "status_200": str(http.get("status")) == "200",
            })
    return {
        "file_basename": path.name,
        "archive_sha256": file_hash,
        "records_examined": total,
        "invalid_json_records": malformed,
        "invalid_http_timestamps": timestamp_errors,
        "candidates": rows,
    }


def manifest_summary(path: Path) -> dict:
    """Legacy CSV is descriptive only, not automatically an archive mapping."""
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames:
            raise ValueError("manifest header missing")
        if len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError("manifest has duplicate columns")
        count = sum(1 for _ in reader)
        return {
            "columns": reader.fieldnames,
            "row_count": count,
            "immutable_archive_binding_present": all(
                k in reader.fieldnames for k in BINDING_COLUMNS
            ),
            "status": "schema_inventory_only_not_evidence_verified",
        }


def verify_binding(binding: Path, scans: list[dict], expected_count: int) -> list[str]:
    """Check a separately reviewed sidecar, without assuming filename stability."""
    with binding.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or not set(BINDING_COLUMNS).issubset(reader.fieldnames):
            return ["binding missing required immutable columns"]
        rows = list(reader)
    issues: list[str] = []
    if len(rows) != expected_count:
        issues.append("binding row count differs from expected")
    indexed = {}
    matched = set()
    for archive in scans:
        for row in archive["candidates"]:
            key = (row["archive_sha256"], str(row["raw_line_number"]))
            if key in indexed:
                issues.append("duplicate archive-and-line in supplied archives")
            indexed[key] = row
    seen = set()
    for idx, row in enumerate(rows, 1):
        key = (row.get("archive_sha256", ""), row.get("raw_line_number", ""))
        if key in seen:
            issues.append(f"binding row {idx}: duplicate archive-and-line")
        seen.add(key)
        matching = indexed.get(key)
        if matching is None:
            issues.append(f"binding row {idx}: archive hash/line not found among candidate records")
            continue
        matched.add(key)
        if row.get("raw_record_sha256") != matching["raw_record_sha256"]:
            issues.append(f"binding row {idx}: record SHA-256 differs")
        try:
            time_matches = canonical_timestamp(row.get("event_timestamp_utc", "")) == matching["event_timestamp_utc"]
        except (TypeError, ValueError):
            time_matches = False
        if not time_matches:
            issues.append(f"binding row {idx}: UTC timestamp differs")
        if row.get("source_type") != "suricata":
            issues.append(f"binding row {idx}: wrong source type")
        if not row.get("sanitized_record_locator", "").strip():
            issues.append(f"binding row {idx}: no link to sanitized input")
        if not matching["method_get"] or not matching["status_200"]:
            issues.append(f"binding row {idx}: HTTP method or status differs from experiment")
    if len(indexed) != expected_count:
        issues.append("archive candidate count differs from expected")
    if matched != set(indexed):
        issues.append("binding does not cover all scanned candidate records")
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only WEB-001 raw archive audit")
    parser.add_argument("--archive", type=Path, action="append", required=True,
                        help="Explicit Suricata .gz or .jsonl file; may repeat")
    parser.add_argument("--start", default=WINDOW_START)
    parser.add_argument("--end", default=WINDOW_END)
    parser.add_argument("--expected-count", type=int, default=3)
    parser.add_argument("--legacy-manifest", type=Path,
                        help="Print only legacy CSV column names and row count")
    parser.add_argument("--reviewed-binding", type=Path,
                        help="Verify separately reviewed immutable source mapping CSV")
    args = parser.parse_args(argv)
    try:
        start, end = utc(args.start), utc(args.end)
        if start > end or not (1 <= args.expected_count <= 100):
            raise ValueError("invalid UTC window or expected count")
        if len({p.resolve() for p in args.archive}) != len(args.archive):
            raise ValueError("duplicate archive paths")
        scans = [scan_archive(p, start, end) for p in args.archive]
        issues = []
        all_rows = [row for item in scans for row in item["candidates"]]
        if any(x["invalid_json_records"] or x["invalid_http_timestamps"] for x in scans):
            issues.append("malformed JSON or HTTP timestamps in an archive")
        if any(not x["method_get"] or not x["status_200"] for x in all_rows):
            issues.append("WEB-001 HTTP method or status mismatch")
        if args.expected_count == 3 and sorted(x["request_kind"] for x in all_rows) != ["normal", "page", "quote"]:
            issues.append("WEB-001 request signature set is incomplete or ambiguous")
        if args.reviewed_binding:
            issues.extend(verify_binding(args.reviewed_binding, scans, args.expected_count))
        elif len(all_rows) != args.expected_count:
            issues.append("candidate count does not match expected WEB-001 observations")
        status = "BYTE_BINDING_MATCH_NOT_AUTHENTICATED" if args.reviewed_binding and not issues else (
            "CANDIDATES_FOUND_NOT_SOURCE_VERIFIED" if not issues else "REQUIRES_REVIEW"
        )
        report = {
            "status": status,
            "expected_utc_window": [args.start, args.end],
            "expected_http_count": args.expected_count,
            "archives": scans,
            "legacy_manifest": manifest_summary(args.legacy_manifest) if args.legacy_manifest else None,
            "issues": issues,
            "external_original_authenticity_verified": False,
            "note": (
                "Archive and line hashes prove bytes matched the supplied sidecar only. "
                "Original custody, sanitized locator mapping and anonymization "
                "correctness require separate reviewer confirmation."
            ),
        }
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if not issues else 2
    except (OSError, ValueError, EOFError, gzip.BadGzipFile) as exc:
        # Do not echo raw records, paths, or private CSV cell values.
        print(f"Audit failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
