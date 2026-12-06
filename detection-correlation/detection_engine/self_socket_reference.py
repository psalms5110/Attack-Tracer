"""Explicit benign user-side FD reference workload; no connect or packet I/O.

Run inside the separately approved single-leader test child, independently
of tracer output. No arbitrary FD/target, no trace attach, privilege change,
persistence or audit binding. The child must be externally supervised.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
import socket
import struct
import sys
import time

from .child_reference import encode_self_reference
from .process_identity import (
    ProcessScope, ProcessIdentityError, read_self_reference, MAX_WINDOW_NS,
)
from .socket_identity_replay import MAX_BYTES

# Linux SOL_SOCKET SO_COOKIE UAPI; getsockopt returns native uint64.
SO_COOKIE = 57


@dataclass(frozen=True)
class UserFdReference:
    child_reference_bytes: bytes = field(repr=False)
    raw_operations: bytes = field(repr=False)
    sha256: str = field(repr=False)
    fd_reused: bool
    operation_count: int
    # User observations are not kernel operation-time witnesses.
    operation_time_verified: bool = field(default=False, init=False)


def _cookie(sock):
    value = sock.getsockopt(socket.SOL_SOCKET, SO_COOKIE, 8)
    if not isinstance(value, bytes) or len(value) != 8:
        raise ProcessIdentityError("Invalid user SO_COOKIE width")
    result = struct.unpack("=Q", value)[0]
    if not result:
        raise ProcessIdentityError("Invalid zero user cookie")
    return result


def capture_self_fd_reference(*, expected_scope: ProcessScope):
    """One unconnected socket/dup/reuse smoke, not a general user collector.

    The current process is the child. Keep it single-threaded and stable.
    Only own sockets/dup are accessed; outer test must enforce a deadline.
    No syscall tracing, listener, connection or network traffic.
    """
    if sys.platform != "linux" or socket.getdefaulttimeout() is not None:
        raise ProcessIdentityError("Linux blocking socket default required")
    import fcntl

    before = read_self_reference(expected_scope=expected_scope)
    state = before.state
    ident = state.identity
    scope = state.scope
    rows = []
    previous = before.finished.monotonic_after_ns

    def record(kind, *args):
        nonlocal previous
        stamp = time.monotonic_ns()
        if not previous < stamp <= before.started.monotonic_before_ns + MAX_WINDOW_NS:
            raise ProcessIdentityError("User operation observation outside window")
        previous = stamp
        prefix = ("U1", kind, stamp, ident.pid, ident.pid, ident.ppid, ident.euid,
                  scope.pid_namespace.inode, scope.user_namespace.inode,
                  scope.acquisition.network.inode, scope.acquisition.clock.inode,
                  ident.start_ticks)
        rows.append(("\t".join(map(str, (*prefix, *args)))+"\n").encode("ascii"))

    def new_socket():
        return socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP)

    try:
        with new_socket() as first:
            fd1 = first.fileno()
            record("SOCKET", fd1, 2, 1, 6)
            c1 = _cookie(first)
            record("COOKIE", fd1, c1, 0)
            dup_fd = fcntl.fcntl(fd1, fcntl.F_DUPFD_CLOEXEC, 0)
            # Transfer ownership to a wrapper, not socket.fromfd (another dup).
            try:
                duplicate = socket.socket(socket.AF_INET, socket.SOCK_STREAM,
                                          socket.IPPROTO_TCP, fileno=dup_fd)
            except OSError:
                # No further FD allocation in this branch, single-thread caller.
                try:
                    os.close(dup_fd)
                except OSError:
                    pass
                raise
            with duplicate:
                record("DUP", fd1, dup_fd)
                c_dup = _cookie(duplicate)
                record("COOKIE", dup_fd, c_dup, 0)
                if c1 != c_dup:
                    raise ProcessIdentityError("Duplicated cookie differs")
                first.close()
                record("CLOSE", fd1, 0)
                with new_socket() as second:
                    fd2 = second.fileno()
                    record("SOCKET", fd2, 2, 1, 6)
                    c2 = _cookie(second)
                    record("COOKIE", fd2, c2, 0)
                    if c2 == c1:
                        raise ProcessIdentityError("New socket cookie reused")
                    second.close()
                    record("CLOSE", fd2, 0)
                duplicate.close()
                record("CLOSE", dup_fd, 0)
        after = read_self_reference(expected_scope=expected_scope)
    except OSError as exc:
        raise ProcessIdentityError("User FD reference I/O failed") from exc
    if (state != after.state or previous > after.started.monotonic_before_ns
            or after.finished.monotonic_after_ns - before.started.monotonic_before_ns > MAX_WINDOW_NS):
        raise ProcessIdentityError("User reference state or time changed")
    raw = b"".join(rows)
    if len(rows) != 9 or len(raw) > MAX_BYTES:
        raise ProcessIdentityError("Unexpected user operation count or size")
    return UserFdReference(encode_self_reference(before), raw,
                           hashlib.sha256(raw).hexdigest(), fd1 == fd2, len(rows))
