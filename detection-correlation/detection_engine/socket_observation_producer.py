"""Fixed S1 FD lifecycle producer candidate, not a general socket collector.

Opt-in trusted Linux/bpftrace scope only. Trace only the fixed child;
no connect, payload, arbitrary target, privilege escalation or persistence.
Kernel syscall exit observes returned SO_COOKIE bytes, not sk_cookie proof.
Live compile/attach and independent same-child U1 comparison are pending.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
import selectors
import subprocess

from .conntrack_acquisition import AcquisitionError, _clock_sample, _check_clock
from .process_identity import (
    ProcessIdentityError, _check_scope, read_self_reference,
    decode_single_exec_capture,
)
from .process_observation_producer import (
    PROBE as EXEC_PROBE, ProducerError, _abort, _remaining, MAX_RUN_NS,
)
from .socket_identity_replay import SocketReplay, SocketReplayError, replay_socket_operations
from .fixed_child_launch import _fixed_python_command

MAX_STDOUT = 8192
_SEQUENCE = ("SOCKET", "COOKIE", "DUP", "COOKIE", "CLOSE",
             "SOCKET", "COOKIE", "CLOSE", "CLOSE")
# Fixed trusted interpreter and inline benign workload; no caller target.
_CHILD = """import socket,fcntl
with socket.socket(socket.AF_INET,socket.SOCK_STREAM,socket.IPPROTO_TCP) as a:
    c=a.getsockopt(socket.SOL_SOCKET,57,8)
    d=fcntl.fcntl(a.fileno(),fcntl.F_DUPFD_CLOEXEC,0)
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM,socket.IPPROTO_TCP,fileno=d) as b:
        assert b.getsockopt(socket.SOL_SOCKET,57,8)==c
        a.close()
        with socket.socket(socket.AF_INET,socket.SOCK_STREAM,socket.IPPROTO_TCP) as z:
            assert z.getsockopt(socket.SOL_SOCKET,57,8)!=c
            z.close()
        b.close()
"""
_MAPS = ("phase", "pending", "family", "kind", "protocol",
         "fd", "optval", "optlen", "first", "duplicate", "second")
_IDENTITY = r"""
    $t = curtask;
    $p = $t->thread_pid;
    $c = $t->cred;
    $n = $t->nsproxy;
"""
_ID_ARGS = ("nsecs(monotonic), (uint64)$t->tgid, (uint64)$t->pid, "
            "(uint64)$t->real_parent->tgid, (uint64)$c->euid.val, "
            "(uint64)$p->numbers[0].ns->ns.inum, (uint64)$c->user_ns->ns.inum, "
            "(uint64)$n->net_ns->ns.inum, (uint64)$n->time_ns->ns.inum, "
            "$t->start_boottime")


def _emit(kind, *args):
    fmt = r"S1\t" + kind + r"\t" + r"\t".join(["%llu"] * 10 + ["%lld"] * len(args)) + r"\n"
    # Cookies are uint64 and must not be rendered as signed decimal.
    if kind == "COOKIE":
        fmt = fmt.replace(r"%lld\t%lld\t%lld\n", r"%lld\t%llu\t%lld\n")
    return _IDENTITY + 'printf("' + fmt + '", ' + _ID_ARGS + ", " + ", ".join(args) + ");\n"


def _build_probe():
    # Fixed child-only tracepoints, scalar initialized maps avoid missing-key
    # lookups. Unexpected operation/return emits a record rejected by parser.
    # FD syscall arguments may be unsigned in tracepoint BTF; use signed
    # int64 consistently with syscall returns and the -1 sentinel.
    start = "BEGIN {\n" + "\n".join(
        "@" + name + " = " + ("-1" if name in ("first", "duplicate", "second") else "0") + ";"
        for name in _MAPS) + "\n}\n"
    end = 'END {\nif (@phase != 9 || @pending != 0) { printf("REJECT\\n"); }\n' + \
        "\n".join("clear(@" + name + ");" for name in _MAPS) + "\n}\n"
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
    if (args.ret >= 0 && (@phase == 0 || @phase == 5)) {
        if (@phase == 0) { @first = args.ret; } else { @second = args.ret; }
""" + _emit("SOCKET", "args.ret", "@family", "@kind", "@protocol") + r"""
        @phase += 1;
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
    if (args.ret == 0 && ((@phase == 1 && @fd == @first)
                       || (@phase == 3 && @fd == @duplicate)
                       || (@phase == 6 && @fd == @second))) {
        $len = *uptr((uint32 *)@optlen);
        if ($len == 8) {
            $cookie = *uptr((uint64 *)@optval);
""" + _emit("COOKIE", "@fd", "$cookie", "args.ret") + r"""
            @phase += 1;
        } else { printf("REJECT\n"); }
    } else { printf("REJECT\n"); }
    @pending = 0;
}
tracepoint:syscalls:sys_enter_fcntl /pid == cpid && args.cmd == 1030/
{
    @pending = 3;
    @fd = (int64)args.fd;
}
tracepoint:syscalls:sys_exit_fcntl /pid == cpid && @pending == 3/
{
    if (args.ret >= 0 && @phase == 2 && @fd == @first) {
        @duplicate = args.ret;
""" + _emit("DUP", "@fd", "args.ret") + r"""
        @phase += 1;
    } else { printf("REJECT\n"); }
    @pending = 0;
}
tracepoint:syscalls:sys_enter_close
/pid == cpid && @phase > 0 &&
 ((int64)args.fd == @first || (int64)args.fd == @duplicate || (int64)args.fd == @second)/
{
    @pending = 4;
    @fd = (int64)args.fd;
}
tracepoint:syscalls:sys_exit_close /pid == cpid && @pending == 4/
{
    if (args.ret == 0 && ((@phase == 4 && @fd == @first)
                       || (@phase == 7 && @fd == @second)
                       || (@phase == 8 && @fd == @duplicate))) {
""" + _emit("CLOSE", "@fd", "args.ret") + r"""
        if (@phase == 4) { @first = -1; }
        if (@phase == 7) { @second = -1; }
        if (@phase == 8) { @duplicate = -1; }
        @phase += 1;
    } else { printf("REJECT\n"); }
    @pending = 0;
}
""" + end


