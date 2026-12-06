# v0.8 Detection — same-child P1/S1/U1 loopback connect

2026-12-02 KST / implementation candidate; CI and actual field run pending.

## Design

Reuse the existing fixed S1 connect probe and independently executed user child workload. One supervisor-owned ephemeral IPv4 loopback listener. The tracer launches the trusted local checkout child with fixed interpreter, explicit port and a fresh private frame path. The child reads its own process reference and records SOCKET/COOKIE/CONNECT/CLOSE; it writes a bounded exclusive mode-0600 frame (no symlink follow, no overwrite) inside the supervisor's temporary directory. Kernel trace goes through separately bounded stdout, strict stderr and exit checks. Read the private regular file only after tracer completion; enforce owner, permissions, size, link count and metadata stability. This is a separate local channel, not cryptographic authentication against same-UID or root interference. Normal unwind removes the directory; abrupt termination can leave private data. No persistent DB or evidence publication.

Re-decode kernel and user raw bytes, check P1 parent equals actual tracer PID and effective UID matches supervisor (direct-parent assumption; fail closed if tracer launcher differs), compare independent post-exec self-reference, replay user operations against original P1, require identical semantic FD/cookie/tuple and order, one connect, all tracked descriptors closed. Parent accepted tuple must match both streams. Each user timestamp follows its kernel observation within provisional 100ms. Check clock brackets, bounded supervisor lifetime and stable scope. Preserve both private raw sources and digests; no synthetic U1, no authenticated identity/ownership, no capture completeness, audit binding or DB write. Fixed local trusted environment only; no arbitrary remote target or payload.

## Verification and remaining work

Seven synthetic/mock/local temporary file methods: join, mismatch and lag rejection, private file bounds/mode/symlink, fixed command and subprocess supervision. No actual kernel probe compile or network run in these tests. Exact-head CI pending. Actual bpftrace argument parsing, direct parent, BTF fields, trace ordering, file cleanup and child exit behavior require approved Kali validation. Parent accepts after the child closes; therefore no synchronized snapshot or notification window is established yet. Next: coordinated connect held open through a snapshot with ready listener, then same-Run audit/EVE association and independent evaluation. Do not claim Scenario B completion.

## Follow-up — final implementation and verification (2026-12-07 KST)

The kernel and user streams are compared semantically, not as identical raw bytes. The final implementation in [same_child_connect.py](../../../detection-correlation/detection_engine/same_child_connect.py) projects each replay operation to the five fields that identify its meaning:

```python
def _semantic(replay):
    return tuple((o.kind, o.fd, o.other_fd, o.cookie, o.socket_tuple)
                 for o in replay.operations)
```

For each paired operation the user observation must not precede the kernel observation. The lag calculation and rejection branch are taken from the same implementation:

```python
lags = tuple(b.monotonic_ns - a.monotonic_ns
             for a, b in zip(kr.operations, ur.operations))
if any(not 0 <= lag <= MAX_REFERENCE_LAG_NS for lag in lags):
    raise ProducerError("Independent socket observation order or lag mismatch")
```

`MAX_REFERENCE_LAG_NS = 100_000_000` (100 ms) in [witness_diagnostic.py](../../../detection-correlation/detection_engine/witness_diagnostic.py) is an acceptance limit, not a measurement of clock accuracy. The earlier inline launch was replaced with a private fixed script in #200; both independently decoded streams and the parent accept endpoint remain required.

| Environment | Operations | Maximum observed lag | Result |
| --- | ---: | ---: | --- |
| Kali, patched bpftrace | 4 | 14,556 ns | process, operation, peer match |
| AWS, stock bpftrace 0.25.0, committed #200 | 4 | 35,881 ns | process, operation, peer match |

The maxima correspond to 14.556 µs and 35.881 µs respectively (1 µs = 1,000 ns); these are individual restricted runs, not a comparative performance benchmark. Source: [Kali results](../2026-12-06/s1-tcp-same-child-coordinated-live-validation.md), [AWS results](../2026-12-07/aws-witness-child-launch-validation.md). General ownership, operation-time identity, audit binding, completeness, NAT and full Scenario B remain unverified.
