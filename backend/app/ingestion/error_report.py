"""JSONL persistence for ingestion error reports."""

import json
from pathlib import Path

from app.ingestion.pipeline import IngestionReport


def write_error_report(
    report: IngestionReport,
    path: str | Path,
) -> int:
    """Write ingestion errors to a new JSONL file without overwriting.

    Returns the number of error records written.
    Raises FileExistsError if the destination already exists.
    """
    output_path = Path(path)

    with output_path.open("x", encoding="utf-8", newline="\n") as file:
        for error in report.errors:
            record = {
                "source_id": error.source_id,
                "record_locator": error.record_locator,
                "error_type": error.error_type,
                "error_message": error.error_message,
                "raw_record": error.raw_record,
            }
            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    return len(report.errors)