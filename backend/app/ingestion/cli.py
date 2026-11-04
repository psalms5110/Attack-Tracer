
"""Command-line entry point for file-based log ingestion."""

import argparse
import sys
from pathlib import Path

from app.ingestion.error_report import write_error_report
from app.ingestion.event_report import write_event_report
from app.ingestion.pipeline import (
    IngestionReport,
    ingest_nginx_file,
    ingest_suricata_file,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ingest Nginx and Suricata logs into JSONL reports."
    )
    parser.add_argument("--nginx", required=True, help="Path to the Nginx log")
    parser.add_argument(
        "--suricata",
        required=True,
        help="Path to the Suricata JSONL log",
    )
    parser.add_argument(
        "--nginx-source-id",
        required=True,
        help="Stable source identifier for the Nginx input",
    )
    parser.add_argument(
        "--suricata-source-id",
        required=True,
        help="Stable source identifier for the Suricata input",
    )
    parser.add_argument(
        "--output-dir",
        required=True,
        help="Directory for generated JSONL reports",
    )
    return parser


def _write_reports(
    report: IngestionReport,
    *,
    event_path: Path,
    error_path: Path,
) -> None:
    write_event_report(report, event_path)
    write_error_report(report, error_path)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    output_dir = Path(args.output_dir)

    try:
        output_dir.mkdir(parents=True, exist_ok=True)

        output_paths = [
            output_dir / "events-nginx.jsonl",
            output_dir / "errors-nginx.jsonl",
            output_dir / "events-suricata.jsonl",
            output_dir / "errors-suricata.jsonl",
        ]

        # Fail before ingestion if any destination already exists.
        existing_paths = [path for path in output_paths if path.exists()]
        if existing_paths:
            names = ", ".join(str(path) for path in existing_paths)
            raise FileExistsError(
                f"Output file(s) already exist; refusing to overwrite: {names}"
            )

        nginx_report = ingest_nginx_file(
            args.nginx,
            source_id=args.nginx_source_id,
        )
        suricata_report = ingest_suricata_file(
            args.suricata,
            source_id=args.suricata_source_id,
        )

        _write_reports(
            nginx_report,
            event_path=output_paths[0],
            error_path=output_paths[1],
        )
        _write_reports(
            suricata_report,
            event_path=output_paths[2],
            error_path=output_paths[3],
        )

        print("Nginx")
        print(f"  수집 성공: {len(nginx_report.events)}")
        print(f"  수집 실패: {len(nginx_report.errors)}")
        print("Suricata")
        print(f"  수집 성공: {len(suricata_report.events)}")
        print(f"  수집 실패: {len(suricata_report.errors)}")
        print(f"출력 디렉터리: {output_dir.resolve()}")

        return 0

    except (OSError, ValueError) as exc:
        print(f"수집 실패: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
