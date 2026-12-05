"""Bounded synthetic concurrent workloads on the existing disposable CI service.

Called only after the guarded mapping benchmark populated its dedicated database.
No real source data, production bulk loader, external listener, or cleanup writes.
"""
from concurrent.futures import ThreadPoolExecutor
from statistics import mean, median
from threading import Barrier
from time import perf_counter_ns
import math
import os

from sqlalchemy import select, text
from app.repositories.postgres import events_table
from benchmark_response_guard import check_public_response
from seed_ci_mapping_workflow import _snapshot, require

WRITE_COUNT = 512
READ_COUNT = 64
WRITE_WORKERS = (1, 4)
READ_WORKERS = (1, 4, 8)
ROUTES = (
    "/api/v1/events?limit=100&offset=100",
    "/api/v1/detections?limit=100&offset=0",
    "/api/v1/incidents?limit=100&offset=0",
    "/api/v1/statistics/detections",
)


def _guard(engine):
    expected = {
        "GITHUB_ACTIONS": "true", "RUN_EPHEMERAL_PG_API_TESTS": "1",
        "RUN_CI_PERFORMANCE_BENCHMARK": "1", "DB_HOST": "127.0.0.1",
        "DB_PORT": "5432", "DB_NAME": "capstone_ci_ephemeral", "DB_USER": "capstone_ci",
    }
    require(all(os.getenv(k) == v for k, v in expected.items()),
            "Concurrent benchmark requires disposable CI")
    require(bool(os.getenv("GITHUB_RUN_ID")) and
            os.getenv("DB_PASSWORD") == os.getenv("GITHUB_RUN_ID"),
            "Unexpected disposable credential")
    require((engine.url.host, engine.url.port, engine.url.database, engine.url.username)
            == ("127.0.0.1", 5432, "capstone_ci_ephemeral", "capstone_ci"),
            "Unexpected benchmark engine")
    with engine.connect() as conn:
        require(conn.execute(text("SELECT current_database(), current_user")).one()
                == ("capstone_ci_ephemeral", "capstone_ci"), "Wrong database identity")


def _event(workers, number):
    identity = f"ci-concurrent-write-{workers}-{number:04d}"
    return dict(schema_version="0.1.0", event_id=identity,
                timestamp="2026-11-26T00:00:00Z", source_type="nginx",
                event_category="web", event_action="http_request",
                host=None, user=None, process=None, src_ip="192.0.2.100",
                src_port=None, dst_ip="198.51.100.50", dst_port=80,
                http={"method": "GET", "url_path": "/ci-benchmark", "status_code": 200},
                source_fields={}, raw_ref={"source_id": "ci-concurrent-only",
                "record_locator": f"fabricated:{identity}"},
                raw_event={"method": "GET", "status": 200})


def _measure(workers, jobs, operation, verify):
    """Bounded worker sets; latency excludes post-response checking."""
    require(workers in READ_WORKERS and len(jobs) % workers == 0,
            "Unexpected workload shape")
    barrier = Barrier(workers, timeout=15)

    def worker(index):
        barrier.wait()
        samples = []
        for job in jobs[index::workers]:
            start = perf_counter_ns()
            value = operation(job)
            elapsed = perf_counter_ns() - start
            require(elapsed > 0, "Invalid latency")
            verify(job, value)
            samples.append(elapsed)
        return samples

    start = perf_counter_ns()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(worker, i) for i in range(workers)]
        samples = [sample for future in futures for sample in future.result(timeout=120)]
    wall = perf_counter_ns() - start
    require(len(samples) == len(jobs) and wall > 0, "Incomplete workload")
    samples.sort()
    return dict(workers=workers, operations=len(samples), errors=0,
                wall_ns=wall, throughput_per_second=len(samples)*1e9/wall,
                mean_ns=mean(samples), p50_ns=median(samples),
                p95_nearest_rank_ns=samples[math.ceil(.95*len(samples))-1],
                max_ns=samples[-1])


def _checked_response(response):
    require(response.status_code == 200 and response.headers.get("cache-control") == "no-store",
            "Unexpected concurrent API response")
    body = response.json()
    check_public_response(body)
    return body


def run_concurrent(engine, client, repos):
    _guard(engine)
    initial = _snapshot(engine)
    require(sum(initial["events"].values()) == 256 and
            sum(initial["detections"].values()) == 128 and
            sum(initial["incidents"].values()) == 32,
            "Expected existing 32-incident synthetic benchmark population")
    writes = []
    for workers in WRITE_WORKERS:
        records = [_event(workers, n) for n in range(WRITE_COUNT)]
        ids = [r["event_id"] for r in records]
        before = _snapshot(engine)
        with engine.connect() as conn:
            require(conn.execute(select(events_table.c.event_id).where(
                events_table.c.event_id.in_(ids))).first() is None, "Write IDs already exist")
        result = _measure(workers, records, repos.events.save, lambda job, value: None)
        # Compare all stored columns with the expected records; no timing includes this check.
        expected = {r["event_id"]: repos.events._prepare_event(r) for r in records}
        with engine.connect() as conn:
            actual = {row["event_id"]: dict(row) for row in conn.execute(
                select(events_table).where(events_table.c.event_id.in_(ids))).mappings()}
        require(actual == expected, "Concurrent Event rows differ from expected")
        after = _snapshot(engine)
        require(all(not (rows - after[k]) for k, rows in before.items()),
                "Existing benchmark rows changed")
        require(all(sum(after[k].values())-sum(rows.values()) ==
                    (WRITE_COUNT if k == "events" else 0) for k, rows in before.items()),
                "Unexpected write delta")
        result.update(initial_event_count=sum(before["events"].values()),
                      final_event_count=sum(after["events"].values()),
                      rows_verified=len(actual))
        writes.append(result)

    before_reads = _snapshot(engine)
    expected = {}
    for route in ROUTES:
        response = client.get(route)
        body = _checked_response(response)
        if "/statistics/" not in route:
            resource = route.split("/")[3].split("?")[0]
            total = sum(before_reads[resource].values())
            offset = 100 if resource == "events" else 0
            require(body["total"] == total and body["limit"] == 100
                    and body["offset"] == offset
                    and len(body["items"]) == min(100, max(0, total-offset)),
                    "Unexpected baseline page")
        else:
            require(body["total"] == 128 and
                    sum(x["count"] for x in body["by_rule"]) == 128 and
                    sum(x["count"] for x in body["by_severity"]) == 128,
                    "Unexpected baseline statistics")
        expected[route] = response.content

    def verify(route, response):
        _checked_response(response)
        require(response.content == expected[route], "Concurrent response differs from baseline")

    jobs = list(ROUTES) * (READ_COUNT // len(ROUTES))
    reads = [_measure(workers, jobs, client.get, verify) for workers in READ_WORKERS]
    require(_snapshot(engine) == before_reads, "Concurrent reads modified database")
    return dict(dataset_kind="synthetic", transport="in_process_ASGI_TestClient",
                write_method="existing_single_event_transaction", write_tiers=writes,
                read_tiers=reads, read_routes=len(ROUTES), read_count_per_route=READ_COUNT//len(ROUTES),
                final_event_count=sum(before_reads["events"].values()),
                final_detection_count=128, final_incident_count=32,
                existing_rows_preserved=True, response_contract_verified=True,
                read_only_verified=True, real_lab_measured=False)
