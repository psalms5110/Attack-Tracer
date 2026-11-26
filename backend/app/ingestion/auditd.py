"""Explicit opt-in ingestion for immutable, single-host native Audit exports."""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from app.ingestion.event_identity import generate_event_id
from app.ingestion.pipeline import IngestionErrorRecord, IngestionReport, _build_record_locator
from app.normalizers.auditd import normalize_auditd
from app.normalizers.common_event import NormalizationError
from app.parsers.auditd import AuditdParseError, parse_auditd_line

@dataclass
class AuditdIngestionReport(IngestionReport):
    """Count supported observations, failures and records outside the projection."""

    skipped_records: int = 0


def ingest_auditd_file(path: str | Path, *, source_id: str, host: str) -> AuditdIngestionReport:
    """Report supported execution records, fail closed on duplicates in a file.

    Other record types and non-exec syscalls are outside this projection.
    Their absence in events is not evidence of benign activity. File-level
    errors propagate. Use one stable source ID per immutable export.
    """
    if any(not isinstance(v, str) or not v.strip() or v != v.strip()
           for v in (source_id, host)):
        raise ValueError("Explicit reviewed source_id and host required")
    log_path = Path(path)
    candidates = []
    errors = []
    skipped_records = 0
    def error(line_number, exc):
        errors.append(IngestionErrorRecord(
            source_id=source_id, record_locator=_build_record_locator(log_path, line_number),
            error_type=type(exc).__name__, error_message=str(exc),
            raw_record="[OMITTED: auditd raw record]",
        ))
    # LF-delimited physical lines only: never split on ASCII group separators
    # or embedded CR. The parser validates the optional enrichment boundary.
    with log_path.open(encoding="utf-8", newline="\n") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip(" \t\r\n"):
                continue
            try:
                parsed = parse_auditd_line(line)
                if parsed is not None:
                    candidates.append((number, parsed))
                else:
                    skipped_records += 1
            except AuditdParseError as exc:
                error(number, exc)
    keys = Counter((p["timestamp"], p["audit_serial"]) for _, p in candidates)
    events = []
    for number, parsed in candidates:
        try:
            if keys[(parsed["timestamp"], parsed["audit_serial"])] != 1:
                raise AuditdParseError("Duplicate execution SYSCALL identity in export")
            events.append(normalize_auditd(
                parsed, event_id=generate_event_id(source_id, f"line:{number}"),
                source_id=source_id, record_locator=_build_record_locator(log_path, number),
                host=host,
            ))
        except (AuditdParseError, NormalizationError) as exc:
            error(number, exc)
    return AuditdIngestionReport(events=events, errors=errors, skipped_records=skipped_records)
