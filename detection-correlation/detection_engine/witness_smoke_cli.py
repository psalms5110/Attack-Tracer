"""Explicit single-stage local witness smoke CLI; aggregate stdout only.

No automatic chaining, privilege escalation, installs, namespace changes,
connection deletion, review, labels or database access. Run only in a
separately approved trusted local environment. Success is diagnostic only.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import witness_harness as fd
from . import connect_witness_harness as connect
from . import process_observation_producer as p1
from . import socket_observation_producer as s1fd
from . import socket_connect_producer as s1connect
from . import same_child_connect as same
from .process_identity import read_process_scope

MODES = ("user-fd", "user-connect", "p1", "s1-fd", "s1-connect", "same-child")
TRACE_MODES = frozenset(MODES[2:])


def run_stage(mode):
    """Execute exactly one caller-approved stage; never return private bytes."""
    if mode not in MODES:
        raise ValueError("Unsupported smoke stage")
    scope = read_process_scope()
    result = {
        "schema_version": "1.0",
        "stage": mode,
        "status": "local_diagnostic_smoke_passed",
        "capture_completeness_verified": False,
        "socket_ownership_verified": False,
        "nat_validity_verified": False,
        "audit_serial_bound": False,
        "external_review_authenticated": False,
        "scenario_b_verified": False,
        "database_written": False,
    }
    if mode == "user-fd":
        r = fd.run_local_fd_smoke(expected_scope=scope)
        result.update(operation_count=r.operation_count, fd_reused=r.fd_reused)
    elif mode == "user-connect":
        r = connect.run_local_connect_smoke(expected_scope=scope)
        result.update(operation_count=r.operation_count, peer_tuple_match=r.peer_tuple_matched)
    elif mode == "p1":
        r = p1.capture_benign_exec(expected_scope=scope)
        result.update(exec_record_count=1, tracer_exit_code=r.tracer_exit_code,
                      transport_bytes=len(r.transport_stdout), record_bytes=len(r.capture.raw))
    elif mode == "s1-fd":
        r = s1fd.capture_benign_fd_lifecycle(expected_scope=scope)
        result.update(operation_count=r.operation_count, fd_reused=r.fd_reused)
    elif mode == "s1-connect":
        r = s1connect.capture_benign_connect(expected_scope=scope)
        result.update(operation_count=len(r.replay.operations),
                      peer_tuple_match=r.peer_tuple_matched)
    else:
        r = same.capture_same_child_connect(expected_scope=scope)
        result.update(operation_count=r.operation_count,
                      process_reference_match=r.process_reference_match,
                      socket_operations_match=r.socket_operations_match,
                      peer_tuple_match=r.peer_tuple_match)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=MODES)
    parser.add_argument("--approve-local-smoke", action="store_true")
    parser.add_argument("--approve-kernel-trace", action="store_true")
    args = parser.parse_args(argv)
    if not args.approve_local_smoke:
        parser.error("explicit local smoke approval required")
    if (args.stage in TRACE_MODES) != args.approve_kernel_trace:
        parser.error("explicit kernel trace approval required only for tracing stages")
    if sys.platform != "linux":
        print("Local witness smoke requires Linux.", file=sys.stderr)
        return 2
    try:
        result = run_stage(args.stage)
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, RuntimeError):
        # Never print raw tracer output, identifiers, tuples or private paths.
        print(json.dumps({"schema_version": "1.0", "stage": args.stage,
                          "status": "blocked", "scenario_b_verified": False,
                          "database_written": False}, sort_keys=True))
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
