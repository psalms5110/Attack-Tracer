"""Verify WEB-001 original archives through the 2026-11-04 Common Events.

Input originals and sanitized logs remain private. The script never changes them.
Optional localhost Evidence API checks prove stored reference consistency only.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import os
import re
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlsplit
from urllib.request import (
    HTTPRedirectHandler,
    ProxyHandler,
    Request,
    build_opener,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "backend"))
from app.ingestion.event_identity import generate_event_id  # noqa: E402


class AuditFailure(Exception):
    """Verification failed without printing private source records."""


def ensure(condition: bool, code: str) -> None:
    if not condition:
        raise AuditFailure(code)


def utc(value: str) -> datetime:
    ensure(isinstance(value, str) and bool(value), "TIMESTAMP_MISSING")
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AuditFailure("TIMESTAMP_INVALID") from exc
    ensure(stamp.tzinfo is not None, "TIMESTAMP_TIMEZONE_MISSING")
    return stamp.astimezone(timezone.utc)


def canonical(value: str) -> str:
    return utc(value).isoformat().replace("+00:00", "Z")


def request_signature(value: str):
    ensure(isinstance(value, str), "REQUEST_URI_INVALID")
    uri = urlsplit(value)
    return uri.path.rstrip("/"), parse_qs(uri.query, keep_blank_values=True)


def request_kind(value: str) -> str:
    path, query = request_signature(value)
    ensure(path == "/vulnerabilities/sqli", "UNEXPECTED_HTTP_PATH")
    ids = query.get("id", [])
    if not ids:
        return "page"
    if ids == ["1"]:
        return "normal"
    if ids == ["1'"]:
        return "quote"
    raise AuditFailure("UNEXPECTED_SQLI_PARAMETER")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_manifest(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        required = {
            "step", "nginx_time_utc", "suricata_time_utc",
            "method", "path", "status",
            "nginx_original_locator", "suricata_original_locator",
        }
        ensure(len(fields) == len(set(fields)), "MANIFEST_DUPLICATE_COLUMNS")
        ensure(required.issubset(fields), "MANIFEST_SCHEMA_MISMATCH")
        rows = list(reader)
    ensure(len(rows) == 3, "MANIFEST_EXPECTED_THREE_ROWS")
    ensure(
        [request_kind(row["path"]) for row in rows] ==
        ["page", "normal", "quote"],
        "MANIFEST_WEB001_SEQUENCE_MISMATCH",
    )
    for row in rows:
        ensure(row["method"] == "GET" and row["status"] == "200",
               "MANIFEST_METHOD_OR_STATUS_MISMATCH")
    return rows


def locator_line(value: str, source: str) -> int:
    ensure(isinstance(value, str), "ORIGINAL_LOCATOR_MISSING")
    prefix = "access.log" if source == "nginx" else "eve.json"
    match = re.fullmatch(
        rf"({re.escape(prefix)}(?:\.\d+)?(?:\.gz)?):line:(\d+)", value
    )
    ensure(match is not None, "ORIGINAL_LOCATOR_FORMAT_MISMATCH")
    number = int(match.group(2))
    ensure(number > 0, "ORIGINAL_LINE_INVALID")
    return number


def load_rows(path: Path, expected: int) -> list[bytes]:
    rows = path.read_bytes().splitlines()
    ensure(len(rows) == expected, "SANITIZED_ROW_COUNT_MISMATCH")
    return rows


def load_events(path: Path) -> list[dict]:
    rows = path.read_text(encoding="utf-8").splitlines()
    ensure(len(rows) == 3, "COMMON_EVENT_COUNT_MISMATCH")
    try:
        items = [json.loads(row) for row in rows]
    except json.JSONDecodeError as exc:
        raise AuditFailure("COMMON_EVENT_INVALID_JSON") from exc
    ensure(all(isinstance(obj, dict) for obj in items), "COMMON_EVENT_NOT_OBJECT")
    return items


def indexed_raw_records(path: Path, locations: list[int]) -> dict[int, bytes]:
    needed = set(locations)
    ensure(len(needed) == 3, "ORIGINAL_LINES_NOT_UNIQUE")
    ensure(path.is_file(), "ARCHIVE_NOT_FOUND")
    found = {}
    # A single scan preserves actual 1-based line numbers in the archive.
    with gzip.open(path, "rb") as stream:
        for i, line in enumerate(stream, 1):
            if i in needed:
                found[i] = line.rstrip(b"\r\n")
            if i >= max(needed):
                break
    ensure(set(found) == needed, "ORIGINAL_LINES_NOT_FOUND")
    return found


def nginx_http(raw: bytes) -> tuple[str, str, str, str]:
    match = re.search(
        r'\[([^\]]+)\]\s+"([^"]+)"\s+(\d{3})\b',
        raw.decode("utf-8"),
    )
    ensure(match is not None, "NGINX_FORMAT_MISMATCH")
    timestamp, req, status = match.groups()
    parts = req.split()
    ensure(len(parts) >= 2, "NGINX_REQUEST_INVALID")
    try:
        instant = datetime.strptime(
            timestamp, "%d/%b/%Y:%H:%M:%S %z"
        ).astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except ValueError as exc:
        raise AuditFailure("NGINX_TIMESTAMP_INVALID") from exc
    return instant, parts[0], parts[1], status


def suricata_http(raw: bytes) -> tuple[str, str, str, str]:
    try:
        obj = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AuditFailure("SURICATA_JSON_INVALID") from exc
    ensure(isinstance(obj, dict) and obj.get("event_type") == "http",
           "SURICATA_NOT_HTTP")
    http = obj.get("http")
    ensure(isinstance(http, dict), "SURICATA_HTTP_MISSING")
    return (
        canonical(obj.get("timestamp")),
        http.get("http_method"),
        http.get("url"),
        str(http.get("status")),
    )


def check_http(
    actual: tuple[str, str, str, str],
    manifest_row: dict,
    source: str,
) -> None:
    stamp, method, uri, status = actual
    ensure(utc(stamp) == utc(manifest_row[f"{source}_time_utc"]),
           "HTTP_TIMESTAMP_MISMATCH")
    ensure(method == manifest_row["method"], "HTTP_METHOD_MISMATCH")
    ensure(status == manifest_row["status"], "HTTP_STATUS_MISMATCH")
    ensure(request_signature(uri) == request_signature(manifest_row["path"]),
           "HTTP_URI_MISMATCH")


def inspect_evidence_api(
    base_url: str,
    mapped: list[dict],
) -> int:
    parsed = urlsplit(base_url)
    ensure(
        parsed.scheme == "http"
        and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
        and parsed.username is None and parsed.password is None
        and not parsed.query and not parsed.fragment
        and (parsed.path.rstrip("/") in {"", "/api/v1"}),
        "API_URL_REQUIRES_LOOPBACK_HTTP",
    )
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = build_opener(ProxyHandler({}), NoRedirect())
    root = base_url.rstrip("/")
    if not root.endswith("/api/v1"):
        root += "/api/v1"
    hits = 0
    for row in mapped:
        url = root + "/events/" + quote(row["event_id"], safe="") + "/evidence"
        try:
            with opener.open(Request(url, method="GET"), timeout=5) as response:
                ensure(response.status == 200, "API_RESPONSE_INVALID")
                payload = json.loads(response.read(1024 * 1024))
        except HTTPError as exc:
            if exc.code == 404:
                raise AuditFailure("API_EVENT_NOT_STORED") from exc
            raise AuditFailure("API_HTTP_ERROR") from exc
        except (URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise AuditFailure("API_UNREACHABLE_OR_INVALID") from exc

        ensure(payload.get("event_id") == row["event_id"], "API_EVENT_ID_MISMATCH")
        ensure(payload.get("source_type") == row["source_type"],
               "API_SOURCE_TYPE_MISMATCH")
        ensure(payload.get("raw_ref") == row["raw_ref"], "API_RAW_REF_MISMATCH")
        ensure("redacted_raw_event" in payload and "redacted" in payload,
               "API_EVIDENCE_CONTRACT_MISMATCH")
        hits += 1
    return hits


def verify(
    base: Path,
    archives: dict[str, Path],
    api_base_url: str | None,
    expected_hashes: dict[str, str] | None = None,
) -> dict:
    manifest = load_manifest(base / "web001-manifest.csv")
    mapping = []
    for source in ("nginx", "suricata"):
        ext = "log" if source == "nginx" else "jsonl"
        name = f"web001-{source}.{ext}"
        input_records = load_rows(base / name, 3)
        events = load_events(base / "detection-results" / f"events-{source}.jsonl")
        archive = archives[source]
        archive_hash = sha256(archive)
        if expected_hashes is not None:
            ensure(
                archive_hash == expected_hashes.get(source, "").lower(),
                "ARCHIVE_SHA256_MISMATCH",
            )
        origin_lines = [
            locator_line(row[f"{source}_original_locator"], source)
            for row in manifest
        ]
        origins = indexed_raw_records(archive, origin_lines)
        known_ids = set()
        for index, (row, entry, event, number) in enumerate(
            zip(manifest, input_records, events, origin_lines), 1
        ):
            record = origins[number]
            get_http = nginx_http if source == "nginx" else suricata_http
            raw_http = get_http(record)
            sanitized_http = get_http(entry)
            check_http(raw_http, row, source)
            check_http(sanitized_http, row, source)
            ensure(
                utc(raw_http[0]) == utc(sanitized_http[0]) and
                raw_http[1:] == sanitized_http[1:],
                "ORIGINAL_SANITIZED_HTTP_MISMATCH",
            )
            ref = event.get("raw_ref")
            ensure(isinstance(ref, dict), "EVENT_RAW_REF_INVALID")
            source_id = f"WEB-001-{source}"
            expected_old = f"line:{index}"
            expected_new = f"{name}#L{index}"
            ensure(ref.get("source_id") == source_id,
                   "EVENT_SOURCE_ID_MISMATCH")
            ensure(ref.get("record_locator") in {expected_old, expected_new},
                   "EVENT_LOCATOR_MISMATCH")
            ensure(event.get("source_type") == source,
                   "EVENT_SOURCE_TYPE_MISMATCH")
            ensure(utc(event.get("timestamp")) == utc(row[f"{source}_time_utc"]),
                   "EVENT_TIMESTAMP_MISMATCH")
            ensure(event.get("event_action") == "http_request",
                   "EVENT_ACTION_MISMATCH")
            http = event.get("http")
            ensure(isinstance(http, dict), "EVENT_HTTP_MISSING")
            ensure(http.get("method") == row["method"] and
                   str(http.get("status_code")) == row["status"],
                   "EVENT_METHOD_OR_STATUS_MISMATCH")
            ensure(request_signature(http.get("url_path")) ==
                   request_signature(row["path"]),
                   "EVENT_URI_MISMATCH")
            event_id = event.get("event_id")
            ensure(event_id == generate_event_id(source_id, expected_old),
                   "EVENT_IDENTITY_MISMATCH")
            ensure(event_id not in known_ids, "EVENT_ID_DUPLICATE")
            known_ids.add(event_id)
            mapping.append({
                "source_type": source,
                "manifest_row": index,
                "event_id": event_id,
                "raw_ref": ref,
                "event_timestamp_utc": canonical(row[f"{source}_time_utc"]),
                "archive_sha256": archive_hash,
                "archive_label": archive.name,
                "raw_line_number": number,
                "raw_record_sha256": hashlib.sha256(record).hexdigest(),
                "sanitized_record_locator": f"{name}#L{index}",
                "sanitized_record_sha256": hashlib.sha256(entry).hexdigest(),
            })

    ensure(len(mapping) == 6 and len({x["event_id"] for x in mapping}) == 6,
           "CHAIN_NOT_SIX_UNIQUE_EVENTS")
    api_count = inspect_evidence_api(api_base_url, mapping) if api_base_url else 0
    return {
        "schema_version": "web001-provenance-bridge-v1",
        "status": "LOCAL_API_REFERENCES_MATCH" if api_base_url else
                  "OFFLINE_CHAIN_VERIFIED_API_NOT_TESTED",
        "original_record_checks": 6,
        "sanitized_record_checks": 6,
        "event_identity_checks": 6,
        "api_evidence_reference_checks": api_count,
        "archive_hash_pin_verified": expected_hashes is not None,
        "archive_original_2026_11_04_identity_proven": False,
        "api_resolves_archived_file": False,
        "limitations": (
            "Checks metadata/URI matching and original bytes of supplied archives. "
            "Does not cryptographically prove historical Nov 4 custody, "
            "full anonymization equivalence or archive retrieval via Evidence API."
        ),
        "links": mapping,
    }


def private_write(path: Path, document: dict) -> None:
    output = path.expanduser().resolve()
    ensure(not output.is_relative_to(REPO_ROOT), "OUTPUT_MUST_BE_OUTSIDE_REPOSITORY")
    ensure(output.parent.is_dir(), "OUTPUT_PARENT_MISSING")
    ensure(
        stat.S_IMODE(output.parent.stat().st_mode) & 0o077 == 0,
        "OUTPUT_PARENT_MUST_BE_PRIVATE",
    )
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    data = (json.dumps(document, ensure_ascii=False, indent=2) + "\n").encode()
    fd = os.open(output, flags, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    except Exception:
        output.unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify WEB-001 archives → manifest → sanitized logs → Common Events"
    )
    parser.add_argument("--base-dir", type=Path, required=True,
                        help="Private WEB-001 folder on Kali")
    parser.add_argument("--nginx-archive", type=Path, required=True)
    parser.add_argument("--suricata-archive", type=Path, required=True)
    parser.add_argument("--expected-nginx-sha256", required=True)
    parser.add_argument("--expected-suricata-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True,
                        help="New private JSON; existing files will not be overwritten")
    parser.add_argument("--api-base-url", default=None,
                        help="Optional local read-only API, e.g. http://127.0.0.1:8000")
    args = parser.parse_args(argv)
    try:
        pins = {
            "nginx": args.expected_nginx_sha256,
            "suricata": args.expected_suricata_sha256,
        }
        ensure(
            all(re.fullmatch(r"[0-9a-fA-F]{64}", value) for value in pins.values()),
            "EXPECTED_SHA256_INVALID",
        )
        report = verify(
            args.base_dir,
            {"nginx": args.nginx_archive, "suricata": args.suricata_archive},
            args.api_base_url,
            pins,
        )
        private_write(args.output, report)
    except (AuditFailure, OSError, UnicodeError, ValueError, EOFError,
            json.JSONDecodeError, gzip.BadGzipFile) as exc:
        code = exc.args[0] if isinstance(exc, AuditFailure) else type(exc).__name__
        print(f"FAIL: {code}", file=sys.stderr)
        return 2
    print(
        f"PASS: {report['status']}; original=6 sanitized=6 events=6 "
        f"api={report['api_evidence_reference_checks']}"
    )
    print("Private bridge JSON created; do not commit or attach it to PRs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
