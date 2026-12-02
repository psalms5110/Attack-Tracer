"""Same-child P1/S1/U1 loopback smoke candidate.

Explicitly approved local tracing only. Independent U1 is transferred via an
exclusive private temporary file, not derived from tracer stdout.
No remote target, packet payload, privilege escalation, DB or review writes.
Actual bpftrace compile/attach and child parent relationship remain untested.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
from pathlib import Path
import shlex
import socket
import stat
import subprocess
import sys
import tempfile

from . import connect_witness_harness as user
from . import socket_connect_producer as kernel
from .child_reference import compare_child_capture, SIZE
from .conntrack_acquisition import _clock_sample, _check_clock, AcquisitionError
from .process_identity import (
    _check_scope, _number, read_self_reference, read_process_scope, ProcessIdentityError,
)
from .process_observation_producer import ProducerError, _abort, _remaining, MAX_RUN_NS
from .socket_identity_replay import SocketReplay, replay_socket_operations
from .witness_diagnostic import MAX_REFERENCE_LAG_NS

_FILENAME = "child.u1"
_MAX_FRAME = len(user._MAGIC) + user._LENGTH.size + SIZE + user._MAX_OPERATIONS


@dataclass(frozen=True)
class SameChildConnectSmoke:
    kernel: kernel.KernelConnectSmoke = field(repr=False)
    user: user.ConnectSmoke = field(repr=False)
    user_replay: SocketReplay = field(repr=False)
    user_frame: bytes = field(repr=False)
    user_frame_sha256: str = field(repr=False)
    process_reference_match: bool
    socket_operations_match: bool
    peer_tuple_match: bool
    operation_count: int
    max_reference_lag_ns: int
    capture_completeness_verified: bool = field(default=False, init=False)
    socket_ownership_verified: bool = field(default=False, init=False)
    operation_time_verified: bool = field(default=False, init=False)
    audit_serial_bound: bool = field(default=False, init=False)
    database_written: bool = field(default=False, init=False)


def _write_frame(path, data):
    if not isinstance(data, bytes) or not 0 < len(data) <= _MAX_FRAME:
        raise ProducerError("Invalid independent child frame size")
    # Parent owns a fresh mode-0700 directory. No overwrite or symlink follow.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        if stream.write(data) != len(data):
            raise ProducerError("Incomplete child frame write")


def _read_frame(path, *, euid):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o600
                or info.st_uid != euid or info.st_nlink != 1
                or not 0 < info.st_size <= _MAX_FRAME):
            raise ProducerError("Unexpected independent child file")
        data = stream.read(_MAX_FRAME + 1)
        after = os.fstat(stream.fileno())
        if (len(data) != info.st_size or len(data) > _MAX_FRAME
                or (info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)
                != (after.st_size, after.st_mtime_ns, after.st_ctime_ns, after.st_nlink)):
            raise ProducerError("Independent child frame changed or exceeded bound")
    return data


def _child_main():
    # Only the supervisor constructs this trusted local command.
    if len(sys.argv) != 3:
        raise ProducerError("Expected internal port and private frame path")
    port = _number(sys.argv[1].encode("ascii"), 65535, positive=True)
    path = Path(sys.argv[2])
    if not path.is_absolute() or path.name != _FILENAME:
        raise ProducerError("Unexpected private frame path")
    data = user._capture_self_connect(expected_scope=read_process_scope(), port=port)
    _write_frame(path, data)


def _command(port, path):
    user._port(port)
    root = str(Path(__file__).resolve().parent.parent)
    script = ("import sys; sys.path.insert(0, " + repr(root) + "); "
              "from detection_engine.same_child_connect import _child_main; _child_main()")
    return ("/usr/bin/bpftrace", "-q", "-k", "-B", "line", "-e", kernel.PROBE,
            "-c", shlex.join(("/usr/bin/python3", "-I", "-B", "-c",
                              script, str(port), str(path))))


def _run_fixed(deadline, port, path):
    return _run_command(deadline, _command(port, path))


def _run_command(deadline, command):
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False,
        start_new_session=True, close_fds=True, cwd="/",
        env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"})
    reaped = False
    try:
        raw = kernel._read_output(proc, deadline)
        code = proc.wait(timeout=_remaining(deadline))
        reaped = True
        _remaining(deadline)
        if type(code) is not int or code != 0:
            raise ProducerError("Same-child tracer nonzero exit")
        return raw, proc.pid
    finally:
        try:
            if not reaped:
                _abort(proc)
        finally:
            proc.stdout.close()
            proc.stderr.close()


def _semantic(replay):
    return tuple((o.kind, o.fd, o.other_fd, o.cookie, o.socket_tuple)
                 for o in replay.operations)


def _compare(raw, frame, *, expected_scope, start_ns, end_ns, clk_tck,
             tracer_pid, euid, server_endpoint, peer_endpoint):
    """Re-decode both independent transports before comparing observations."""
    k = kernel._decode(raw, expected_scope=expected_scope, start_ns=start_ns,
                       end_ns=end_ns, clk_tck=clk_tck,
                       server_endpoint=server_endpoint, peer_endpoint=peer_endpoint)
    cap = k.replay.exec_capture
    ident = cap.observation.identity
    if ident.ppid != tracer_pid or ident.euid != euid:
        raise ProducerError("Traced child parent or effective UID mismatch")
    u = user._decode(frame, expected_scope=expected_scope, pid=ident.pid,
                     parent_pid=tracer_pid, euid=euid, start_ns=start_ns, end_ns=end_ns,
                     server_endpoint=server_endpoint, peer_endpoint=peer_endpoint)
    if not compare_child_capture(cap, u.child).identity_fields_match:
        raise ProducerError("Independent child process reference mismatch")
    ur = replay_socket_operations(u.raw_operations, exec_capture=cap, source="user",
                                  loss_state="none_reported", initial_tracked_fds_empty=True)
    kr = k.replay
    if (_semantic(kr) != _semantic(ur) or kr.connect_indices != (2,)
            or ur.connect_indices != (2,) or kr.open_fd_count or ur.open_fd_count
            or len(kr.operations) != 4 or len(ur.operations) != 4):
        raise ProducerError("Independent socket operation mismatch")
    if u.child.reference.finished.monotonic_after_ns > kr.operations[0].monotonic_ns:
        raise ProducerError("Independent reference follows socket start")
    lags = tuple(b.monotonic_ns - a.monotonic_ns
                 for a, b in zip(kr.operations, ur.operations))
    if any(not 0 <= lag <= MAX_REFERENCE_LAG_NS for lag in lags):
        raise ProducerError("Independent socket observation order or lag mismatch")
    if (not k.peer_tuple_matched or not u.peer_tuple_matched
            or kr.operations[2].socket_tuple != u.socket_tuple):
        raise ProducerError("Independent accepted tuple mismatch")
    return SameChildConnectSmoke(k, u, ur, frame, hashlib.sha256(frame).hexdigest(),
                                 True, True, True, len(lags), max(lags))


def capture_same_child_connect(*, expected_scope):
    """Fixed local candidate. Temporary private frame removed on normal unwind."""
    _check_scope(expected_scope)
    if sys.platform != "linux" or sys.byteorder != "little" or socket.getdefaulttimeout() is not None:
        raise ProducerError("Linux little-endian blocking socket scope required")
    try:
        before = read_self_reference(expected_scope=expected_scope)
        euid = before.state.identity.euid
        with tempfile.TemporaryDirectory(prefix="capstone-u1-") as directory, \
                socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP) as server:
            path = Path(directory) / _FILENAME
            server.bind(("127.0.0.1", 0))
            server.listen(1)
            local = user._endpoint(server.getsockname())
            start = _clock_sample()
            deadline = start.monotonic_after_ns + MAX_RUN_NS
            raw, tracer_pid = _run_fixed(deadline, local[1], path)
            end = _clock_sample()
            if end.monotonic_after_ns > deadline:
                raise ProducerError("Same-child capture exceeded window")
            frame = _read_frame(path, euid=euid)
            server.settimeout(_remaining(deadline))
            accepted, address = server.accept()
            with accepted:
                peer = user._endpoint(address)
                if user._endpoint(accepted.getsockname()) != local or user._endpoint(accepted.getpeername()) != peer:
                    raise ProducerError("Same-child accepted endpoint mismatch")
            after = read_self_reference(expected_scope=expected_scope)
            if before.state != after.state:
                raise ProducerError("Same-child operator state changed")
            _check_clock(before.finished, start)
            _check_clock(start, end)
            _check_clock(end, after.started)
            _check_clock(before.started, after.finished)
            result = _compare(raw, frame, expected_scope=expected_scope,
                              start_ns=start.monotonic_after_ns,
                              end_ns=end.monotonic_before_ns, clk_tck=before.state.clk_tck,
                              tracer_pid=tracer_pid, euid=euid,
                              server_endpoint=local, peer_endpoint=peer)
            _check_clock(start, result.user.child.reference.started)
            _check_clock(result.user.child.reference.finished, end)
            _remaining(deadline)
        _remaining(deadline)
        return result
    except (OSError, subprocess.TimeoutExpired, AcquisitionError, ProcessIdentityError, ValueError) as exc:
        if isinstance(exc, ProducerError):
            raise
        raise ProducerError("Same-child capture or comparison failed") from exc
