"""Independent local TCP connect smoke, not a kernel witness.

Explicit approval only; fixed IPv4 loopback, one ephemeral parent listener,
one supervised child, no payload traffic or remote target, no privilege
escalation, persistence, tracing, or synthetic P1/S1 records.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import time

from .child_reference import ChildReference, SIZE, decode_child_reference, encode_self_reference
from .conntrack_decode import TcpTuple
from .process_identity import (
    ProcessIdentityError, _check_scope, _number, read_process_scope,
    read_self_reference, MAX_WINDOW_NS,
)
from .self_socket_reference import _cookie
from .socket_identity_replay import FD_MAX, MAX_BYTES, MAX_LINE
from .witness_harness import HarnessError, _read_child, TIMEOUT_SECONDS

_MAGIC = b"capstone:connect-smoke:v1\0"
_LENGTH = struct.Struct("!I")
_SEQUENCE = (b"SOCKET", b"COOKIE", b"CONNECT", b"CLOSE")
_LOOPBACK = "127.0.0.1"
_MAX_OPERATIONS = 4 * (MAX_LINE + 1)


@dataclass(frozen=True)
class ConnectSmoke:
    child: ChildReference = field(repr=False)
    raw_operations: bytes = field(repr=False)
    sha256: str = field(repr=False)
    socket_tuple: TcpTuple = field(repr=False)
    operation_count: int
    peer_tuple_matched: bool
    kernel_witness_verified: bool = field(default=False, init=False)
    capture_completeness_verified: bool = field(default=False, init=False)
    database_written: bool = field(default=False, init=False)


def _port(value):
    if type(value) is not int or not 1 <= value <= 65535:
        raise HarnessError("Invalid local listener port")
    return value


def _endpoint(value):
    if (not isinstance(value, tuple) or len(value) != 2
            or value[0] != _LOOPBACK):
        raise HarnessError("IPv4 loopback endpoint required")
    return (_LOOPBACK, _port(value[1]))


def _frame(reference, operations):
    if (not isinstance(reference, bytes) or len(reference) != SIZE
            or not isinstance(operations, bytes)
            or not 0 < len(operations) <= min(MAX_BYTES, _MAX_OPERATIONS)):
        raise HarnessError("Invalid connect child frame lengths")
    return _MAGIC + _LENGTH.pack(len(operations)) + reference + operations


def _capture_self_connect(*, expected_scope, port, _hold_connected=None):
    """Fixed blocking client; outer supervisor owns the listener/deadline."""
    _port(port)
    if sys.platform != "linux" or socket.getdefaulttimeout() is not None:
        raise HarnessError("Linux blocking socket default required")
    before = read_self_reference(expected_scope=expected_scope)
    state = before.state
    ident, scope = state.identity, state.scope
    previous = before.finished.monotonic_after_ns
    rows = []

    def record(kind, *args):
        nonlocal previous
        stamp = time.monotonic_ns()
        if not previous < stamp <= before.started.monotonic_before_ns + MAX_WINDOW_NS:
            raise HarnessError("Connect observation outside window")
        previous = stamp
        prefix = ("U1", kind, stamp, ident.pid, ident.pid, ident.ppid, ident.euid,
                  scope.pid_namespace.inode, scope.user_namespace.inode,
                  scope.acquisition.network.inode, scope.acquisition.clock.inode,
                  ident.start_ticks)
        rows.append(("\t".join(map(str, (*prefix, *args))) + "\n").encode("ascii"))

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP) as client:
            fd = client.fileno()
            record("SOCKET", fd, 2, 1, 6)
            cookie = _cookie(client)
            record("COOKIE", fd, cookie, 0)
            client.connect((_LOOPBACK, port))
            src = _endpoint(client.getsockname())
            dst = _endpoint(client.getpeername())
            if dst != (_LOOPBACK, port):
                raise HarnessError("Unexpected connected endpoint")
            record("CONNECT", fd, cookie, 0, 2, 6, *src, *dst)
            # Internal coordinator may hold this socket through one snapshot.
            if _hold_connected is not None:
                _hold_connected()
            client.close()
            record("CLOSE", fd, 0)
        after = read_self_reference(expected_scope=expected_scope)
    except OSError as exc:
        raise HarnessError("User connect workload failed") from exc
    if (state != after.state or previous > after.started.monotonic_before_ns
            or after.finished.monotonic_after_ns - before.started.monotonic_before_ns > MAX_WINDOW_NS):
        raise HarnessError("Connect child state or time changed")
    if len(rows) != len(_SEQUENCE) or any(len(row) - 1 > MAX_LINE for row in rows):
        raise HarnessError("Unexpected connect operation count or size")
    return _frame(encode_self_reference(before), b"".join(rows))


def _decode(data, *, expected_scope, pid, parent_pid, euid,
            start_ns, end_ns, server_endpoint, peer_endpoint):
    """Decode child's private frame and compare with parent's accepted peer."""
    offset = len(_MAGIC) + _LENGTH.size
    if (not isinstance(data, bytes) or not offset + SIZE < len(data)
            <= offset + SIZE + _MAX_OPERATIONS or not data.startswith(_MAGIC)):
        raise HarnessError("Invalid connect child frame")
    length, = _LENGTH.unpack_from(data, len(_MAGIC))
    raw = data[offset + SIZE:]
    if len(raw) != length:
        raise HarnessError("Connect frame length mismatch")
    local = _endpoint(server_endpoint)
    peer = _endpoint(peer_endpoint)
    try:
        child = decode_child_reference(data[offset:offset + SIZE], expected_scope=expected_scope)
        ref = child.reference
        ident, scope = ref.state.identity, ref.state.scope
        if ((ident.pid, ident.ppid, ident.euid) != (pid, parent_pid, euid)
                or not start_ns <= ref.started.monotonic_before_ns
                <= ref.finished.monotonic_after_ns <= end_ns):
            raise HarnessError("Connect child identity or window mismatch")
        if not raw.endswith(b"\n") or raw.count(b"\n") != len(_SEQUENCE):
            raise HarnessError("Unexpected connect operation count")
        expected = (pid, pid, parent_pid, euid, scope.pid_namespace.inode,
                    scope.user_namespace.inode, scope.acquisition.network.inode,
                    scope.acquisition.clock.inode, ident.start_ticks)
        previous = ref.finished.monotonic_after_ns
        rows = []
        for line, kind in zip(raw[:-1].split(b"\n"), _SEQUENCE):
            parts = line.split(b"\t")
            if len(line) > MAX_LINE or len(parts) < 13 or parts[:2] != [b"U1", kind]:
                raise HarnessError("Unexpected connect child operation")
            stamp = _number(parts[2])
            if (not previous < stamp <= end_ns
                    or tuple(_number(x) for x in parts[3:12]) != expected):
                raise HarnessError("Connect operation identity or time mismatch")
            previous = stamp
            args = parts[12:]
            if len(args) != {b"SOCKET": 4, b"COOKIE": 3, b"CONNECT": 9, b"CLOSE": 2}[kind]:
                raise HarnessError("Unexpected connect argument count")
            rows.append(args)
        created, got_cookie, connected, closed = rows
        fd = _number(created[0], FD_MAX)
        cookie = _number(got_cookie[1], positive=True)
        fd_text, cookie_text = str(fd).encode(), str(cookie).encode()
        if (created != [fd_text, b"2", b"1", b"6"]
                or got_cookie != [fd_text, cookie_text, b"0"]
                or connected[:5] != [fd_text, cookie_text, b"0", b"2", b"6"]
                or closed != [fd_text, b"0"]):
            raise HarnessError("Unexpected connect FD/cookie lifecycle")
        source_port = _number(connected[6], 65535, positive=True)
        target_port = _number(connected[8], 65535, positive=True)
        if (connected[5] != b"127.0.0.1" or connected[7] != b"127.0.0.1"
                or (_LOOPBACK, source_port) != peer or (_LOOPBACK, target_port) != local):
            raise HarnessError("Independent accepted peer tuple mismatch")
    except ProcessIdentityError as exc:
        raise HarnessError("Invalid connect child identity or numeric field") from exc
    return ConnectSmoke(child, raw, hashlib.sha256(raw).hexdigest(),
                        TcpTuple(peer[0], peer[1], local[0], local[1]), len(rows), True)


def _child_main():
    # Internal fixed child; the parent chooses the ephemeral loopback port.
    if len(sys.argv) != 2:
        raise HarnessError("Expected one internal port")
    port = _number(sys.argv[1].encode("ascii"), 65535, positive=True)
    sys.stdout.buffer.write(_capture_self_connect(expected_scope=read_process_scope(), port=port))
    sys.stdout.buffer.flush()


def run_local_connect_smoke(*, expected_scope):
    """One owned listener and child; no tracing or independent kernel identity."""
    _check_scope(expected_scope)
    if sys.platform != "linux" or socket.getdefaulttimeout() is not None:
        raise HarnessError("Linux blocking socket default required")
    parent = read_self_reference(expected_scope=expected_scope)
    root = str(Path(__file__).resolve().parent.parent)
    script = ("import sys; sys.path.insert(0, " + repr(root) + "); "
              "from detection_engine.connect_witness_harness import _child_main; _child_main()")
    deadline = time.monotonic() + TIMEOUT_SECONDS
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP) as server:
            server.bind((_LOOPBACK, 0))
            server.listen(1)
            local = _endpoint(server.getsockname())
            start = time.monotonic_ns()
            proc = subprocess.Popen(
                [sys.executable, "-I", "-B", "-c", script, str(local[1])],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, close_fds=True, shell=False,
            )
            try:
                data = _read_child(proc, deadline)
                end = time.monotonic_ns()
            finally:
                try:
                    if proc.poll() is None:
                        proc.kill()
                    proc.wait(timeout=3)
                finally:
                    proc.stdout.close()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise HarnessError("Connect peer observation deadline exceeded")
            server.settimeout(remaining)
            accepted, address = server.accept()
            with accepted:
                if _endpoint(accepted.getsockname()) != local:
                    raise HarnessError("Accepted local endpoint mismatch")
                peer = _endpoint(address)
                if _endpoint(accepted.getpeername()) != peer:
                    raise HarnessError("Accepted peer endpoint mismatch")
            if time.monotonic() > deadline:
                raise HarnessError("Connect peer observation deadline exceeded")
            result = _decode(data, expected_scope=expected_scope, pid=proc.pid,
                             parent_pid=parent.state.identity.pid,
                             euid=parent.state.identity.euid, start_ns=start, end_ns=end,
                             server_endpoint=local, peer_endpoint=peer)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HarnessError("Connect child supervision or peer observation failed") from exc
    after = read_self_reference(expected_scope=expected_scope)
    if parent.state != after.state or time.monotonic() > deadline:
        raise HarnessError("Parent state changed or deadline exceeded")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approve-local-connect-smoke", action="store_true")
    args = parser.parse_args()
    if not args.approve_local_connect_smoke:
        parser.error("explicit local workload approval required")
    try:
        result = run_local_connect_smoke(expected_scope=read_process_scope())
    except (HarnessError, ProcessIdentityError):
        print("Local child connect smoke blocked", file=sys.stderr)
        return 1
    print(json.dumps({"status": "local_user_connect_smoke_only",
                      "operation_count": result.operation_count,
                      "peer_tuple_matched": result.peer_tuple_matched,
                      "kernel_witness_verified": result.kernel_witness_verified,
                      "capture_completeness_verified": result.capture_completeness_verified,
                      "database_written": result.database_written}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
