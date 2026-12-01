"""Bounded local independent-child FD smoke; not a kernel witness.

No network connect, listener, tracing, arbitrary command, persistence or
privilege changes. Run only in an explicitly approved local scope.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import hashlib
import json
import os
from pathlib import Path
import selectors
import struct
import subprocess
import sys
import time

from .child_reference import ChildReference, SIZE, decode_child_reference
from .process_identity import (
    ProcessIdentityError, _check_scope, _number, read_self_reference,
    read_process_scope,
)
from .self_socket_reference import capture_self_fd_reference
from .socket_identity_replay import FD_MAX, MAX_BYTES, MAX_LINE

_MAGIC = b"capstone:fd-smoke:v1\0"
_LENGTH = struct.Struct("!I")
MAX_FRAME = len(_MAGIC) + _LENGTH.size + SIZE + MAX_BYTES
TIMEOUT_SECONDS = 10
_SEQUENCE = (b"SOCKET", b"COOKIE", b"DUP", b"COOKIE", b"CLOSE",
             b"SOCKET", b"COOKIE", b"CLOSE", b"CLOSE")


class HarnessError(ValueError):
    pass


@dataclass(frozen=True)
class ChildFdSmoke:
    child: ChildReference = field(repr=False)
    raw_operations: bytes = field(repr=False)
    sha256: str = field(repr=False)
    operation_count: int
    fd_reused: bool
    kernel_witness_verified: bool = field(default=False, init=False)
    capture_completeness_verified: bool = field(default=False, init=False)
    database_written: bool = field(default=False, init=False)


def _frame(reference, operations):
    if (not isinstance(reference, bytes) or len(reference) != SIZE
            or not isinstance(operations, bytes) or not 0 < len(operations) <= MAX_BYTES):
        raise HarnessError("Invalid child frame lengths")
    return _MAGIC + _LENGTH.pack(len(operations)) + reference + operations


def _decode(data, *, expected_scope, pid, parent_pid, euid, start_ns, end_ns):
    offset = len(_MAGIC) + _LENGTH.size
    if (not isinstance(data, bytes) or not offset + SIZE < len(data) <= MAX_FRAME
            or not data.startswith(_MAGIC)):
        raise HarnessError("Invalid child frame")
    length, = _LENGTH.unpack_from(data, len(_MAGIC))
    raw = data[offset + SIZE:]
    if len(raw) != length:
        raise HarnessError("Child frame length mismatch")
    try:
        child = decode_child_reference(data[offset:offset+SIZE], expected_scope=expected_scope)
        ref = child.reference
        ident = ref.state.identity
        if ((ident.pid, ident.ppid, ident.euid) != (pid, parent_pid, euid)
                or not start_ns <= ref.started.monotonic_before_ns
                <= ref.finished.monotonic_after_ns <= end_ns):
            raise HarnessError("Child identity or reference window mismatch")
        if not raw.endswith(b"\n") or raw.count(b"\n") != len(_SEQUENCE):
            raise HarnessError("Unexpected child operation count")
        rows = []
        previous = ref.finished.monotonic_after_ns
        scope = ref.state.scope
        expected = (pid, pid, parent_pid, euid, scope.pid_namespace.inode,
                    scope.user_namespace.inode, scope.acquisition.network.inode,
                    scope.acquisition.clock.inode, ident.start_ticks)
        for line, kind in zip(raw[:-1].split(b"\n"), _SEQUENCE):
            parts = line.split(b"\t")
            if len(line) > MAX_LINE or len(parts) < 13 or parts[:2] != [b"U1", kind]:
                raise HarnessError("Unexpected child operation")
            mono = _number(parts[2])
            if (not previous < mono <= end_ns
                    or tuple(_number(x) for x in parts[3:12]) != expected):
                raise HarnessError("Child operation identity or window mismatch")
            previous = mono
            args = parts[12:]
            count = {b"SOCKET": 4, b"COOKIE": 3, b"DUP": 2, b"CLOSE": 2}[kind]
            if len(args) != count:
                raise HarnessError("Unexpected child argument count")
            rows.append(tuple(_number(x) for x in args))
        first, c1, dup, cd, close1, second, c2, close2, closed = rows
        fd1, fd2, fd_dup = first[0], second[0], dup[1]
        if (max(fd1, fd2, fd_dup) > FD_MAX or fd1 == fd_dup or fd2 == fd_dup
                or first[1:] != (2, 1, 6) or second[1:] != (2, 1, 6)
                or c1 != (fd1, c1[1], 0) or not c1[1]
                or dup != (fd1, fd_dup) or cd != (fd_dup, c1[1], 0)
                or close1 != (fd1, 0) or c2 != (fd2, c2[1], 0)
                or not c2[1] or c2[1] == c1[1]
                or close2 != (fd2, 0) or closed != (fd_dup, 0)):
            raise HarnessError("Unexpected child FD lifecycle")
    except ProcessIdentityError as exc:
        raise HarnessError("Invalid child identity or operation field") from exc
    return ChildFdSmoke(child, raw, hashlib.sha256(raw).hexdigest(),
                        len(rows), fd1 == fd2)


def _child_main():
    # Read own scope independently; parent compares the raw reference.
    result = capture_self_fd_reference(expected_scope=read_process_scope())
    sys.stdout.buffer.write(_frame(result.child_reference_bytes, result.raw_operations))
    sys.stdout.buffer.flush()


def _read_child(proc, deadline):
    """Cap bytes during acquisition, not only after a successful child exit."""
    out = bytearray()
    with selectors.DefaultSelector() as sel:
        sel.register(proc.stdout, selectors.EVENT_READ)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not sel.select(remaining):
                raise HarnessError("Child output deadline exceeded")
            chunk = os.read(proc.stdout.fileno(), min(4096, MAX_FRAME+1-len(out)))
            if not chunk:
                break
            out.extend(chunk)
            if len(out) > MAX_FRAME:
                raise HarnessError("Child output exceeds frame bound")
    remaining = deadline - time.monotonic()
    if remaining <= 0 or proc.wait(timeout=remaining) != 0:
        raise HarnessError("Child failed or exceeded deadline")
    return bytes(out)


def run_local_fd_smoke(*, expected_scope):
    """Supervise a fixed Python child. No synthetic P1 or S1 is constructed."""
    _check_scope(expected_scope)
    if sys.platform != "linux":
        raise HarnessError("Linux required")
    parent = read_self_reference(expected_scope=expected_scope)
    # Trust only this checked-out package and interpreter, not caller input.
    root = str(Path(__file__).resolve().parent.parent)
    script = ("import sys; sys.path.insert(0, " + repr(root) + "); "
              "from detection_engine.witness_harness import _child_main; _child_main()")
    start = time.monotonic_ns()
    deadline = time.monotonic() + TIMEOUT_SECONDS
    try:
        with subprocess.Popen(
            [sys.executable, "-I", "-B", "-c", script],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, close_fds=True, shell=False,
        ) as proc:
            try:
                data = _read_child(proc, deadline)
                end = time.monotonic_ns()
            finally:
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
            result = _decode(data, expected_scope=expected_scope, pid=proc.pid,
                             parent_pid=parent.state.identity.pid,
                             euid=parent.state.identity.euid, start_ns=start, end_ns=end)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise HarnessError("Child launch or supervision failed") from exc
    after = read_self_reference(expected_scope=expected_scope)
    if parent.state != after.state:
        raise HarnessError("Parent identity changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approve-local-fd-smoke", action="store_true",
                        help="explicitly approve this local-only unconnected FD workload")
    args = parser.parse_args()
    if not args.approve_local_fd_smoke:
        parser.error("explicit local workload approval required")
    try:
        result = run_local_fd_smoke(expected_scope=read_process_scope())
    except (HarnessError, ProcessIdentityError):
        print("Local child FD smoke blocked", file=sys.stderr)
        return 1
    print(json.dumps({"status": "local_user_fd_smoke_only",
                      "operation_count": result.operation_count,
                      "fd_reused": result.fd_reused,
                      "kernel_witness_verified": False,
                      "capture_completeness_verified": False,
                      "database_written": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
