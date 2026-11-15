"""Offline preflight for the *claimed* scope of a single Lab run.

This does not inspect private originals, authenticate the manifest, or decide
that an actual incident occurred. It checks completeness of the supplied
normalized Event / Detection references before attempting Recon->Web replay.
"""
from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
import json
from pathlib import Path
import sys
from typing import Any

from .correlation import _load_jsonl
from .recon_web import (
    VERSION, _index, _traceable, _utc, _validate_manifest,
    correlate_recon_web,
)

SUPPORTED_RULES = frozenset({"DET-001", "DET-002"})


def preflight_run_evidence(
    events: Sequence[Mapping[str, Any]],
    detections: Sequence[Mapping[str, Any]],
    *,
    verified_run: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """Check submitted run membership, then replay existing Recon-Web gate.

    Unrelated records in a repository-wide input are ignored, but a Detection
    referring to both run and non-run Events is an error. The manifest itself
    remains an external, *unproven* assertion by the Lab reviewer.
    """
    if verified_run is None:
        raise ValueError("an externally reviewed run manifest is required")
    if not isinstance(events, (list, tuple)) or not isinstance(detections, (list, tuple)):
        raise ValueError("Event and Detection inputs must be lists or tuples")

    attested = _validate_manifest(verified_run)
    if attested is None:
        raise ValueError("run attestation is required")
    _, claimed_event_ids = attested

    event_index = _index(events, "event_id")
    detection_index = _index(detections, "detection_id")
    if not claimed_event_ids.issubset(event_index):
        raise ValueError("manifest references missing Event")

    selected_events = [event_index[eid] for eid in sorted(claimed_event_ids)]
    for event in selected_events:
        if event.get("schema_version") != VERSION:
            raise ValueError("unsupported attested Event schema version")
        if not _traceable(event):
            raise ValueError("attested Event lacks raw evidence reference")
        _utc(event.get("timestamp"))

    selected_detections = []
    for detection in detection_index.values():
        if detection.get("rule_id") not in SUPPORTED_RULES:
            continue
        refs = detection.get("event_ids")
        if (not isinstance(refs, list) or not refs
                or any(not isinstance(ref, str) or not ref.strip() for ref in refs)
                or len(set(refs)) != len(refs)):
            raise ValueError("invalid supported Detection Event references")
        ref_ids = set(refs)
        if not claimed_event_ids.intersection(ref_ids):
            continue  # Other run: no leak into this run's analysis.
        if not ref_ids.issubset(claimed_event_ids):
            raise ValueError("Detection crosses attested Run boundary")
        selected_detections.append(detection)

    selected_detections.sort(key=lambda det: det["detection_id"])
    # Rule-specific replay still checks its own evidence; this preflight does
    # not substitute for the actual DET-001 / DET-002 validation or the
    # reviewer's private Run evidence.
    candidates = correlate_recon_web(
        selected_events, selected_detections, verified_run=verified_run
    )
    return {
        "schema_version": VERSION,
        "status": "structural_preflight_only",
        "manifest_event_count": len(claimed_event_ids),
        "supplied_in_scope_event_count": len(selected_events),
        "supported_in_scope_detection_count": len(selected_detections),
        "out_of_scope_event_count": len(event_index) - len(selected_events),
        "out_of_scope_detection_count": len(detection_index) - len(selected_detections),
        "recon_web_candidate_count": len(candidates),
        "recon_web_reason_ids": [c["reason_id"] for c in candidates],
        "external_run_review_verified_by_code": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only evidence-scope preflight; never certifies a Lab Run"
    )
    parser.add_argument("--events", required=True, type=Path, help="Normalized Common Events JSONL")
    parser.add_argument("--detections", required=True, type=Path, help="Detection Results JSONL")
    parser.add_argument("--verified-run", required=True, type=Path, help="Externally reviewed manifest JSON")
    args = parser.parse_args(argv)

    try:
        events = _load_jsonl(args.events)
        detections = _load_jsonl(args.detections)
        manifest = json.loads(args.verified_run.read_text(encoding="utf-8"))
        result = preflight_run_evidence(
            events, detections, verified_run=manifest
        )
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except (OSError, ValueError, TypeError) as exc:
        # Never echo full file paths, Event bodies, IPs, URL or verification_ref.
        print(f"Run preflight failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
