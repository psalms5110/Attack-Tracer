"""Command-line entry point for file-based log ingestion."""

import argparse
import os
import sys
import tempfile
from pathlib import Path

from app.ingestion.auditd import ingest_auditd_file
from app.ingestion.error_report import write_error_report
from app.ingestion.event_report import write_event_report
from app.ingestion.pipeline import (
    IngestionReport,
    ingest_nginx_file,
    ingest_suricata_file,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Ingest Nginx, Suricata and optional native RAW/ENRICHED auditd logs into JSONL reports."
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
    parser.add_argument("--auditd", help="Path to an immutable native RAW or ENRICHED auditd export")
    parser.add_argument("--auditd-source-id", help="Reviewed unique auditd source identifier")
    parser.add_argument("--auditd-host", help="Reviewed auditd host identifier")
    parser.add_argument(
        "--output-dir",
        required=True,
        help="Directory for generated JSONL reports",
    )
    return parser


def _publish_reports(
    reports: list[tuple[IngestionReport, Path, Path]],
    output_dir: Path,
) -> None:
    """Stage all reports, then publish without overwriting existing files.

    If publication fails, remove files created by this invocation.
    Staging and final files are on the same filesystem.
    """
    output_paths = [
        path
        for _, event_path, error_path in reports
        for path in (event_path, error_path)
    ]

    existing = [path for path in output_paths if path.exists()]
    if existing:
        names = ", ".join(str(path) for path in existing)
        raise FileExistsError(
            f"Output file(s) already exist; refusing to overwrite: {names}"
        )

    published: list[Path] = []

    with tempfile.TemporaryDirectory(
        prefix=".ingestion-staging-",
        dir=output_dir,
    ) as staging_name:
        staging_dir = Path(staging_name)

        staged_paths: list[tuple[Path, Path]] = []

        for index, (report, event_path, error_path) in enumerate(reports):
            staged_event = staging_dir / f"{index}-events.jsonl"
            staged_error = staging_dir / f"{index}-errors.jsonl"

            write_event_report(report, staged_event)
            write_error_report(report, staged_error)

            staged_paths.extend([
                (staged_event, event_path),
                (staged_error, error_path),
            ])

        try:
            for staged_path, final_path in staged_paths:
                # os.link fails if final_path already exists.
                # Unlike replace(), it does not overwrite existing data.
                os.link(staged_path, final_path)
                published.append(final_path)

        except Exception:
            for path in reversed(published):
                try:
                    path.unlink()
                except OSError:
                    pass
            raise


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    audit_options = (args.auditd, args.auditd_source_id, args.auditd_host)
    audit_enabled = any(value is not None for value in audit_options)
    if audit_enabled:
        if any(value is None or not value.strip() or value != value.strip()
               for value in audit_options):
            parser.error("--auditd, --auditd-source-id and --auditd-host must be supplied together")
        source_ids = (args.nginx_source_id, args.suricata_source_id, args.auditd_source_id)
        if any(not value.strip() or value != value.strip() for value in source_ids):
            parser.error("All source identifiers must be non-empty and trimmed")
        if len(set(source_ids)) != 3:
            parser.error("The three source identifiers must be distinct")
    output_dir = Path(args.output_dir)

    try:
        output_dir.mkdir(parents=True, exist_ok=True)

        nginx_report = ingest_nginx_file(
            args.nginx,
            source_id=args.nginx_source_id,
        )
        suricata_report = ingest_suricata_file(
            args.suricata,
            source_id=args.suricata_source_id,
        )

        reports = [
            (
                nginx_report,
                output_dir / "events-nginx.jsonl",
                output_dir / "errors-nginx.jsonl",
            ),
            (
                suricata_report,
                output_dir / "events-suricata.jsonl",
                output_dir / "errors-suricata.jsonl",
            ),
        ]

        audit_report = None
        if audit_enabled:
            audit_report = ingest_auditd_file(
                args.auditd, source_id=args.auditd_source_id, host=args.auditd_host,
            )
            reports.append((
                audit_report,
                output_dir / "events-auditd.jsonl",
                output_dir / "errors-auditd.jsonl",
            ))

        _publish_reports(reports, output_dir)

        print(f"Nginx 수집 성공: {len(nginx_report.events)}")
        print(f"Nginx 수집 실패: {len(nginx_report.errors)}")
        print(f"Suricata 수집 성공: {len(suricata_report.events)}")
        print(f"Suricata 수집 실패: {len(suricata_report.errors)}")
        if audit_report is not None:
            print(f"auditd 수집 성공: {len(audit_report.events)}")
            print(f"auditd 수집 실패: {len(audit_report.errors)}")
            print(f"auditd 지원 범위 외 기록: {audit_report.skipped_records}")
            print("auditd 미지원 기록은 정상 판정을 의미하지 않습니다.")
        print(f"출력 디렉터리: {output_dir.resolve()}")

        return 0

    except (OSError, ValueError) as exc:
        print(f"수집 실패: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())