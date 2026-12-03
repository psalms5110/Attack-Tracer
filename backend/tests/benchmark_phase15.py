
"""Reproducible Phase 15 ingestion and PostgreSQL save benchmark."""

from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import delete, func, select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_ROOT.parent
sys.path.insert(0, str(BACKEND_ROOT))

from app.database import create_database_engine
from app.ingestion.pipeline import (
    ingest_nginx_file,
    ingest_suricata_file,
)
from app.repositories.postgres import (
    PostgresEventRepository,
    events_table,
)


REPETITIONS = 200
BATCH_COUNT = 10
BATCH_SIZE = 18
ID_PREFIX = "phase15-bench-"

NGINX_PATH = PROJECT_ROOT / "lab/samples/nginx/baseline-001.log"
SURICATA_PATH = PROJECT_ROOT / "lab/samples/suricata/baseline-001.jsonl"


def percentile_nearest_rank(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    rank = max(1, int((percentile * len(ordered)) + 0.999999))
    return ordered[rank - 1]


def ingest_once():
    nginx = ingest_nginx_file(
        NGINX_PATH,
        source_id="phase15-baseline-nginx",
        host="phase15-test-host",
    )
    suricata = ingest_suricata_file(
        SURICATA_PATH,
        source_id="phase15-baseline-suricata",
        host="phase15-test-host",
    )
    return nginx, suricata


def run_ingestion_benchmark() -> dict:
    nginx, suricata = ingest_once()
    events = nginx.events + suricata.events
    errors = nginx.errors + suricata.errors

    input_counts = {
        "nginx": sum(
            1 for line in NGINX_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ),
        "suricata": sum(
            1 for line in SURICATA_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ),
    }

    timings = []
    for _ in range(REPETITIONS):
        started = time.perf_counter()
        ingest_once()
        timings.append(time.perf_counter() - started)

    total_seconds = sum(timings)
    total_events = len(events) * REPETITIONS

    error_types = Counter(error.error_type for error in errors)
    event_ids = [event["event_id"] for event in events]

    return {
        "input_records": input_counts,
        "input_total": sum(input_counts.values()),
        "parsed_events_per_run": len(events),
        "errors_per_run": len(errors),
        "error_types_per_run": dict(error_types),
        "duplicate_event_ids_per_run": len(event_ids) - len(set(event_ids)),
        "repetitions": REPETITIONS,
        "processed_events": total_events,
        "total_seconds": total_seconds,
        "mean_ms_per_run": (total_seconds / REPETITIONS) * 1000,
        "p50_ms_per_run": percentile_nearest_rank(timings, 0.50) * 1000,
        "p95_ms_per_run": percentile_nearest_rank(timings, 0.95) * 1000,
        "throughput_events_per_second": (
            total_events / total_seconds if total_seconds else 0
        ),
        "measurement": "file read + parser + normalizer",
        "warmup_runs": 0,
    }


def run_postgres_benchmark() -> dict:
    if os.getenv("RUN_POSTGRES_TESTS") != "1":
        raise RuntimeError("RUN_POSTGRES_TESTS=1 is required.")

    if os.getenv("DB_NAME") != "capstone_test_db":
        raise RuntimeError("Only DB_NAME=capstone_test_db is permitted.")

    if os.getenv("DB_HOST") not in ("localhost", "127.0.0.1"):
        raise RuntimeError("Only a local PostgreSQL host is permitted.")

    if os.getenv("DB_PORT") != "5432":
        raise RuntimeError("Only DB_PORT=5432 is permitted.")

    engine = create_database_engine()
    repository = PostgresEventRepository(engine)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    event_ids = [
        f"{ID_PREFIX}{run_id}-{batch:02d}-{index:03d}"
        for batch in range(BATCH_COUNT)
        for index in range(BATCH_SIZE)
    ]

    try:
        with engine.connect() as connection:
            existing = connection.execute(
                select(func.count())
                .select_from(events_table)
                .where(events_table.c.event_id.like(f"{ID_PREFIX}%"))
            ).scalar_one()

        if existing:
            raise RuntimeError(
                f"Refusing to run: {existing} existing Phase 15 benchmark rows."
            )

        nginx, suricata = ingest_once()
        source_events = nginx.events + suricata.events

        if len(source_events) != BATCH_SIZE:
            raise RuntimeError(
                f"Expected {BATCH_SIZE} source events; got {len(source_events)}."
            )

        batch_timings = []
        success_count = 0
        failure_count = 0
        failure_types = Counter()

        for batch in range(BATCH_COUNT):
            started = time.perf_counter()

            for index, source_event in enumerate(source_events):
                event = dict(source_event)
                event["event_id"] = event_ids[
                    batch * BATCH_SIZE + index
                ]
                event["raw_ref"] = dict(source_event["raw_ref"])
                event["raw_ref"]["source_id"] = "phase15-postgres-benchmark"

                try:
                    repository.save(event)
                    success_count += 1
                except Exception as exc:
                    failure_count += 1
                    failure_types[type(exc).__name__] += 1

            batch_timings.append(time.perf_counter() - started)

        total_seconds = sum(batch_timings)

        with engine.connect() as connection:
            stored_count = connection.execute(
                select(func.count())
                .select_from(events_table)
                .where(events_table.c.event_id.in_(event_ids))
            ).scalar_one()
            if stored_count != success_count:
                raise RuntimeError(
                    "PostgreSQL benchmark write count mismatch: "
                    f"successful_writes={success_count}, "
                    f"stored_rows={stored_count}."
                )
        return {
            "database": os.getenv("DB_NAME"),
            "host": os.getenv("DB_HOST"),
            "port": os.getenv("DB_PORT"),
            "method": "PostgresEventRepository.save sequential single-row transactions",
            "batches": BATCH_COUNT,
            "events_per_batch": BATCH_SIZE,
            "attempted_writes": BATCH_COUNT * BATCH_SIZE,
            "successful_writes": success_count,
            "failed_writes": failure_count,
            "failure_types": dict(failure_types),
            "stored_rows_before_cleanup": stored_count,
            "total_seconds": total_seconds,
            "mean_batch_ms": (
                total_seconds / BATCH_COUNT
            ) * 1000,
            "p50_batch_ms": (
                percentile_nearest_rank(batch_timings, 0.50) * 1000
            ),
            "p95_batch_ms": (
                percentile_nearest_rank(batch_timings, 0.95) * 1000
            ),
            "throughput_events_per_second": (
                success_count / total_seconds if total_seconds else 0
            ),
        }

    finally:
        try:
            with engine.begin() as connection:
                connection.execute(
                    delete(events_table).where(
                        events_table.c.event_id.in_(event_ids)
                    )
                )

            with engine.connect() as connection:
                remaining = connection.execute(
                    select(func.count())
                    .select_from(events_table)
                    .where(events_table.c.event_id.in_(event_ids))
                ).scalar_one()

            if remaining:
                raise RuntimeError(
                    f"Benchmark cleanup incomplete: {remaining} rows remain."
                )
        finally:
            engine.dispose()


def main() -> None:
    report = {
        "benchmark": "Backend/Data Phase 15",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "python": sys.version,
        "ingestion": run_ingestion_benchmark(),
        "postgresql": run_postgres_benchmark(),
        "percentile_method": "nearest-rank",
        "scope_limitations": [
            "Synthetic BASE-001 sample files only.",
            "No Detection or Correlation engine measurement.",
            "No FastAPI or Frontend measurement.",
            "PostgreSQL writes are sequential single-row transactions.",
        ],
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
