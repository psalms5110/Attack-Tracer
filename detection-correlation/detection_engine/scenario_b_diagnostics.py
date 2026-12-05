"""Aggregate-only diagnostics for a replay-verified offline Scenario B report."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .host import ServiceIdentity
from .outbound import ReviewedOutboundEndpoint
from .scenario_b import STAGE_NAMES, _stage_candidates, _composition_blockers
from .scenario_b_replay import verify_reviewed_report
from .scenario_b_runner import _strict_json


def diagnose_reviewed_run(events, review, report, receipt):
    """Explain composition decisions without guessing why evidence is absent.

    A previously preserved private receipt is mandatory. Never diagnose invalid
    input as a successful negative result. No output contains raw identifiers,
    hashes, timestamps, review references, or evidence values.
    """
    if not isinstance(receipt, dict):
        raise ValueError("previously preserved receipt required")
    verified = verify_reviewed_report(events, review, report, expected_receipt=receipt)
    return _diagnose_verified_run(events, review, report, verified)


def _diagnose_verified_run(events, review, report, verified):
    """Internal only: same-call replay result, never a caller-supplied receipt.

    The public entrypoint above must replay independently. The orchestrator
    may call this only after verify_reviewed_report has succeeded on these
    exact inputs, with no intervening mutation.
    """
    common = dict(events=events, detections=report["detections"],
                  verified_run=review["verified_run"])
    stages = _stage_candidates(
        common, identity=ServiceIdentity(**review["identity"]),
        endpoint=ReviewedOutboundEndpoint(**review["endpoint"]),
        web_host_links=review["web_host_links"], host_outbound_links=review["host_outbound_links"],
    )
    blockers = _composition_blockers(stages)
    complete = verified["status"] == "candidate_preview"
    if complete != (not blockers):
        raise ValueError("composition diagnostics differ from verified preview")
    return {
        "schema_version": "1.0",
        "status": verified["status"],
        "source_counts": verified["source_counts"],
        "detection_counts": verified["detection_counts"],
        "stage_candidate_counts": dict(zip(STAGE_NAMES, map(len, stages))),
        "review_link_counts": {
            "CORR-WEB-HOST": len(review["web_host_links"]),
            "CORR-HOST-OUTBOUND": len(review["host_outbound_links"]),
        },
        "blockers": blockers,
        "replay_verified": True,
        "external_review_authenticated": False,
        "capture_completeness_verified": False,
        "database_written": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Diagnose replay-verified Scenario B composition")
    parser.add_argument("--events", type=Path, action="append", required=True)
    for name in ("review", "report", "receipt"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        events = []
        for path in args.events:
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    if line.strip():
                        value = _strict_json(line)
                        if not isinstance(value, dict):
                            raise ValueError("expected Event object")
                        events.append(value)
        values = [_strict_json(getattr(args, name).read_text(encoding="utf-8"))
                  for name in ("review", "report", "receipt")]
        result = diagnose_reviewed_run(events, *values)
        output = json.dumps(result, indent=2, sort_keys=True, allow_nan=False)
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("Scenario B diagnostics failed: unreadable, invalid or inconsistent input.",
              file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
