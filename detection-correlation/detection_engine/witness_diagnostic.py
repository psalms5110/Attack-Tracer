"""Private same-scope diagnostic join. Never produces reviewed witness rows.

Requires independently supplied child reference and socket operation export.
Snapshot and notification replay are re-decoded from their raw inputs.
A tuple match is not causal ownership, event completeness or NAT lifetime.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from .child_reference import compare_child_capture
from .socket_identity_replay import verify_socket_replay
from .conntrack_acquisition import (
    MixedConntrackSnapshot, ClockSample, _check_clock, _payload_digest,
    MAX_CLOCK_SAMPLE_NS, AcquisitionError,
)
from .conntrack_projection import project_ipv4_tcp_payloads
from .conntrack_lifecycle import LifecycleReplay, replay_ipv4_notifications


MAX_REFERENCE_LAG_NS = 100_000_000


class DiagnosticError(ValueError):
    pass


@dataclass(frozen=True)
class WitnessDiagnostic:
    process_reference_match: bool
    socket_operations_match: bool
    single_connect_match: bool
    snapshot_tuple_match: bool
    notification_pair_match: bool
    mapping_type: str | None
    blockers: tuple[str, ...]
    capture_completeness_verified: bool = field(default=False, init=False)
    socket_ownership_verified: bool = field(default=False, init=False)
    nat_validity_verified: bool = field(default=False, init=False)
    audit_serial_bound: bool = field(default=False, init=False)
    flow_mapping_verified: bool = field(default=False, init=False)
    review_created: bool = field(default=False, init=False)
    database_written: bool = field(default=False, init=False)


def _snapshot(snapshot, scope, start, end):
    if not isinstance(snapshot, MixedConntrackSnapshot) or snapshot.scope != scope:
        raise DiagnosticError("Snapshot scope differs")
    for s in (snapshot.started, snapshot.finished):
        if (not isinstance(s, ClockSample)
                or any(type(v) is not int for v in (s.monotonic_before_ns, s.realtime_ns, s.monotonic_after_ns))
                or s.realtime_ns <= 0
                or not 0 <= s.monotonic_before_ns <= s.monotonic_after_ns
                or s.monotonic_after_ns-s.monotonic_before_ns > MAX_CLOCK_SAMPLE_NS):
            raise DiagnosticError("Invalid snapshot clock sample")
    _check_clock(snapshot.started, snapshot.finished)
    if not start <= snapshot.started.monotonic_before_ns <= snapshot.finished.monotonic_after_ns <= end:
        raise DiagnosticError("Snapshot outside receiver window")
    checked = project_ipv4_tcp_payloads(snapshot.raw_payloads)
    if checked != snapshot.projection or _payload_digest(snapshot.raw_payloads) != snapshot.payload_sha256:
        raise DiagnosticError("Snapshot differs from raw")
    return checked.records


def _notifications(replay, scope, start, end):
    if not isinstance(replay, LifecycleReplay) or replay.scope != scope:
        raise DiagnosticError("Notification scope differs")
    if not start <= replay.capture_start_ns < replay.capture_end_ns <= end:
        raise DiagnosticError("Notification capture outside receiver window")
    checked = replay_ipv4_notifications(
        replay.datagrams, expected_scope=scope,
        capture_start_ns=replay.capture_start_ns, capture_end_ns=replay.capture_end_ns,
        loss_state="none_reported")
    if checked != replay:
        raise DiagnosticError("Notification replay differs from raw")
    return checked


def compare_witness_diagnostics(*, child_reference, kernel_socket, user_socket,
                                snapshot, notifications):
    """Exact diagnostic comparison, not a replacement for existing mapping.

    Socket streams must be independently supplied S1 (kernel) and U1 (user) observations.
    Compare semantic operation fields, not identical observation timestamps.
    A single synchronous connect and a fully closed tracked lifecycle in each
    stream are required for the narrow test. No descendant, asynchronous
    connect, cross-namespace NAT, sensor time conversion or serial inference.
    """
    try:
        k = verify_socket_replay(kernel_socket)
        u = verify_socket_replay(user_socket)
        if k.source != "kernel" or u.source != "user":
            raise DiagnosticError("Independent source types required")
        if k.exec_capture != u.exec_capture:
            raise DiagnosticError("Socket streams refer to different exec captures")
        cap = k.exec_capture
        identity = compare_child_capture(cap, child_reference).identity_fields_match
        scope = cap.observation.scope.acquisition
        # Even blocked matches must validate supplied capture data.
        records = _snapshot(snapshot, scope, cap.window_start_ns, cap.window_end_ns)
        _check_clock(child_reference.reference.finished, snapshot.started)
        events = _notifications(notifications, scope, cap.window_start_ns, cap.window_end_ns)
    except ValueError as exc:
        raise DiagnosticError("Invalid diagnostic input") from exc
    blockers = []
    if not identity:
        blockers.append("process_reference_mismatch")
    def semantic(r):
        return tuple((o.kind, o.fd, o.other_fd, o.cookie, o.socket_tuple) for o in r.operations)
    same = semantic(k) == semantic(u)
    if not same:
        blockers.append("socket_operation_mismatch")
    if child_reference.reference.finished.monotonic_after_ns > min(
            k.operations[0].monotonic_ns, u.operations[0].monotonic_ns):
        blockers.append("reference_after_socket_start")
    if same and any(not 0 <= b.monotonic_ns-a.monotonic_ns <= MAX_REFERENCE_LAG_NS
                    for a,b in zip(k.operations, u.operations)):
        blockers.append("socket_reference_order_or_lag")
    if k.open_fd_count or u.open_fd_count:
        blockers.append("open_tracked_descriptors")
    one = same and len(k.connect_indices) == len(u.connect_indices) == 1
    snapshot_match = pair_match = False
    mapping = None
    if not one:
        blockers.append("single_connect_required")
    else:
        kc = k.operations[k.connect_indices[0]]
        uc = u.operations[u.connect_indices[0]]
        if kc.monotonic_ns > uc.monotonic_ns:
            blockers.append("connect_reference_order_mismatch")
        if snapshot.started.monotonic_before_ns < max(kc.monotonic_ns, uc.monotonic_ns):
            blockers.append("snapshot_precedes_connect")
        # Competing directional matches include the reverse reply direction.
        hits = [r for r in records if kc.socket_tuple in (r.original, r.reply)]
        if len(hits) != 1 or hits[0].original != kc.socket_tuple:
            blockers.append("snapshot_tuple_missing_or_competing")
        else:
            row = hits[0]
            snapshot_match = True
            mapping = row.mapping_type
            if mapping not in ("direct", "source_nat"):
                blockers.append("unsupported_mapping_type")
            matching = [i for i, o in enumerate(events.observations)
                        if o.record is not None and kc.socket_tuple in (o.record.original, o.record.reply)]
            pairs = [p for p in events.paired
                     if p.new_index in matching and p.destroy_index in matching]
            if len(pairs) == 1:
                p = pairs[0]
                members = {p.new_index, p.destroy_index, *p.update_indices}
                if members == set(matching) and all(
                        events.observations[i].record.original == row.original
                        and events.observations[i].record.reply == row.reply
                        and events.observations[i].record.zone == row.zone
                        and events.observations[i].record.mapping_type == mapping
                        for i in members):
                    # Compare observation order only, not kernel lifetime.
                    n, d = events.observations[p.new_index], events.observations[p.destroy_index]
                    pair_match = (n.received_ns <= snapshot.started.monotonic_before_ns
                                  and snapshot.finished.monotonic_after_ns <= d.received_ns)
            if not pair_match:
                blockers.append("notification_pair_missing_or_competing")
    return WitnessDiagnostic(identity, same, one, snapshot_match, pair_match,
                             mapping, tuple(blockers))
