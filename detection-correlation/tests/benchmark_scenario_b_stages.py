"""Synthetic stage/candidate-density baseline. No DB, network or actual capture.

All timed functions are existing production entry points. Fixture construction,
expected output checks, GC and optional memory tracing are outside timing.
"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
import platform
import sys

from benchmark_scenario_b import _measure, dataset, _check
from test_incident_integration import BASE, flow, stamp, web
import test_mapping_workflow_cli as mapping_fixture
from detection_engine.recon import detect_det001
from detection_engine.rules import detect_det002
from detection_engine.host import ServiceIdentity, detect_det003
from detection_engine.outbound import ReviewedOutboundEndpoint, detect_det004
from detection_engine.recon_web import correlate_recon_web
from detection_engine.scenario_b import _stage_candidates
from detection_engine.scenario_b_runner import analyze_reviewed_run
from detection_engine.scenario_b_raw_workflow import prepare_raw_exports
from detection_engine.mapping_review_bridge import (
    prepare_mapping_review, analyze_mapping_reviewed_run,
)
from detection_engine.scenario_b_lab_intake import FILENAMES

MAX_FLOWS = 2048
MAX_PAIRS = 128
REPEATS_LIMIT = 5


def flow_workload(size, kind):
    if type(size) is not int or not 4 <= size <= MAX_FLOWS or kind not in (
            "dense_single_port", "dense_four_ports", "isolated_groups"):
        raise ValueError("invalid Flow workload")
    events = []
    for i in range(size):
        record = flow(i+1, 443 if kind != "dense_four_ports" else 8000+i%4,
                      src="192.0.2.99")
        # Keep all observations in the same observation instant, with IDs
        # explicitly ordered lexically by sequence, including tied timestamps.
        eid = f"perf_flow_{i:06d}"
        record.update(event_id=eid, timestamp=stamp(0),
                      raw_ref={"source_id": f"perf-group-{i//4}" if kind == "isolated_groups"
                               else "perf-group", "record_locator": eid})
        events.append(record)
    return events


def correlation_workload(size):
    if type(size) is not int or not 1 <= size <= MAX_PAIRS:
        raise ValueError("invalid candidate workload")
    events = []
    for i in range(4*size):
        record = flow(i+1, 8000+i%4)
        eid = f"perf_recon_{i:06d}"
        record.update(event_id=eid, timestamp=stamp(0),
                      raw_ref={"source_id":"perf-recon","record_locator":eid})
        events.append(record)
    webs = [web(f"perf_web_{i:06d}", "suricata", 1) for i in range(size)]
    events.extend(webs)
    detections = detect_det001(events, detected_at=BASE)
    detections.extend(detect_det002(e, detected_at=BASE) for e in webs)
    manifest = dict(schema_version="0.1.0", run_id="perf-synthetic",
                    verification_ref="synthetic-only", event_ids=[e["event_id"] for e in events],
                    identity_mapping_checked=True, clock_alignment_checked=True)
    if Counter(d["rule_id"] for d in detections) != {"DET-001":size,"DET-002":size}:
        raise ValueError("unexpected candidate counts")
    return events, detections, manifest


def _stats(fn, expected, count, options):
    result = _measure(fn, expected, **options)
    result["input_count"] = count
    result["inputs_per_second"] = round(count * 1_000_000_000 / result["median_ns"], 3)
    return result


def _check_config(flow_sizes, pair_sizes, repeats, warmups, memory, mapping):
    for sizes, lo, hi in ((flow_sizes, 4, MAX_FLOWS), (pair_sizes, 1, MAX_PAIRS)):
        if (not isinstance(sizes, (list, tuple)) or not 1 <= len(sizes) <= 3
                or any(type(n) is not int or not lo <= n <= hi for n in sizes)
                or len(set(sizes)) != len(sizes)):
            raise ValueError("invalid sizes")
    if (type(repeats) is not int or not 1 <= repeats <= REPEATS_LIMIT
            or type(warmups) is not int or not 0 <= warmups <= 1
            or type(memory) is not bool or type(mapping) is not bool):
        raise ValueError("invalid options")


def _mapping_baseline(child, options):
    case = mapping_fixture.MappingWorkflowCLITests()
    try:
        case.setup_workspace(child=child)
        config = case.read("reviewed/mapping-config.json")
        paths = {s: case.root/"raw"/FILENAMES[s] for s in config["source_ids"]}
        ids = config["source_ids"]
        host = config["auditd_host"]
        prepared = case.read("normalized/prepared.json")
        preview = case.read("reports/mapping-preview.json")
        review = case.read("reviewed/review.json")
        approval = case.read("reviewed/approval.json")
        witness = dict(auditd_host=host, prepared=prepared,
                       process_evidence=case.read("reviewed/process-evidence.json"),
                       flow_evidence=case.read("reviewed/flow-evidence.json"),
                       lineage_evidence=case.read("reviewed/lineage-evidence.json") if child else None)
        when = datetime(2026,11,26,tzinfo=timezone.utc)
        # Independent existing CLI fixture result is the expected wrapper.
        rc, _, _ = case.invoke("analyze", "--detected-at", "2026-11-26T00:00:00Z")
        if rc != 0:
            raise ValueError("unexpected mapping CLI status")
        result = case.read("reports/mapping-result.json")
        count = len(prepared["events"])
        report = result["workflow"]["report"]
        if (report["status"] != "candidate_preview" or preview["blockers"]
                or len(preview["pairs"]) != 1 or count != (9 if child else 8)):
            raise ValueError("unexpected mapping benchmark candidate")
        return {
            "mode": "direct_child" if child else "same_process",
            "normalized_event_count": count,
            "raw_bytes": sum(p.stat().st_size for p in paths.values()),
            "stages": {
                "raw_prepare": _stats(lambda: prepare_raw_exports(paths, ids, auditd_host=host),
                                      prepared, count, options),
                "mapping_preview": _stats(lambda: prepare_mapping_review(
                    paths, ids, **witness, identity=config["identity"], endpoint=config["endpoint"]),
                    preview, count, options),
                "mapping_analyze": _stats(lambda: analyze_mapping_reviewed_run(
                    paths, ids, **witness, preview=preview, review=review, approval=approval,
                    detected_at=when), result, count, options),
            },
        }
    finally:
        case.doCleanups()


def benchmark(flow_sizes, pair_sizes, *, repeats=3, warmups=1, memory=False, mapping=False):
    _check_config(flow_sizes, pair_sizes, repeats, warmups, memory, mapping)
    options = dict(repeats=repeats, warmups=warmups, memory=memory)
    rows = []
    for size in sorted(flow_sizes):
        for kind in ("dense_single_port", "dense_four_ports", "isolated_groups"):
            events = flow_workload(size, kind)
            expected = detect_det001(events, detected_at=BASE)
            # Independent membership expectation for deterministic sorted IDs.
            groups = [] if kind != "dense_four_ports" else [
                [e["event_id"] for e in events[i:i+4]] for i in range(0, size-3, 4)]
            if sorted(d["event_ids"] for d in expected) != groups:
                raise ValueError("unexpected detector membership")
            stats = _stats(lambda: detect_det001(events, detected_at=BASE),
                           expected, size, options)
            rows.append(dict(workload=kind, event_count=size,
                             detection_count=len(expected), stats=stats))

    corr = []
    for size in sorted(pair_sizes):
        events, detections, manifest = correlation_workload(size)
        fn = lambda: correlate_recon_web(events, detections, verified_run=manifest)
        expected = fn()
        if (len(expected) != (1 if size == 1 else 0)
                or size == 1 and expected[0]["event_ids"] != [e["event_id"] for e in events]):
            raise ValueError("unexpected correlation uniqueness")
        corr.append(dict(recon_count=size, web_count=size, event_count=len(events),
                         eligible_pair_count=size*size, emitted_count=len(expected),
                         stats=_stats(fn, expected, len(events), options)))

    # Fixed complete incident plus benign noise: separate overlapping stages.
    size = max(8, max(flow_sizes))
    events, review = dataset(size)
    report = analyze_reviewed_run(events, review, detected_at=BASE)
    _check(report, size)
    identity, endpoint = ServiceIdentity(**review["identity"]), ReviewedOutboundEndpoint(**review["endpoint"])
    def single_rule(detector, **kwargs):
        return sorted((d for e in events if (d := detector(e, detected_at=BASE, **kwargs)) is not None),
                      key=lambda d:d["detection_id"])
    findings = report["detections"]
    common = dict(events=events, detections=findings, verified_run=review["verified_run"])
    def stages():
        return _stage_candidates(common, identity=identity, endpoint=endpoint,
                                 web_host_links=review["web_host_links"],
                                 host_outbound_links=review["host_outbound_links"])
    expected_stages = stages()
    if tuple(map(len, expected_stages)) != (1,1,1):
        raise ValueError("unexpected complete candidate stages")
    operations = {
        "DET-001": (lambda: detect_det001(events, detected_at=BASE), "DET-001"),
        "DET-002": (lambda: single_rule(detect_det002), "DET-002"),
        "DET-003": (lambda: single_rule(detect_det003, identity=identity), "DET-003"),
        "DET-004": (lambda: single_rule(detect_det004, endpoint=endpoint), "DET-004"),
    }
    stage_stats = {}
    for name, (fn, rule) in operations.items():
        stage_stats[name] = _stats(fn, [d for d in findings if d["rule_id"] == rule], size, options)
    stage_stats["correlation_gates"] = _stats(stages, expected_stages, size, options)
    stage_stats["analysis_report"] = _stats(
        lambda: analyze_reviewed_run(events, review, detected_at=BASE), report, size, options)
    return dict(schema_version="1.0", dataset_kind="synthetic",
                environment=dict(python=platform.python_version(), os=platform.system(),
                                 machine=platform.machine(), logical_cpu_count=os.cpu_count()),
                repeats=repeats, warmups=warmups, memory_tracing=memory,
                database_written=False, real_lab_measured=False,
                recon=rows, recon_web=corr,
                complete_candidate=dict(event_count=size, detection_counts=report["detection_counts"],
                                        stages=stage_stats),
                mapping=[_mapping_baseline(child, options) for child in (False,True)] if mapping else [])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flow-sizes", type=int, nargs="+", default=[128,512,2048])
    parser.add_argument("--pair-sizes", type=int, nargs="+", default=[1,16,64])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--warmups", type=int, default=1)
    parser.add_argument("--memory", action="store_true")
    parser.add_argument("--mapping", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = benchmark(args.flow_sizes, args.pair_sizes, repeats=args.repeats,
                           warmups=args.warmups, memory=args.memory, mapping=args.mapping)
        print("PERF_BASELINE="+json.dumps(result, sort_keys=True, allow_nan=False))
        return 0
    except (ValueError, TypeError, OSError, OverflowError, RecursionError):
        print("Stage benchmark failed: invalid configuration or inconsistent results.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