PROBE = _build_probe()
def _command():
    return _fixed_python_command(PROBE, _CHILD)


@dataclass(frozen=True)
class KernelFdSmoke:
    replay: SocketReplay = field(repr=False)
    transport_stdout: bytes = field(repr=False)
    transport_sha256: str = field(repr=False)
    probe_sha256: str
    operation_count: int
    fd_reused: bool
    capture_completeness_verified: bool = field(default=False, init=False)
    independent_child_match_verified: bool = field(default=False, init=False)
    socket_ownership_verified: bool = field(default=False, init=False)


def _decode(raw, *, expected_scope, start_ns, end_ns, clk_tck):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_STDOUT or not raw.endswith(b"\n"):
        raise ProducerError("Invalid bounded S1 transport")
    # Match only the already observed bpftrace trailing two empty lines.
    framed = raw[:-2] if raw.endswith(b"\n\n\n") else raw
    lines = framed[:-1].split(b"\n")
    if (len(lines) != 10 or not lines[0].startswith(b"P1\tEXEC\t")
            or any(not line.startswith(b"S1\t") for line in lines[1:])):
        raise ProducerError("Unexpected P1/S1 transport records")
    try:
        exec_capture = decode_single_exec_capture(lines[0]+b"\n",
            expected_scope=expected_scope, window_start_ns=start_ns,
            window_end_ns=end_ns, clk_tck=clk_tck, loss_state="none_reported")
        replay = replay_socket_operations(b"\n".join(lines[1:])+b"\n",
            exec_capture=exec_capture, source="kernel", loss_state="none_reported",
            initial_tracked_fds_empty=True)
    except (ProcessIdentityError, SocketReplayError) as exc:
        raise ProducerError("Invalid P1/S1 replay") from exc
    ops = replay.operations
    if (tuple(op.kind for op in ops) != _SEQUENCE
            or replay.created_count != 2 or replay.open_fd_count != 0
            or replay.connect_indices
            or ops[1].fd != ops[0].fd or ops[2].fd != ops[0].fd
            or ops[3].fd != ops[2].other_fd or ops[4].fd != ops[0].fd
            or ops[6].fd != ops[5].fd or ops[7].fd != ops[5].fd
            or ops[8].fd != ops[2].other_fd):
        raise ProducerError("Unexpected S1 FD smoke sequence")
    return KernelFdSmoke(replay, raw, hashlib.sha256(raw).hexdigest(),
                         hashlib.sha256(PROBE.encode("ascii")).hexdigest(),
                         len(ops), ops[0].fd == ops[5].fd)


def _read_output(proc, deadline):
    raw = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(proc.stdout, selectors.EVENT_READ, "stdout")
        selector.register(proc.stderr, selectors.EVENT_READ, "stderr")
        while selector.get_map():
            events = selector.select(_remaining(deadline))
            if not events:
                raise ProducerError("S1 output deadline exceeded")
            for key, _ in events:
                cap = MAX_STDOUT - len(raw) if key.data == "stdout" else 1024
                data = os.read(key.fileobj.fileno(), min(4096, cap + 1))
                if not data:
                    selector.unregister(key.fileobj)
                elif key.data == "stderr":
                    raise ProducerError("S1 diagnostic output rejected")
                elif len(data) > cap:
                    raise ProducerError("S1 output limit exceeded")
                else:
                    raw.extend(data)
                _remaining(deadline)
    return bytes(raw)


def _run_fixed(deadline):
    with _command() as command:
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
            raise ProducerError("S1 tracer nonzero exit")
        return raw
    finally:
        try:
            if not reaped:
                _abort(proc)
        finally:
            proc.stdout.close()
            proc.stderr.close()


def capture_benign_fd_lifecycle(*, expected_scope):
    """Explicit caller-approved fixed child trace; no implicit elevation."""
    _check_scope(expected_scope)
    try:
        before = read_self_reference(expected_scope=expected_scope)
        start = _clock_sample()
        deadline = start.monotonic_after_ns + MAX_RUN_NS
        raw = _run_fixed(deadline)
        end = _clock_sample()
        if end.monotonic_after_ns > deadline:
            raise ProducerError("S1 capture exceeded window")
        after = read_self_reference(expected_scope=expected_scope)
        if before.state != after.state:
            raise ProducerError("S1 operator state changed")
        _check_clock(before.finished, start)
        _check_clock(start, end)
        _check_clock(end, after.started)
        _check_clock(before.started, after.finished)
        return _decode(raw, expected_scope=expected_scope,
                       start_ns=start.monotonic_after_ns,
                       end_ns=end.monotonic_before_ns, clk_tck=before.state.clk_tck)
    except (OSError, subprocess.TimeoutExpired, AcquisitionError, ProcessIdentityError) as exc:
        raise ProducerError("S1 producer failed") from exc
