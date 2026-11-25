"""Bounded synthetic CPU/wall-time benchmark, not a Lab accuracy test.

Run from detection-correlation/tests with the existing dev dependencies.
Reuses fabricated Scenario B fixture only. No input files, DB, network or
real review. Timing comparisons are descriptive, not CI pass thresholds.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import asdict
import gc
import json
import os
import platform
from statistics import median
import sys
from time import perf_counter_ns
import tracemalloc

from detection_engine.scenario_b_runner import analyze_reviewed_run
from detection_engine.scenario_b_replay import verify_reviewed_report
from detection_engine.scenario_b_diagnostics import diagnose_reviewed_run
from detection_engine.scenario_b_workflow import build_run_package
from test_scenario_b import ScenarioBTests, BASE, stamp, web

MIN_EVENTS, MAX_EVENTS = 8, 10_000
EXPECTED_COUNTS = {"DET-001": 1, "DET-002": 2, "DET-003": 1, "DET-004": 1}


def dataset(size):
    if type(size) is not int or not MIN_EVENTS <= size <= MAX_EVENTS:
        raise ValueError("size outside supported synthetic range")
    sample = ScenarioBTests()
    sample.setUp()
    # The inherited unit fixtures share a placeholder raw_ref between host
    # and outbound observations. Give the benchmark its own distinct locator
    # and regenerate the synthetic link fingerprint before analysis.
    sample.f["raw_ref"] = dict(sample.f["raw_ref"], record_locator="benchmark-outbound-record")
    sample.ho = sample.out_link(sample.h, sample.f)
    events = list(sample.events)
    if len(events) != MIN_EVENTS:
        raise ValueError("unexpected base fixture size")
    # Fixed single candidate, approximately 50:50 benign HTTP and unrelated
    # UDP flow noise. Not random, not a high-cardinality detection workload.
    for i in range(size - MIN_EVENTS):
        eid = f"benchmark_noise_{i:06d}"
        if i % 2 == 0:
            event = web(eid, "nginx", 130 + (i % 60), src="192.0.2.99")
            event["http"]["url_path"] = "/benchmark/normal"
        else:
            event = dict(sample.events[0], event_id=eid, timestamp=stamp(130 + (i % 60)),
                         src_ip="192.0.2.99", dst_ip="192.0.2.20", dst_port=53,
                         source_fields={"proto": "UDP", "flow_id": 1000 + i},
                         raw_ref={"source_id": "synthetic_run_1", "record_locator": eid})
        events.append(event)
    review = dict(verified_run=dict(sample.manifest, event_ids=[e["event_id"] for e in events]),
                  identity=asdict(sample.identity), endpoint=asdict(sample.endpoint),
                  web_host_links=[sample.wh], host_outbound_links=[sample.ho],
                  http_candidate=sample.http)
    return events, review


def _check(report, size):
    if (report["status"] != "candidate_preview" or report["event_count"] != size
            or report["detection_counts"] != EXPECTED_COUNTS):
        raise ValueError("benchmark fixture no longer produces expected candidate")
    incident = report["canonical_preview"]["incident"]
    if (len(incident["event_ids"]), len(incident["detection_ids"]),
            len(incident["correlation_reasons"])) != (8, 5, 4):
        raise ValueError("benchmark fixture membership differs")
    if any(eid.startswith("benchmark_noise_") for eid in incident["event_ids"]):
        raise ValueError("benchmark noise joined candidate")


def _measure(operation, expected, *, repeats, warmups, memory):
    # Validation and collection before each measured interval are not timed.
    for _ in range(warmups):
        if operation() != expected:
            raise ValueError("warmup result differs")
    durations = []
    for _ in range(repeats):
        gc.collect()
        start = perf_counter_ns()
        actual = operation()
        elapsed = perf_counter_ns() - start
        if elapsed <= 0 or actual != expected:
            raise ValueError("measured output differs or invalid timer")
        durations.append(elapsed)
        del actual
    result = {"samples_ns": durations, "min_ns": min(durations),
              "median_ns": median(durations), "max_ns": max(durations),
              "python_traced_peak_bytes": None}
    if memory:
        # Separate traced run: tracing overhead is not included in timing.
        if tracemalloc.is_tracing():
            raise ValueError("external allocation tracer already active")
        gc.collect()
        tracemalloc.start()
        try:
            actual = operation()
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        if actual != expected:
            raise ValueError("traced output differs")
        result["python_traced_peak_bytes"] = peak
    return result


def benchmark(sizes, *, repeats=3, warmups=1, memory=False):
    if (not isinstance(sizes, (list, tuple)) or not 1 <= len(sizes) <= 5
            or any(type(n) is not int or not MIN_EVENTS <= n <= MAX_EVENTS for n in sizes)
            or len(set(sizes)) != len(sizes)
            or type(repeats) is not int or not 1 <= repeats <= 5
            or type(warmups) is not int or not 0 <= warmups <= 2
            or type(memory) is not bool):
        raise ValueError("invalid benchmark configuration")
    rows = []
    for size in sorted(sizes):
        events, review = dataset(size)
        report = analyze_reviewed_run(events, review, detected_at=BASE)
        _check(report, size)
        receipt = verify_reviewed_report(events, review, report)
        diagnostic = diagnose_reviewed_run(events, review, report, receipt)
        initial = build_run_package(events, review, detected_at=BASE)
        expected_replay = build_run_package(events, review, previous=initial)
        if initial["report"] != report or initial["receipt"] != receipt or initial["diagnostics"] != diagnostic:
            raise ValueError("workflow differs from independent analysis")

        def reference_replay():
            # Reproduce the previous orchestration's extra full replay via
            # standalone diagnostics, not a checked-out historical commit.
            verified = verify_reviewed_report(events, review, report,
                                              expected_receipt=initial["receipt"])
            diag = diagnose_reviewed_run(events, review, report, verified)
            return dict(initial, receipt_scope="provided_baseline_matched",
                        report=report, receipt=verified, diagnostics=diag)

        operations = {
            "analysis_report": (lambda: analyze_reviewed_run(events, review, detected_at=BASE), report),
            "standalone_replay": (lambda: verify_reviewed_report(events, review, report,
                                                               expected_receipt=receipt), receipt),
            "standalone_diagnostics": (lambda: diagnose_reviewed_run(events, review, report, receipt), diagnostic),
            "workflow_initial": (lambda: build_run_package(events, review, detected_at=BASE), initial),
            "workflow_replay": (lambda: build_run_package(events, review, previous=initial), expected_replay),
            "reference_duplicate_replay": (reference_replay, expected_replay),
        }
        stages = {}
        for name, (operation, expected) in operations.items():
            stats = _measure(operation, expected, repeats=repeats, warmups=warmups, memory=memory)
            stats["input_events_per_second"] = round(size * 1_000_000_000 / stats["median_ns"], 3)
            stages[name] = stats
        rows.append({"event_count": size, "noise_count": size - MIN_EVENTS,
                     "source_counts": dict(sorted(Counter(e["source_type"] for e in events).items())),
                     "detection_counts": dict(EXPECTED_COUNTS), "incident_event_count": 8,
                     "stages": stages})
    return {"schema_version": "1.0", "dataset_kind": "synthetic",
            "workload": "one_complete_candidate_with_benign_http_and_udp_noise",
            "environment": {"python": platform.python_version(), "implementation": platform.python_implementation(),
                            "os": platform.system(), "machine": platform.machine(), "logical_cpu_count": os.cpu_count()},
            "repeats": repeats, "warmups": warmups, "memory_tracing": memory,
            "database_written": False, "real_lab_measured": False, "results": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Bounded offline synthetic Scenario B benchmark")
    parser.add_argument("--sizes", type=int, nargs="+", default=[8, 64, 256])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--memory", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = benchmark(args.sizes, repeats=args.repeats, warmups=args.warmups, memory=args.memory)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    except (ValueError, TypeError, OSError, OverflowError, RecursionError):
        print("Synthetic benchmark failed: invalid configuration or inconsistent results.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
