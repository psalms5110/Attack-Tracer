"""Fixed benign exec observation producer (Phase 14A-2).

Explicit opt-in only. Requires separately authorized, trusted local bpftrace
0.25 and BTF, approved initial PID/user namespace and zero time offsets.
No arbitrary commands/PIDs, sudo, policy changes, network or persistence.
This is an unverified live producer candidate, not a general collector.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import os
import selectors
import signal
import subprocess
import time

from .conntrack_acquisition import (
    AcquisitionError, ClockSample, _clock_sample, _check_clock,
)
from .process_identity import (
    ExecCapture, ProcessIdentityError, ProcessScope, MAX_TRACE_BYTES,
    _check_scope, read_self_reference, decode_single_exec_capture,
)

# Active PID namespace for the supported level-zero subset comes from
# thread_pid, NOT nsproxy->pid_ns_for_children. EUID is cred->euid,
# not bpf_get_current_uid_gid (real UID). No file names/argv are collected.
PROBE = r'''tracepoint:sched:sched_process_exec
/pid == cpid/
{
    $t = curtask;
    $p = $t->thread_pid;
    $c = $t->cred;
    $n = $t->nsproxy;
    printf("P1\tEXEC\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\t%llu\n",
        nsecs(monotonic),
        (uint64)$t->tgid, (uint64)$t->pid,
        (uint64)$t->real_parent->tgid, (uint64)$c->euid.val,
        (uint64)$p->level, (uint64)$c->user_ns->level,
        (uint64)$p->numbers[0].ns->ns.inum,
        (uint64)$c->user_ns->ns.inum,
        (uint64)$n->net_ns->ns.inum,
        (uint64)$n->time_ns->ns.inum,
        $t->start_boottime);
}
'''
# Fixed trusted executable and child. -k requests runtime probe-read
# diagnostics; never use --unsafe or suppress warnings.
COMMAND = ("/usr/bin/bpftrace", "-q", "-k", "-B", "line",
           "-e", PROBE, "-c", "/usr/bin/sleep 1")
MAX_RUN_NS = 20_000_000_000
CLEANUP_SECONDS = 3
MAX_DIAGNOSTIC_BYTES = 1024


class ProducerError(ValueError):
    """No usable producer capture."""


@dataclass(frozen=True)
class ProducerCapture:
    started: ClockSample
    finished: ClockSample
    capture: ExecCapture = field(repr=False)
    probe_sha256: str
    transport_stdout: bytes = field(repr=False)
    transport_stdout_sha256: str = field(repr=False)
    tracer_exit_code: int = field(default=0, init=False)
    # bpftrace exit alone does not prove child exit status or losslessness.
    capture_completeness_verified: bool = field(default=False, init=False)
    operation_time_verified: bool = field(default=False, init=False)
    child_identity_verified: bool = field(default=False, init=False)
    audit_serial_bound: bool = field(default=False, init=False)


def _remaining(deadline):
    ns = deadline - time.monotonic_ns()
    if ns <= 0:
        raise ProducerError("Producer deadline exceeded")
    return ns / 1_000_000_000


def _read_output(proc, deadline):
    """Read bounded pipe output without communicate() buffering all bytes."""
    output = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(proc.stdout, selectors.EVENT_READ, "stdout")
        selector.register(proc.stderr, selectors.EVENT_READ, "stderr")
        while selector.get_map():
            events = selector.select(_remaining(deadline))
            if not events:
                raise ProducerError("Producer output deadline exceeded")
            for key, _ in events:
                cap = MAX_TRACE_BYTES - len(output) if key.data == "stdout" else MAX_DIAGNOSTIC_BYTES
                data = os.read(key.fileobj.fileno(), min(4096, cap + 1))
                if not data:
                    selector.unregister(key.fileobj)
                elif key.data == "stderr":
                    # Any diagnostic, including possible loss/attach warnings,
                    # is rejected; never expose its private contents.
                    raise ProducerError("Producer diagnostic output rejected")
                elif len(data) > cap:
                    raise ProducerError("Producer output limit exceeded")
                else:
                    output.extend(data)
                _remaining(deadline)
    return bytes(output)


def _abort(proc):
    # Only this invocation's private session/process group, never an arbitrary
    # PID. Called before successful wait/reap, so its leader PID is still ours.
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=CLEANUP_SECONDS)
    except subprocess.TimeoutExpired as exc:
        raise ProducerError("Producer cleanup not confirmed") from exc


def _run_fixed(deadline):
    # No shell or inherited BPFTRACE_* environment, user command or cwd.
    proc = subprocess.Popen(
        COMMAND, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, shell=False, start_new_session=True,
        close_fds=True, cwd="/",
        env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"},
    )
    reaped = False
    try:
        raw = _read_output(proc, deadline)
        code = proc.wait(timeout=_remaining(deadline))
        reaped = True
        _remaining(deadline)
        if type(code) is not int or code != 0:
            raise ProducerError("Producer nonzero exit")
        return raw
    finally:
        try:
            if not reaped:
                _abort(proc)
        finally:
            proc.stdout.close()
            proc.stderr.close()


def _extract_exec_record(raw):
    """Accept only one LF-terminated record and the observed two-LF trailer.

    Keep the full bounded transport stdout separately from the decoder input.
    Do not strip whitespace, ignore diagnostics or select a record from
    multiple nonempty lines.
    """
    if (not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_TRACE_BYTES
            or not raw.endswith(b"\n")):
        raise ProducerError("Invalid producer stdout framing")
    record = raw[:-2] if raw.endswith(b"\n\n\n") else raw
    if (record.count(b"\n") != 1
            or not record.startswith(b"P1\tEXEC\t")):
        raise ProducerError("Unexpected producer stdout records")
    return record


def capture_benign_exec(*, expected_scope: ProcessScope):
    """Run one fixed benign child and validate exactly one P1 EXEC observation.

    Caller must separately approve tracing and verify the installed executable,
    initial PID/user namespace and trusted BTF environment. The tracer and its
    child run with existing privileges; this function never elevates them.
    The self references describe the calling operator, not the observed child.
    Actual independent child comparison and audit binding are later gates.
    """
    _check_scope(expected_scope)
    try:
        before = read_self_reference(expected_scope=expected_scope)
        started = _clock_sample()
        deadline = started.monotonic_after_ns + MAX_RUN_NS
        raw = _run_fixed(deadline)
        finished = _clock_sample()
        _check_clock(started, finished)
        if finished.monotonic_after_ns > deadline:
            raise ProducerError("Producer finished outside bounded window")
        after = read_self_reference(expected_scope=expected_scope)
        if before.state != after.state:
            raise ProducerError("Operator identity changed")
        # Check clock consistency across both independent operator samples
        # and the producer interval. No absolute/cross-sensor calibration.
        _check_clock(before.finished, started)
        _check_clock(finished, after.started)
        _check_clock(before.started, after.finished)
        capture = decode_single_exec_capture(
            _extract_exec_record(raw), expected_scope=expected_scope,
            window_start_ns=started.monotonic_after_ns,
            window_end_ns=finished.monotonic_before_ns,
            clk_tck=before.state.clk_tck, loss_state="none_reported")
    except (OSError, subprocess.TimeoutExpired, AcquisitionError,
            ProcessIdentityError) as exc:
        raise ProducerError("Producer execution or identity validation failed") from exc
    return ProducerCapture(started, finished, capture,
                           hashlib.sha256(PROBE.encode("ascii")).hexdigest(),
                           raw, hashlib.sha256(raw).hexdigest())
