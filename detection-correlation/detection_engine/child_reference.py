"""Private, bounded child self-reference exchange. Not a historical witness.

No child launch, file creation or tracing. Run the reference reader inside
the authorized child; transfer the exact bytes independently of tracer output.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import struct

from .conntrack_acquisition import AcquisitionScope, NamespaceIdentity, ClockSample
from .process_identity import (
    ProcessScope, ProcessIdentity, SelfState, SelfReference, ProcessIdentityError, ExecCapture,
    read_self_reference, compare_exec_reference, _check_scope, _uint, _tick_rate,
    PID_MAX, EUID_MAX, MAX_WINDOW_NS,
)
from .conntrack_acquisition import MAX_CLOCK_SAMPLE_NS, _check_clock, AcquisitionError

# Versioned binary framing: boot UUID ASCII + 19 unsigned 64-bit fields.
_MAGIC = b"capstone:self-reference:v1\0"
_FORMAT = struct.Struct("!36s19Q")
SIZE = len(_MAGIC) + _FORMAT.size


@dataclass(frozen=True)
class ChildReference:
    reference: SelfReference = field(repr=False)
    raw: bytes = field(repr=False)
    sha256: str = field(repr=False)


def _validate(reference):
    if not isinstance(reference, SelfReference) or not isinstance(reference.state, SelfState):
        raise ProcessIdentityError("Explicit self reference required")
    state = reference.state
    _check_scope(state.scope)
    ident = state.identity
    if (not isinstance(ident, ProcessIdentity)
            or not _uint(ident.pid, PID_MAX, positive=True)
            or not _uint(ident.ppid, PID_MAX) or not _uint(ident.euid, EUID_MAX)
            or not _uint(ident.start_ticks)):
        raise ProcessIdentityError("Invalid reference identity")
    _tick_rate(state.clk_tck)
    for s in (reference.started, reference.finished):
        if (not isinstance(s, ClockSample) or not _uint(s.monotonic_before_ns)
                or not _uint(s.monotonic_after_ns) or not _uint(s.realtime_ns, positive=True)
                or not 0 <= s.monotonic_after_ns - s.monotonic_before_ns <= MAX_CLOCK_SAMPLE_NS):
            raise ProcessIdentityError("Invalid reference clock")
    try:
        _check_clock(reference.started, reference.finished)
    except AcquisitionError as exc:
        raise ProcessIdentityError("Inconsistent reference clock") from exc
    if reference.finished.monotonic_after_ns - reference.started.monotonic_before_ns > MAX_WINDOW_NS:
        raise ProcessIdentityError("Reference window too wide")


def encode_self_reference(reference):
    _validate(reference)
    s = reference.state
    scope = s.scope
    ns = (scope.pid_namespace, scope.user_namespace,
          scope.acquisition.network, scope.acquisition.clock)
    values = [x for n in ns for x in (n.device, n.inode)]
    values += [s.identity.pid, s.identity.ppid, s.identity.euid,
               s.identity.start_ticks, s.clk_tck]
    # Five identity fields + eight namespace fields + six clock fields = 19.
    values += [reference.started.monotonic_before_ns, reference.started.realtime_ns,
               reference.started.monotonic_after_ns, reference.finished.monotonic_before_ns,
               reference.finished.realtime_ns, reference.finished.monotonic_after_ns]
    return _MAGIC + _FORMAT.pack(scope.acquisition.boot_id.encode("ascii"), *values)


def capture_self_reference_bytes(*, expected_scope: ProcessScope):
    """Explicit self-only read; the caller owns private transport and approval."""
    return encode_self_reference(read_self_reference(expected_scope=expected_scope))


def decode_child_reference(raw, *, expected_scope: ProcessScope):
    _check_scope(expected_scope)
    if not isinstance(raw, bytes) or len(raw) != SIZE or not raw.startswith(_MAGIC):
        raise ProcessIdentityError("Invalid child reference framing")
    boot, *v = _FORMAT.unpack(raw[len(_MAGIC):])
    try:
        boot_id = boot.decode("ascii")
    except UnicodeError as exc:
        raise ProcessIdentityError("Invalid boot identity") from exc
    ns = [NamespaceIdentity(*v[i:i+2]) for i in range(0, 8, 2)]
    scope = ProcessScope(AcquisitionScope(boot_id, ns[2], ns[3]), ns[0], ns[1])
    if scope != expected_scope:
        raise ProcessIdentityError("Child reference scope mismatch")
    state = SelfState(scope, ProcessIdentity(*v[8:12]), v[12])
    reference = SelfReference(state, ClockSample(*v[13:16]), ClockSample(*v[16:19]))
    _validate(reference)
    if encode_self_reference(reference) != raw:
        raise ProcessIdentityError("Noncanonical child reference")
    return ChildReference(reference, raw, hashlib.sha256(raw).hexdigest())


def compare_child_capture(capture, child):
    if not isinstance(capture, ExecCapture) or not isinstance(child, ChildReference):
        raise ProcessIdentityError("Explicit child reference required")
    checked = decode_child_reference(child.raw, expected_scope=capture.observation.scope)
    if checked != child:
        raise ProcessIdentityError("Child reference differs from raw")
    return compare_exec_reference(capture, checked.reference)
