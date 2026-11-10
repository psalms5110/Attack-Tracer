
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


# pipeline.py 위치 기준으로 프로젝트 저장소 루트 계산
PROJECT_ROOT = Path(__file__).resolve().parents[3]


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


def _build_record_locator(
    log_path: Path,
    line_number: int,
) -> str:
    """Build a traceable locator without exposing external directories."""
    resolved_path = log_path.resolve()
    project_root = PROJECT_ROOT.resolve()

    try:
        relative_path = resolved_path.relative_to(project_root)
        file_reference = relative_path.as_posix()
    except ValueError:
        # External files: expose only the filename, not the directory.
        file_reference = resolved_path.name

    return f"{file_reference}#L{line_number}"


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

                # Event ID 생성용 식별값은 기존 정책을 유지한다.
        identity_locator = f"line:{line_number}"

        # Raw Evidence 추적용 Locator는 실제 파일 경로를 사용한다.
        record_locator = _build_record_locator(
            log_path,
            line_number,
        )

        try:
            parsed = parser(line)
            event_id = generate_event_id(
                source_id,
                identity_locator,
            )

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
