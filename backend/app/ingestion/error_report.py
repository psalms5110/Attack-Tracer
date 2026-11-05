"""JSONL persistence for sanitized ingestion error reports."""

import json
from pathlib import Path

from app.ingestion.pipeline import IngestionReport
from app.normalizers.sanitization import sanitize_text


def write_error_report(
    report: IngestionReport,
    path: str | Path,
) -> int:
    """Write sanitized ingestion errors without overwriting existing files."""
    output_path = Path(path)

    with output_path.open("x", encoding="utf-8", newline="\n") as file:
        for error in report.errors:
            record = {
                "source_id": error.source_id,
                "record_locator": error.record_locator,
                "error_type": error.error_type,
                "error_message": sanitize_text(error.error_message),
                "raw_record": sanitize_text(error.raw_record),
            }
            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    return len(report.errors)