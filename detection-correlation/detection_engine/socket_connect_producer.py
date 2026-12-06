"""Fixed loopback P1/S1 TCP connect candidate, not a general collector.

Separate kernel tcp_v4_connect return and syscall exit records, strict join,
parent accepted tuple comparison. Actual bpftrace compile/attach unverified.
No arbitrary target, payload, implicit elevation, persistence or authority.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
import socket
import subprocess
import sys
import time

from .conntrack_acquisition import AcquisitionError, _clock_sample, _check_clock
from .conntrack_decode import TcpTuple
from .connect_witness_harness import _endpoint, _port
from .process_identity import (
    ProcessIdentityError, _check_scope, _number, read_self_reference,
    decode_single_exec_capture,
)
from .process_observation_producer import (
    PROBE as EXEC_PROBE, ProducerError, _abort, _remaining, MAX_RUN_NS,
)
from .socket_observation_producer import (
    _emit, _IDENTITY, _ID_ARGS, _read_output, MAX_STDOUT,
)
from .socket_identity_replay import SocketReplay, SocketReplayError, replay_socket_operations
from .fixed_child_launch import _fixed_python_command

_LOOPBACK = "127.0.0.1"
_CHILD = """import socket,sys
with socket.socket(socket.AF_INET,socket.SOCK_STREAM,socket.IPPROTO_TCP) as s:
    s.getsockopt(socket.SOL_SOCKET,57,8)
    s.connect(("127.0.0.1",int(sys.argv[1])))
    s.close()
"""
_MAPS = ("phase", "pending", "fd", "family", "kind", "protocol", "optval",
         "optlen", "socketfd", "kernel_seen")


def _build_probe():
    start = "BEGIN {\n" + "\n".join("@" + name + " = "
        + ("-1" if name == "socketfd" else "0") + ";" for name in _MAPS) + "\n}\n"
    end = 'END {\nif (@phase != 4 || @pending != 0 || @kernel_seen != 1) { printf("REJECT\\n"); }\n' + \
        "\n".join("clear(@" + name + ");" for name in _MAPS) + "\n}\n"
    # Separate K1 and X1 rows avoid a large single printf and preserve the
    # actual kernel-function vs syscall timestamps. K1 contains no U1 data.
    # Match unsigned tracepoint FD arguments to signed return/sentinel maps.
    return start + EXEC_PROBE + r"""
