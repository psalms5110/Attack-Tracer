# v0.7 Detection Phase 14 — bundled offline witness foundations

2026-12-02 KST / implemented candidate / synthetic CI and actual Lab pending.

## Baseline and scope

Producer head e6e72c1704b1bb9db661b5e947da0e4c7d069a9d passed [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46685190087), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46685190219), and [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46685190119). The user requested larger development batches due to the remaining schedule. This batch groups Phase 14A-3, 14B-1/2/3 and the offline foundation of 14C; it does not mark the full collectors implemented or the actual field gates passed.

## 14A-3: independent child reference

`child_reference.py` encodes a bounded versioned binary reference from the existing self-only reader. Domain prefix, canonical ASCII boot UUID, four namespace device/inode pairs, PID/PPID/EUID/start_ticks/tick rate and two three-field clock samples (19 network-order uint64 fields). Exact size, scope, canonical re-encoding, numeric and clock brackets are checked. The independent child must read and transfer these bytes itself through a trusted private channel; the tracer must not construct them from kernel P1 records. Exact bytes/hash are retained, then compared against the existing P1 decoder. No live orchestration or authenticated transport is added. An operator self reference is not a child reference.

## 14B: narrow socket identity, FD and tuple replay

`socket_identity_replay.py` accepts a bounded raw ASCII LF-terminated completed-operation export (64 KiB, 128 rows, 512 bytes per row). New proposed S1 (kernel) and U1 (user) protocols, tab separated:

```text
S1 OP mono pid tid ppid euid pidns userns netns timens start_boottime_ns [args]
U1 OP mono pid tid ppid euid pidns userns netns timens start_ticks [args]
```

The kernel source must independently observe operation-time task fields and start_boottime; the user source must independently read its own start_ticks rather than copy kernel start_boottime. Scope boot/device/namespace provenance and loss accounting must be independently established. Source labels are not proof of independence. Bind both to the same original P1 exec capture; re-decode original P1 and compare exact content. Only strictly increasing observations in its receiver window, single leader, stable task identity and initially empty tracked socket state (explicit external assertion) are supported. No assertion that inherited descriptors are absent beyond the supplied capture contract.

| OP | Args | Supported semantics |
|---|---|---|
| SOCKET | fd family type protocol | successful explicit IPv4 TCP creation; kernel may include SOCK_CLOEXEC, no nonblock |
| COOKIE | fd cookie result | successful SO_COOKIE result 0, positive cookie |
| DUP | fd newfd | successful F_DUPFD_CLOEXEC only, no overwrite |
| CLOSE | fd result | successful close result 0 |
| CONNECT (S1) | fd cookie syscall_ret kernel_ret family protocol src_ip src_port dst_ip dst_port | synchronous successful IPv4 TCP, both returns 0, pre-bound nonzero cookie |
| CONNECT (U1) | fd cookie result family protocol src_ip src_port dst_ip dst_port | independently observed user success and tuple, no fabricated kernel return |

The source must preserve actual operation membership and separately report failures, unsupported operations and loss; this decoder rejects unsupported input, it cannot prove the source did not omit data. No generic fork, exec chains, inherited/shared FD tables, dup2/dup3 overwrite, close_range, failed/nonblocking connect or unseeded zero cookie. No live trace producer for these S1 records yet. Keep raw bytes/hash private.

Track generations independently of numeric FD; a dup shares the original cookie, close releases a descriptor and the final close retires the cookie. Reused numeric FD must be a new generation; retired cookie reuse, active competing cookie, unknown FD, duplicate overwrite, repeated connect, unknown cookie or failed operations reject. A final open descriptor is reported, not assumed closed. Tuple comparison only uses independently supplied canonical IPv4 addresses and positive ports, no extrapolated local endpoint.

## 14B independent user FD smoke helper

`self_socket_reference.py` performs the fixed unconnected S/Q/D/Q/C/S/Q/C/C
sequence in the calling authorized child. It reads its own reference first,
opens an explicit IPv4 TCP socket, queries SO_COOKIE, duplicates only its own
FD via F_DUPFD_CLOEXEC, queries the duplicate, closes the first, opens a new
socket, checks the new cookie and closes both remaining descriptors. It records
actual U1 observations, not S1 records. Numeric FD reuse is reported, not
forced. No connect, packet I/O, arbitrary FD, listener, tracing, persistence
or privilege changes. Requires an outer supervised bounded child invocation
and stable single-thread process; no standalone live supervisor is added.
The pre/post self state check does not prove continuous identity. No live
execution here. The independent connect U1 producer remains pending.

## 14C offline diagnostic join

`witness_diagnostic.py` replays both raw socket streams, checks distinct source types, re-decodes the independent child reference and mixed snapshot, verifies snapshot payload digest, replays raw notification datagrams, and compares exact scope and bounded observation window. Require identical ordered semantic operations, independent user observations following kernel observations within a provisional 100ms lag, reference read before tracked socket work, one synchronous connect, no open tracked FDs. Compare child-reference and snapshot clock brackets. Match one original directional tuple, including competitors from reply direction. Only direct/source NAT supported. Require one consistent NEW/DESTROY pair plus all matching UPDATE observations, same original/reply/zone/mapping, receiver observation brackets enclosing the snapshot. Block missing, duplicate, conflicting, late or unsupported evidence. A matching snapshot and pair does NOT establish actual NAT validity, operation-time ownership, absolute clock accuracy, or absence of loss. Snapshot is non-atomic, receiver timestamps are not event times, and the same-scope condition intentionally excludes cross-namespace Docker NAT. All authority, serial/flow/review/persistence flags stay false. Existing mapping/API/DB code is unchanged.

## Verification / handoff

Added 20 synthetic/mock test methods across two suites covering private reference transport, raw hash, scope/ticks/clock, independent source distinction, FD reuse and duplication, cookie competition, synchronous tuple, loss/timing, raw revalidation, direct/SNAT joins, competing/missing records, mismatch and no authority. No actual tracer or network activity is executed in the new suite. Exact-head CI pending.

Actual field gates still required: separately approved bounded P1 producer with independently coordinated child reference, real S1 producer and user U1 workload, simultaneous listener/snapshot collection, actual kernel ID/flags/byte-order/namespace/clock/loss/cleanup verification, same-Run audit and EVE original evidence and independently reviewed associations. Previously reported isolated FD/cookie and tuple smoke (development log 3.28–3.37) is not execution of these modules. Keep full field gates pending. No evidence row, NAT interval or actual result may be invented to meet the submission date.

Next prioritize the bounded real producer/harness and a single coordinated field run when access is restored. In parallel retain the existing synthetic Local Demo and documented partial real verification as an honest fallback if a full Run cannot be validated before submission.
