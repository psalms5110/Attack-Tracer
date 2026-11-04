
"""File-based ingestion pipeline with per-record error reporting."""

from dataclasses import dataclass
from pathlib import Path

from app.ingestion.event_identity import (
    EventIdentityError,
    generate_event_id,
)
from app.normalizers.common_event import (
    NormalizationError,
    normalize_nginx,
    normalize_suricata,
)
from app.parsers.nginx import LogParseError, parse_nginx_line
from app.parsers.suricata import (
    SuricataParseError,
    parse_suricata_line,
)


@dataclass
class IngestionErrorRecord:
    """An in-memory record describing a failed source line."""

    source_id: str
    record_locator: str
    error_type: str
    error_message: str
    raw_record: str


@dataclass
class IngestionReport:
    """Results from processing a log file."""

    events: list[dict]
    errors: list[IngestionErrorRecord]


def _ingest_file(
    path: str | Path,
    *,
    source_id: str,
    parser,
    normalizer,
    parser_error_type: type[Exception],
    host: str | None = None,
) -> IngestionReport:
    log_path = Path(path)

    # File-level errors, such as missing files or decoding failures,
    # are intentionally propagated to the caller.
    lines = log_path.read_text(encoding="utf-8").splitlines()

    events = []
    errors = []

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            continue

        record_locator = f"line:{line_number}"

        try:
            parsed = parser(line)
            event_id = generate_event_id(source_id, record_locator)

            event = normalizer(
                parsed,
                event_id=event_id,
                source_id=source_id,
                record_locator=record_locator,
                host=host,
            )

        except (
            parser_error_type,
            NormalizationError,
            EventIdentityError,
        ) as exc:
            errors.append(
                IngestionErrorRecord(
                    source_id=source_id,
                    record_locator=record_locator,
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                    raw_record=line,
                )
            )
            continue

        events.append(event)

    return IngestionReport(events=events, errors=errors)


def ingest_nginx_file(
    path: str | Path,
    *,
    source_id: str,
    host: str | None = None,
) -> IngestionReport:
    """Ingest a Nginx log file and continue after record-level errors."""
    return _ingest_file(
        path,
        source_id=source_id,
        parser=parse_nginx_line,
        normalizer=normalize_nginx,
        parser_error_type=LogParseError,
        host=host,
    )


def ingest_suricata_file(
    path: str | Path,
    *,
    source_id: str,
    host: str | None = None,
) -> IngestionReport:
    """Ingest a Suricata JSONL file and continue after record-level errors."""
    return _ingest_file(
        path,
        source_id=source_id,
        parser=parse_suricata_line,
        normalizer=normalize_suricata,
        parser_error_type=SuricataParseError,
        host=host,
    )
