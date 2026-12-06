"""Offline single-leader IPv4 TCP FD/cookie/tuple replay, no live tracing.

The S1 protocol is a proposed completed-operation record format. Input must
come from an independent real producer, not audit or later /proc synthesis.
No ownership, audit association, completeness or NAT validity is asserted.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import ipaddress

from .process_identity import (
    ExecCapture, ProcessIdentityError, decode_single_exec_capture,
    _number, _uint, PID_MAX, MAX_WINDOW_NS,
)
from .conntrack_decode import TcpTuple

MAX_BYTES = 65536
MAX_EVENTS = 128
MAX_LINE = 512
FD_MAX = PID_MAX


class SocketReplayError(ValueError):
    """No usable socket replay."""


@dataclass(frozen=True, repr=False)
class SocketOperation:
    monotonic_ns: int
    kind: str
    fd: int
    other_fd: int | None = None
    cookie: int | None = None
    socket_tuple: TcpTuple | None = None


@dataclass(frozen=True)
class SocketReplay:
    exec_capture: ExecCapture = field(repr=False)
    source: str
    raw: bytes = field(repr=False)
    raw_sha256: str = field(repr=False)
    operations: tuple[SocketOperation, ...] = field(repr=False)
    connect_indices: tuple[int, ...]
    open_fd_count: int
    created_count: int
    reused_fd_count: int
    capture_completeness_verified: bool = field(default=False, init=False)
    socket_ownership_verified: bool = field(default=False, init=False)


def _exec_check(capture):
    if not isinstance(capture, ExecCapture):
        raise SocketReplayError("Explicit exec capture required")
    checked = decode_single_exec_capture(
        capture.raw, expected_scope=capture.observation.scope,
        window_start_ns=capture.window_start_ns, window_end_ns=capture.window_end_ns,
        clk_tck=capture.clk_tck, loss_state="none_reported")
    if checked != capture:
        raise SocketReplayError("Exec capture differs from raw")
    return checked.observation


def _ip(raw):
    try:
        text = raw.decode("ascii")
        addr = ipaddress.IPv4Address(text)
    except (UnicodeError, ValueError) as exc:
        raise SocketReplayError("Invalid IPv4 tuple") from exc
    if (str(addr) != text or addr.is_unspecified or addr.is_multicast
            or text == "255.255.255.255"):
        raise SocketReplayError("Unsupported IPv4 endpoint")
    return text


def _parse(line, observation, source):
    # S1 uses raw kernel start_boottime; U1 uses independent proc start_ticks.
    fields = line.split(b"\t")
    prefix = b"S1" if source == "kernel" else b"U1"
    if len(fields) < 13 or fields[0] != prefix:
        raise SocketReplayError("Invalid socket record prefix")
    mono, pid, tid, ppid, euid, pn, un, nn, tn, birth = (
        _number(x) for x in fields[2:12])
    ident, scope = observation.identity, observation.scope
    if (pid, tid, ppid, euid, pn, un, nn, tn, birth) != (
            ident.pid, observation.tid, ident.ppid, ident.euid,
            scope.pid_namespace.inode, scope.user_namespace.inode,
            scope.acquisition.network.inode, scope.acquisition.clock.inode,
            observation.start_boottime_ns if source == "kernel" else ident.start_ticks):
        raise SocketReplayError("Socket process identity mismatch")
    op, args = fields[1], fields[12:]
    sizes = {b"SOCKET": 4, b"COOKIE": 3, b"DUP": 2,
             b"CLOSE": 2, b"CONNECT": 10 if source == "kernel" else 9}
    if op not in sizes or len(args) != sizes[op]:
        raise SocketReplayError("Unsupported socket operation shape")
    fd = _number(args[0], FD_MAX)
    if op == b"SOCKET":
        family, kind, protocol = (_number(x) for x in args[1:])
        # Explicitly allow Linux SOCK_CLOEXEC on the kernel side. No NONBLOCK.
        if family != 2 or protocol != 6 or kind not in (
                (1, 1 | 0x80000) if source == "kernel" else (1,)):
            raise SocketReplayError("Only explicit IPv4 TCP socket supported")
        return SocketOperation(mono, "SOCKET", fd)
    if op == b"COOKIE":
        cookie = _number(args[1], positive=True)
        if args[2] != b"0":
            raise SocketReplayError("SO_COOKIE failure")
        return SocketOperation(mono, "COOKIE", fd, cookie=cookie)
    if op == b"DUP":
        return SocketOperation(mono, "DUP", fd, other_fd=_number(args[1], FD_MAX))
    if op == b"CLOSE":
        if args[1] != b"0":
            raise SocketReplayError("Unsupported close outcome")
        return SocketOperation(mono, "CLOSE", fd)
    cookie = _number(args[1], positive=True)
    # The user cannot observe the independent kernel return. Do not require
    # or allow a fabricated kernel_ret in U1.
    offset = 6 if source == "kernel" else 5
    expected = [b"0", b"0", b"2", b"6"] if source == "kernel" else [b"0", b"2", b"6"]
    if args[2:offset] != expected:
        raise SocketReplayError("Only synchronous successful IPv4 TCP connect supported")
    key = TcpTuple(_ip(args[offset]), _number(args[offset+1], 65535, positive=True),
                   _ip(args[offset+2]), _number(args[offset+3], 65535, positive=True))
    return SocketOperation(mono, "CONNECT", fd, cookie=cookie, socket_tuple=key)


def replay_socket_operations(raw, *, exec_capture: ExecCapture,
                             source: str, loss_state: str, initial_tracked_fds_empty: bool):
    """Replay a supplied complete narrow operation list or fail closed.

    Kernel S1 and user U1 inputs are distinct: S1 carries operation-time
    start_boottime, U1 carries independently read start_ticks.
    Source labels do not authenticate the input. SOCKET returns a new fd; COOKIE is successful SO_COOKIE; DUP only means
    successful F_DUPFD_CLOEXEC (no overwrite); CLOSE successful close;
    CONNECT successful blocking connect, with matching kernel/syscall
    results in S1 only, and positive previously bound cookie. No unsupported operation may
    be silently projected by the producer. Unknown initial state or loss
    rejects. The empty tracked FD assertion is not independently verified.
    """
    if source not in ("kernel", "user") or initial_tracked_fds_empty is not True or loss_state != "none_reported":
        raise SocketReplayError("Unknown initial state or loss")
    if (not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES
            or not raw.endswith(b"\n") or not 0 < raw.count(b"\n") <= MAX_EVENTS):
        raise SocketReplayError("Invalid bounded socket export")
    try:
        obs = _exec_check(exec_capture)
        ops = []
        previous = obs.monotonic_ns
        for line in raw[:-1].split(b"\n"):
            if not line or len(line) > MAX_LINE:
                raise SocketReplayError("Invalid socket record length")
            event = _parse(line, obs, source)
            if not previous < event.monotonic_ns <= exec_capture.window_end_ns:
                raise SocketReplayError("Socket observation order or window mismatch")
            previous = event.monotonic_ns
            ops.append(event)
    except ProcessIdentityError as exc:
        raise SocketReplayError("Invalid socket or exec identity") from exc

    fd_to_generation = {}
    generations = {}
    cookies = {}
    retired_cookies = set()
    retired_fds = set()
    connects = []
    created = reused = 0
    for i, op in enumerate(ops):
        fd = op.fd
        if op.kind == "SOCKET":
            if fd in fd_to_generation:
                raise SocketReplayError("Socket overwrites active descriptor")
            created += 1
            reused += fd in retired_fds
            fd_to_generation[fd] = created
            generations[created] = {"fds": {fd}, "cookie": None, "connected": False}
            continue
        if fd not in fd_to_generation:
            raise SocketReplayError("Unknown descriptor operation")
        generation = fd_to_generation[fd]
        g = generations[generation]
        if op.kind == "COOKIE":
            if (op.cookie in retired_cookies
                    or cookies.get(op.cookie, generation) != generation
                    or g["cookie"] not in (None, op.cookie)):
                raise SocketReplayError("Cookie identity conflict or reuse")
            g["cookie"] = op.cookie
            cookies[op.cookie] = generation
        elif op.kind == "DUP":
            if op.other_fd in fd_to_generation or g["cookie"] is None:
                raise SocketReplayError("Unsupported duplicate or unknown cookie")
            reused += op.other_fd in retired_fds
            fd_to_generation[op.other_fd] = generation
            g["fds"].add(op.other_fd)
        elif op.kind == "CONNECT":
            if g["cookie"] != op.cookie or g["connected"]:
                raise SocketReplayError("Unbound cookie or repeated connect")
            g["connected"] = True
            connects.append(i)
        else:
            if g["cookie"] is None:
                raise SocketReplayError("Closing unidentified socket")
            del fd_to_generation[fd]
            retired_fds.add(fd)
            g["fds"].remove(fd)
            if not g["fds"]:
                retired_cookies.add(g["cookie"])
                del cookies[g["cookie"]]
                del generations[generation]
    return SocketReplay(exec_capture, source, raw, hashlib.sha256(raw).hexdigest(),
                        tuple(ops), tuple(connects), len(fd_to_generation),
                        created, reused)


def verify_socket_replay(replay):
    if not isinstance(replay, SocketReplay):
        raise SocketReplayError("Explicit socket replay required")
    checked = replay_socket_operations(
        replay.raw, exec_capture=replay.exec_capture, source=replay.source, loss_state="none_reported",
        initial_tracked_fds_empty=True)
    if checked != replay:
        raise SocketReplayError("Socket replay differs from raw")
    return checked
