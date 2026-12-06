# v0.8 Detection — same-child P1/S1/U1 loopback connect

2026-12-02 KST / implementation candidate; CI and actual field run pending.

## Design

Reuse the existing fixed S1 connect probe and independently executed user child workload. One supervisor-owned ephemeral IPv4 loopback listener. The tracer launches the trusted local checkout child with fixed interpreter, explicit port and a fresh private frame path. The child reads its own process reference and records SOCKET/COOKIE/CONNECT/CLOSE; it writes a bounded exclusive mode-0600 frame (no symlink follow, no overwrite) inside the supervisor's temporary directory. Kernel trace goes through separately bounded stdout, strict stderr and exit checks. Read the private regular file only after tracer completion; enforce owner, permissions, size, link count and metadata stability. This is a separate local channel, not cryptographic authentication against same-UID or root interference. Normal unwind removes the directory; abrupt termination can leave private data. No persistent DB or evidence publication.

Re-decode kernel and user raw bytes, check P1 parent equals actual tracer PID and effective UID matches supervisor (direct-parent assumption; fail closed if tracer launcher differs), compare independent post-exec self-reference, replay user operations against original P1, require identical semantic FD/cookie/tuple and order, one connect, all tracked descriptors closed. Parent accepted tuple must match both streams. Each user timestamp follows its kernel observation within provisional 100ms. Check clock brackets, bounded supervisor lifetime and stable scope. Preserve both private raw sources and digests; no synthetic U1, no authenticated identity/ownership, no capture completeness, audit binding or DB write. Fixed local trusted environment only; no arbitrary remote target or payload.

## Verification and remaining work

Seven synthetic/mock/local temporary file methods: join, mismatch and lag rejection, private file bounds/mode/symlink, fixed command and subprocess supervision. No actual kernel probe compile or network run in these tests. Exact-head CI pending. Actual bpftrace argument parsing, direct parent, BTF fields, trace ordering, file cleanup and child exit behavior require approved Kali validation. Parent accepts after the child closes; therefore no synchronized snapshot or notification window is established yet. Next: coordinated connect held open through a snapshot with ready listener, then same-Run audit/EVE association and independent evaluation. Do not claim Scenario B completion.