tracepoint:syscalls:sys_enter_socket
/pid == cpid &&
 args.family == 2 &&
 args.protocol == 6 &&
 (args.type == 1 || args.type == 524289)/
{
    @pending = 1;
    @family = args.family;
    @kind = args.type;
    @protocol = args.protocol;
}
tracepoint:syscalls:sys_exit_socket /pid == cpid && @pending == 1/
{
    if (@phase == 0 && args.ret >= 0) {
        @socketfd = args.ret;
""" + _emit("SOCKET", "args.ret", "@family", "@kind", "@protocol") + r"""
        @phase = 1;
    } else { printf("REJECT\n"); }
    @pending = 0;
}
tracepoint:syscalls:sys_enter_getsockopt /pid == cpid && args.level == 1 && args.optname == 57/
{
    if (args.optval) {
        if (args.optlen) {
            @pending = 2;
            @fd = (int64)args.fd;
            @optval = (uint64)args.optval;
            @optlen = (uint64)args.optlen;
        } else { printf("REJECT\n"); }
    } else { printf("REJECT\n"); }
}
tracepoint:syscalls:sys_exit_getsockopt /pid == cpid && @pending == 2/
{
    if (@phase == 1 && @fd == @socketfd && args.ret == 0) {
        $len = *uptr((uint32 *)@optlen);
        if ($len == 8) {
            $cookie = *uptr((uint64 *)@optval);
""" + _emit("COOKIE", "@fd", "$cookie", "args.ret") + r"""
            @phase = 2;
        } else { printf("REJECT\n"); }
    } else { printf("REJECT\n"); }
    @pending = 0;
}
tracepoint:syscalls:sys_enter_connect
/pid == cpid &&
 @socketfd >= 0 &&
 (int64)args.fd == @socketfd/
{
    if (@phase == 2 && @pending == 0) {
        @pending = 3;
        @fd = (int64)args.fd;
    } else { printf("REJECT\n"); }
}
fexit:tcp_v4_connect /pid == cpid && @pending == 3/
{
    if (@kernel_seen == 0 && retval == 0) {
        $sk = args.sk;
        printf("K1\tTCP4\t%llu\t%llu\t%llu\t%lld\t%lld\t%llu\t%u\t%u\t%s\t%u\t%s\t%u\n",
            nsecs(monotonic), (uint64)pid, (uint64)tid, @fd, retval,
            (uint64)$sk->__sk_common.skc_cookie.counter,
            $sk->__sk_common.skc_family, $sk->sk_protocol,
            ntop(2, $sk->__sk_common.skc_rcv_saddr), $sk->__sk_common.skc_num,
            ntop(2, $sk->__sk_common.skc_daddr), bswap($sk->__sk_common.skc_dport));
        @kernel_seen = 1;
    } else { printf("REJECT\n"); }
}
tracepoint:syscalls:sys_exit_connect /pid == cpid && @pending == 3/
{
    if (@phase == 2 && @kernel_seen == 1 && args.ret == 0) {
""" + _IDENTITY + 'printf("X1\\tCONNECT\\t' + r"\t".join(["%llu"]*10+["%lld"]*2) + r'\n", ' + _ID_ARGS + r""", @fd, args.ret);
        @phase = 3;
    } else { printf("REJECT\n"); }
    @pending = 0;
}
tracepoint:syscalls:sys_enter_close /pid == cpid && (int64)args.fd == @socketfd/
{
    @pending = 4;
    @fd = (int64)args.fd;
}
tracepoint:syscalls:sys_exit_close /pid == cpid && @pending == 4/
{
    if (@phase == 3 && args.ret == 0 && @fd == @socketfd) {
""" + _emit("CLOSE", "@fd", "args.ret") + r"""
        @phase = 4;
        @socketfd = -1;
    } else { printf("REJECT\n"); }
    @pending = 0;
}
""" + end


PROBE = _build_probe()


def _command(port):
    # Private helper: only called with port of our own bound listener.
    _port(port)
    return _fixed_python_command(PROBE, _CHILD, arguments=(str(port),))


@dataclass(frozen=True)
class KernelConnectSmoke:
    replay: SocketReplay = field(repr=False)
    transport_stdout: bytes = field(repr=False)
    transport_sha256: str = field(repr=False)
    probe_sha256: str
    kernel_return_observation_ns: int
    peer_tuple_matched: bool
    capture_completeness_verified: bool = field(default=False, init=False)
    independent_child_match_verified: bool = field(default=False, init=False)
    socket_ownership_verified: bool = field(default=False, init=False)


def _decode(raw, *, expected_scope, start_ns, end_ns, clk_tck,
            server_endpoint, peer_endpoint):
    local, peer = _endpoint(server_endpoint), _endpoint(peer_endpoint)
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_STDOUT or not raw.endswith(b"\n"):
        raise ProducerError("Invalid bounded connect transport")
    framed = raw[:-2] if raw.endswith(b"\n\n\n") else raw
    lines = framed[:-1].split(b"\n")
    if len(lines) != 6 or any(not line for line in lines):
        raise ProducerError("Unexpected connect transport records")
    p1, created, cookie, kernel, syscall, closed = lines
    if not (created.startswith(b"S1\tSOCKET\t") and cookie.startswith(b"S1\tCOOKIE\t")
            and closed.startswith(b"S1\tCLOSE\t")):
        raise ProducerError("Unexpected connect operation sequence")
    k, x = kernel.split(b"\t"), syscall.split(b"\t")
    if len(k) != 14 or k[:2] != [b"K1", b"TCP4"] or len(x) != 14 or x[:2] != [b"X1", b"CONNECT"]:
        raise ProducerError("Unexpected kernel/syscall connect record")
    try:
        ex = decode_single_exec_capture(p1+b"\n", expected_scope=expected_scope,
            window_start_ns=start_ns, window_end_ns=end_ns, clk_tck=clk_tck,
            loss_state="none_reported")
        obs = ex.observation
        stamp, pid, tid, fd = (_number(v) for v in k[2:6])
        if ((pid, tid) != (obs.identity.pid, obs.tid)
                or k[6] != b"0" or x[13] != b"0" or k[5] != x[12]
                or not _number(k[7], positive=True)
                or k[8:10] != [b"2", b"6"]
                or not _number(cookie.split(b"\t")[2]) < stamp < _number(x[2])):
            raise ProducerError("Kernel/syscall connect identity or return mismatch")
        # Reconstruct the canonical S1 row solely from observed K1/X1.
        # Kernel return buffer cookie from prior COOKIE must match struct sock
        # cookie at tcp_v4_connect return through ordinary replay validation.
        connect = b"\t".join([b"S1", b"CONNECT", *x[2:12], x[12], k[7],
                              x[13], k[6], *k[8:14]])
        replay = replay_socket_operations(b"\n".join((created, cookie, connect, closed))+b"\n",
            exec_capture=ex, source="kernel", loss_state="none_reported",
            initial_tracked_fds_empty=True)
    except (ProcessIdentityError, SocketReplayError, IndexError) as exc:
        raise ProducerError("Invalid kernel connect replay") from exc
    expected = TcpTuple(peer[0], peer[1], local[0], local[1])
    if (tuple(op.kind for op in replay.operations) != ("SOCKET", "COOKIE", "CONNECT", "CLOSE")
            or replay.connect_indices != (2,) or replay.created_count != 1
            or replay.open_fd_count != 0 or replay.operations[2].socket_tuple != expected):
        raise ProducerError("Kernel connect peer tuple or lifecycle mismatch")
    return KernelConnectSmoke(replay, raw, hashlib.sha256(raw).hexdigest(),
                              hashlib.sha256(PROBE.encode("ascii")).hexdigest(), stamp, True)


def _run_fixed(deadline, port):
    with _command(port) as command:
        return _run_command(deadline, command)


def _run_command(deadline, command):
    proc = subprocess.Popen(command, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False,
        start_new_session=True, close_fds=True, cwd="/",
        env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"})
    reaped = False
    try:
        raw = _read_output(proc, deadline)
        code = proc.wait(timeout=_remaining(deadline))
        reaped = True
        _remaining(deadline)
        if code != 0:
            raise ProducerError("Kernel connect tracer nonzero exit")
        return raw
    finally:
        try:
            if not reaped:
                _abort(proc)
        finally:
            proc.stdout.close()
            proc.stderr.close()


def capture_benign_connect(*, expected_scope):
    """Explicit local caller approval; no implicit elevation or external target."""
    _check_scope(expected_scope)
    if sys.platform != "linux" or sys.byteorder != "little" or socket.getdefaulttimeout() is not None:
        raise ProducerError("Linux little-endian blocking socket scope required")
    try:
        before = read_self_reference(expected_scope=expected_scope)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP) as server:
            server.bind((_LOOPBACK, 0))
            server.listen(1)
            local = _endpoint(server.getsockname())
            start = _clock_sample()
            deadline = start.monotonic_after_ns + MAX_RUN_NS
            raw = _run_fixed(deadline, local[1])
            end = _clock_sample()
            if end.monotonic_after_ns > deadline:
                raise ProducerError("Kernel connect capture exceeded window")
            server.settimeout(_remaining(deadline))
            accepted, address = server.accept()
            with accepted:
                peer = _endpoint(address)
                if _endpoint(accepted.getsockname()) != local or _endpoint(accepted.getpeername()) != peer:
                    raise ProducerError("Accepted endpoint mismatch")
            after = read_self_reference(expected_scope=expected_scope)
            _remaining(deadline)
        if before.state != after.state:
            raise ProducerError("Kernel connect operator state changed")
        _check_clock(before.finished, start)
        _check_clock(start, end)
        _check_clock(end, after.started)
        _check_clock(before.started, after.finished)
        return _decode(raw, expected_scope=expected_scope, start_ns=start.monotonic_after_ns,
                       end_ns=end.monotonic_before_ns, clk_tck=before.state.clk_tck,
                       server_endpoint=local, peer_endpoint=peer)
    except (OSError, subprocess.TimeoutExpired, AcquisitionError, ProcessIdentityError, ValueError) as exc:
        if isinstance(exc, ProducerError):
            raise
        raise ProducerError("Kernel connect capture failed") from exc
