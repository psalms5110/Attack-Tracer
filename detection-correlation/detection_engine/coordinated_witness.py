"""Bounded coordinated loopback witness/Conntrack diagnostic candidate.

Only a separately approved disposable network namespace, explicit deletion
of one owned test tuple, no network setup or host firewall changes here.
Live tracer and orchestration remain unverified; never publish reviewed rows.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time

from . import connect_witness_harness as user
from . import same_child_connect as same
from . import socket_connect_producer as kernel
from . import conntrack_listener as listener
from .conntrack_acquisition import (
    AcquisitionScope, MixedConntrackSnapshot, acquire_ipv4_mixed_snapshot,
    read_scope, _clock_sample, _check_clock,
)
from .conntrack_decode import TcpTuple
from .process_identity import _check_scope, _number, read_process_scope, read_self_reference
from .process_observation_producer import ProducerError, _remaining, MAX_RUN_NS
from .witness_diagnostic import WitnessDiagnostic, compare_witness_diagnostics
from .fixed_child_launch import _fixed_python_command

LISTEN_NS = 25_000_000_000
TOTAL_NS = 28_000_000_000
POLL_SECONDS = 0.02
_READY = "connected.ready"
_RELEASE = "snapshot.done"
_MARK = b"1"


@dataclass(frozen=True)
class CoordinatedSmoke:
    same_child: same.SameChildConnectSmoke = field(repr=False)
    snapshot: MixedConntrackSnapshot = field(repr=False)
    notifications: listener.NotificationCapture = field(repr=False)
    diagnostic: WitnessDiagnostic
    connection_held_through_snapshot: bool
    explicit_delete_exit_code: int
    natural_expiry_verified: bool = field(default=False, init=False)
    capture_completeness_verified: bool = field(default=False, init=False)
    socket_ownership_verified: bool = field(default=False, init=False)
    nat_validity_verified: bool = field(default=False, init=False)
    database_written: bool = field(default=False, init=False)


def _require_isolation(expected, outside):
    if (not isinstance(outside, AcquisitionScope)
            or expected.boot_id != outside.boot_id or expected.clock != outside.clock
            or expected.network == outside.network or read_scope() != expected
            or {name for _, name in socket.if_nameindex()} != {"lo"}):
        raise ProducerError("Approved disposable loopback-only namespace required")


def _publish(directory, name):
    # Atomic publication of a complete one-byte private marker.
    target = directory / name
    temp = directory / (name + ".tmp")
    same._write_frame(temp, _MARK)
    if target.exists():
        raise ProducerError("Coordination marker already published")
    os.rename(temp, target)


def _marker(directory, name, euid):
    try:
        return same._read_frame(directory / name, euid=euid) == _MARK
    except FileNotFoundError:
        return False


def _wait_marker(directory, name, euid, deadline, *futures):
    while True:
        _remaining(deadline)
        for future in futures:
            if future.done():
                future.result()
                raise ProducerError("Collector ended before coordination marker")
        if _marker(directory, name, euid):
            return
        time.sleep(min(POLL_SECONDS, _remaining(deadline)))


def _wait_event(event, deadline, *futures):
    while True:
        _remaining(deadline)
        for future in futures:
            if future.done():
                future.result()
                raise ProducerError("Collector ended before coordination signal")
        if event.wait(min(POLL_SECONDS, _remaining(deadline))):
            return


def _child_main():
    if len(sys.argv) != 3:
        raise ProducerError("Expected internal listener port and private frame path")
    port = _number(sys.argv[1].encode("ascii"), 65535, positive=True)
    path = Path(sys.argv[2])
    if not path.is_absolute() or path.name != same._FILENAME:
        raise ProducerError("Unexpected coordinated private frame path")

    def hold():
        deadline = time.monotonic_ns() + MAX_RUN_NS
        _publish(path.parent, _READY)
        _wait_marker(path.parent, _RELEASE, os.geteuid(), deadline)

    frame = user._capture_self_connect(expected_scope=read_process_scope(), port=port,
                                       _hold_connected=hold)
    same._write_frame(path, frame)


def _command(port, path):
    user._port(port)
    root = str(Path(__file__).resolve().parent.parent)
    script = ("import sys; sys.path.insert(0, " + repr(root) + "); "
              "from detection_engine.coordinated_witness import _child_main; _child_main()")
    return _fixed_python_command(kernel.PROBE, script,
                                 arguments=(str(port), str(path)))


def _run_fixed(deadline, port, path):
    # Keep the script alive in the worker until tracer supervision has ended.
    with _command(port, path) as command:
        return same._run_command(deadline, command)


def _single_snapshot(snapshot, expected_tuple):
    # Require the isolated experiment to have exactly one direct TCP entry.
    if (snapshot.payload_count != 1 or snapshot.record_count != 1
            or snapshot.excluded_count != 0
            or snapshot.records[0].original != expected_tuple
            or snapshot.records[0].mapping_type != "direct"
            or snapshot.records[0].zone not in (None, 0)):
        raise ProducerError("Expected exactly one isolated direct TCP record")


def _delete_test_tuple(*, expected_scope, outside_scope, snapshot, key, deadline):
    _require_isolation(expected_scope, outside_scope)
    _single_snapshot(snapshot, key)
    if key.src_ip != "127.0.0.1" or key.dst_ip != "127.0.0.1":
        raise ProducerError("Only owned loopback tuple deletion supported")
    # No flush, wildcard, or remote target; exact original IPv4 TCP tuple.
    result = subprocess.run(
        ("/usr/sbin/conntrack", "-D", "-f", "ipv4", "-p", "tcp",
         "-s", key.src_ip, "-d", key.dst_ip,
         "--sport", str(key.src_port), "--dport", str(key.dst_port)),
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        shell=False, check=False, timeout=_remaining(deadline))
    if result.returncode != 0:
        raise ProducerError("Explicit isolated test tuple deletion failed")
    return result.returncode


def _finish(*, raw, frame, expected_scope, start, end, clk_tck, tracer_pid, euid,
            local, peer, launch_ns, tracer_finished_ns, release_ns,
            snapshot, notifications, delete_exit_code):
    _check_clock(start, end)
    _check_clock(start, notifications.started)
    _check_clock(notifications.finished, end)
    matched = same._compare(raw, frame, expected_scope=expected_scope,
                            start_ns=start.monotonic_after_ns,
                            end_ns=end.monotonic_before_ns, clk_tck=clk_tck,
                            tracer_pid=tracer_pid, euid=euid,
                            server_endpoint=local, peer_endpoint=peer)
    kr, ur = matched.kernel.replay, matched.user_replay
    key = kr.operations[2].socket_tuple
    _single_snapshot(snapshot, key)
    if (delete_exit_code != 0
            or not notifications.subscription_ready_ns <= launch_ns
            <= kr.exec_capture.observation.monotonic_ns
            or not max(kr.operations[2].monotonic_ns, ur.operations[2].monotonic_ns)
            <= snapshot.started.monotonic_before_ns
            <= snapshot.finished.monotonic_after_ns <= release_ns
            <= min(kr.operations[3].monotonic_ns, ur.operations[3].monotonic_ns)
            <= max(kr.operations[3].monotonic_ns, ur.operations[3].monotonic_ns)
            <= tracer_finished_ns <= notifications.replay.capture_end_ns):
        raise ProducerError("Coordinated connection/collector order mismatch")
    _check_clock(start, matched.user.child.reference.started)
    _check_clock(matched.user.child.reference.finished, snapshot.started)
    diagnostic = compare_witness_diagnostics(
        child_reference=matched.user.child, kernel_socket=kr, user_socket=ur,
        snapshot=snapshot, notifications=notifications.replay)
    if (diagnostic.blockers or not diagnostic.notification_pair_match
            or not diagnostic.snapshot_tuple_match or diagnostic.mapping_type != "direct"):
        raise ProducerError("Coordinated witness diagnostic blocked")
    return CoordinatedSmoke(matched, snapshot, notifications, diagnostic, True, 0)


def capture_coordinated_connect(*, expected_scope, outside_scope,
                                approve_explicit_delete=False):
    """Fixed disposable loopback experiment; caller provides outside scope.

    Caller must separately create the namespace and enable local ct tracking.
    A distinct outside scope and loopback-only interface check are guards,
    not authentication of authorization. No automatic namespace/rule setup.
    """
    _check_scope(expected_scope)
    if (approve_explicit_delete is not True or sys.platform != "linux"
            or sys.byteorder != "little" or socket.getdefaulttimeout() is not None):
        raise ProducerError("Explicit isolated deletion approval and Linux required")
    scope = expected_scope.acquisition
    _require_isolation(scope, outside_scope)
    try:
        before = read_self_reference(expected_scope=expected_scope)
        euid = before.state.identity.euid
        baseline = acquire_ipv4_mixed_snapshot(expected_scope=scope)
        if baseline.payload_count != 0:
            raise ProducerError("Disposable namespace baseline must be empty")
        ready, new = threading.Event(), threading.Event()
        with tempfile.TemporaryDirectory(prefix="capstone-coordinated-") as directory, \
                socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP) as server:
            directory = Path(directory)
            path = directory / same._FILENAME
            server.bind(("127.0.0.1", 0))
            server.listen(1)
            local = user._endpoint(server.getsockname())
            start = _clock_sample()
            deadline = start.monotonic_after_ns + TOTAL_NS
            work_deadline = start.monotonic_after_ns + MAX_RUN_NS
            with ThreadPoolExecutor(max_workers=2) as pool:
                nf = pool.submit(listener._capture_ipv4_notifications,
                                 expected_scope=scope, duration_ns=LISTEN_NS,
                                 ready_event=ready, new_event=new)
                _wait_event(ready, work_deadline, nf)
                launch_ns = time.monotonic_ns()
                tf = pool.submit(_run_fixed, work_deadline, local[1], path)
                _wait_marker(directory, _READY, euid, work_deadline, nf, tf)
                _wait_event(new, work_deadline, nf, tf)
                server.settimeout(_remaining(work_deadline))
                accepted, address = server.accept()
                with accepted:
                    peer = user._endpoint(address)
                    if user._endpoint(accepted.getsockname()) != local or user._endpoint(accepted.getpeername()) != peer:
                        raise ProducerError("Coordinated accepted endpoint mismatch")
                    key = TcpTuple(peer[0], peer[1], local[0], local[1])
                    snapshot = acquire_ipv4_mixed_snapshot(expected_scope=scope)
                    _single_snapshot(snapshot, key)
                    _remaining(work_deadline)
                    release_ns = time.monotonic_ns()
                    _publish(directory, _RELEASE)
                    raw, tracer_pid = tf.result(timeout=_remaining(work_deadline))
                    tracer_finished_ns = time.monotonic_ns()
                    frame = same._read_frame(path, euid=euid)
                # Validate the independent child and kernel evidence BEFORE
                # deletion. The final wider-window comparison happens below.
                same._compare(raw, frame, expected_scope=expected_scope,
                              start_ns=start.monotonic_after_ns, end_ns=tracer_finished_ns,
                              clk_tck=before.state.clk_tck, tracer_pid=tracer_pid, euid=euid,
                              server_endpoint=local, peer_endpoint=peer)
                _remaining(work_deadline)
                if nf.done():
                    nf.result()
                    raise ProducerError("Listener ended before explicit deletion")
                code = _delete_test_tuple(expected_scope=scope, outside_scope=outside_scope,
                                          snapshot=snapshot, key=key, deadline=work_deadline)
                notifications = nf.result(timeout=_remaining(deadline))
            end = _clock_sample()
            after = read_self_reference(expected_scope=expected_scope)
            if before.state != after.state:
                raise ProducerError("Coordinated operator state changed")
            _require_isolation(scope, outside_scope)
            _check_clock(before.finished, start)
            _check_clock(end, after.started)
            _check_clock(before.started, after.finished)
            result = _finish(raw=raw, frame=frame, expected_scope=expected_scope,
                             start=start, end=end, clk_tck=before.state.clk_tck,
                             tracer_pid=tracer_pid, euid=euid, local=local, peer=peer,
                             launch_ns=launch_ns, tracer_finished_ns=tracer_finished_ns,
                             release_ns=release_ns, snapshot=snapshot,
                             notifications=notifications, delete_exit_code=code)
            _remaining(deadline)
        _remaining(deadline)
        return result
    except (OSError, TimeoutError, subprocess.TimeoutExpired, ValueError) as exc:
        if isinstance(exc, ProducerError):
            raise
        raise ProducerError("Coordinated witness capture failed") from exc
