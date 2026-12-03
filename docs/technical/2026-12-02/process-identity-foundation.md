# v0.7 Detection Phase 14A-1 — process identity capture foundation

2026-12-02 KST / implementation candidate / actual trace capture pending.

## Baseline

Phase 13B exact head `ec64abf02d0a69e5c148c2f79c8413aaff154777` passed
[Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46676107511),
[Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46676106592),
and [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46676106521).
Phase 12 and 13C AWS smoke remains pending. Development log 3.24 records a
previous operator-reported single benign child comparison (no original stdout).
It does not establish a general collector or the new transport.

## Design

The new module has two independent paths, not a full operation-time collector.
The first decodes exactly one externally captured, ASCII tab-separated P1 EXEC
record (new proposed protocol). The fields are monotonic ns, tgid, tid, ppid,
effective uid, PID and user namespace levels, PID/user/network/time namespace
inodes, start_boottime ns. Only a leader in initial PID/user namespaces is
supported. The externally approved scope contains boot UUID and namespace
device/inode identities; the raw record contains only the inodes, not the
boot/device provenance. Scope equality is not authorization or authentication.
The producer must supply operation-time kernel fields and host monotonic time,
independently establish zero time offsets, capture window and loss accounting.
No producer or attachment is implemented in this step. No trace text is
synthesized from /proc or audit.

The second path reads only the calling process leader's /proc/self/stat
and timens_offsets plus process scope and OS identity calls. It compares
two bounded state readings inside existing clock brackets; it refuses
nonzero time offsets, PID/TID/PPID disagreement or state changes.
Because the Linux timens_offsets view refers to time_for_children, require
that namespace to equal the current time namespace before and after reading.
The comparison also validates each supplied clock bracket's width and order.
The caller must independently approve scope and keep it stable. The self
reference does not independently prove initial PID/user namespace levels,
and repeated equal samples do not exclude transient changes. No other PID,
cmdline, environment, executable contents, socket or privileged attach is read.

Linux proc stat field 22 expresses starttime in clock ticks. For the narrow
zero-boottime-offset case and a clock tick rate that evenly divides 1e9,
start_ticks = start_boottime_ns // (1e9 // SC_CLK_TCK). This agrees with the
integral tick conversion, not a guarantee for arbitrary kernels/namespaces.
Do not compare start_boottime directly with monotonic event time; they are
different clocks. The comparison requires the reference read to follow the
observed exec and fit within the same bounded receiver window (max 30 s).
No cross-sensor UTC calibration or suspend validation is inferred.

The exact raw line and SHA-256 are retained privately. Malformed, oversized,
duplicate/multiple, noncanonical decimal, loss reported/unknown, invalid
scope/time/identity or unsupported record rejects the capture. A matching
reference is a diagnostic field match, not proof of identity across arbitrary
process reuse. Capture completeness, authentication, operation-time
verification, audit serial binding and review flags remain False.
No executable path, audit serial, FD or socket cookie is fabricated; this
module cannot generate an existing witness row. Existing process/socket
mapping, snapshot/listener, evaluation and DB contracts remain unchanged.

## Verification and next gate

14 synthetic/mocked methods cover trace shape, scope/identity/clock limits,
tick conversion, mismatch and tamper/order/clock handling, proc stat comm
parsing, time offsets, self leader checks, stable double read and read failure.
No actual /proc access or trace attachment by those new tests. Exact-head CI
pending. No AWS actions performed. Phase 14A-2 must implement a separately
approved bounded actual producer, validate kernel field layouts, trace
diagnostics/loss and independent self-reference coordination on an isolated
benign task. Actual exec path and audit serial association must be obtained
independently. Fork/exec/exit, nonleader threads, user/PID namespace translation,
socket FD/cookie lifecycle, and same-Run integration remain separate gates.

References:
- [proc_pid_stat(5)](https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html)
- [time_namespaces(7)](https://man7.org/linux/man-pages/man7/time_namespaces.7.html)
- [Linux time namespace implementation](https://kernel.googlesource.com/pub/scm/linux/kernel/git/torvalds/linux/+/c7decec2f2d2ab0366567f9e30c0e1418cece43f/kernel/time/namespace.c)
- [Linux proc stat implementation](https://github.com/torvalds/linux/blob/master/fs/proc/array.c)
- [Existing process-socket contract](../2026-11-26/scenario-b-process-socket-mapping.md)
- [Witness field gates](../2026-11-27/scenario-b-witness-field-gates.md)
- [Clock consistency](../2026-11-27/scenario-b-clock-consistency.md)
