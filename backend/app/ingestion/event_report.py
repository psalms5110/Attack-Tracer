
"""JSONL persistence for normalized ingestion events."""

import json
from pathlib import Path

from app.ingestion.pipeline import IngestionReport


def write_event_report(
    report: IngestionReport,
    path: str | Path,
) -> int:
    """Write normalized events to a new JSONL file without overwriting.

    Returns the number of events written.
    Raises FileExistsError if the destination already exists.
    """
    output_path = Path(path)

    with output_path.open("x", encoding="utf-8", newline="\n") as file:
        for event in report.events:
            file.write(
                json.dumps(
                    event,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
                + "\n"
            )

    return len(report.events)
