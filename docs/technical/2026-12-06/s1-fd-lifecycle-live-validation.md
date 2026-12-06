# S1 FD Lifecycle Live Validation

- Date: 2026-12-06
- Component: Detection / Correlation
- Baseline commit: 7098088dc556b68d80bd06d816d8033347501e18
- Validated source commit: 1cd15d58df775fe89b0c4fab2c85db263fea90cf
- Status: Scoped live validation passed

## 1. Observed defect

The original S1 producer tracked an unrelated AF_UNIX socket
as the first socket of the fixed IPv4 TCP workload.

The tracked FD remained registered after the unrelated socket
was closed. Subsequent FD reuse caused invalid phase transitions.

The original decoder correctly rejected the transport.

Observed rejection counts:

- SOCKET return or phase: 2
- CLOSE return, FD or phase: 24
- Total: 26

## 2. Applied corrections

- Restrict socket entry observations to the fixed child process.
- Require AF_INET and explicit IPPROTO_TCP.
- Allow SOCK_STREAM and SOCK_STREAM with SOCK_CLOEXEC.
- Guard getsockopt optval and optlen pointers.
- Preserve the original decoder and rejection policy.

## 3. Validation results

| Metric | Before | After |
| --- | ---: | ---: |
| P1 records | 1 | 1 |
| S1 records | 9 | 9 |
| REJECT records | 26 | 0 |
| Nonempty records | 36 | 10 |
| Transport bytes | Not recorded | 1187 |
| Final status | BLOCKED | PASS |

The committed probe compiled without diagnostics.
All nine targeted offline regression tests passed.

The original decoder accepted the committed live transport.
FD reuse was observed.

## 4. Execution provenance

Environment: Kali Linux with a patched bpftrace 0.27.1 build.

Binary SHA-256:

    4c88c5ec6f43ff868e495c7e3f4bd7c604e5cf3e65547e05ef92d20307411cdf

Probe SHA-256:

    dc3adbbe80f18ba630abc80f3fec189630758b794cade768d2fe10157df59644

Committed live transport SHA-256:

    40e1ba157e280b331ecab044a2a95ba8da334c524327eb956e8ba7897efa1a92

- Runtime probe modification: False
- Runtime decoder modification: False
- Worktree clean: True

The execution command was adapted to use the verified patched
binary and a temporary fixed Python child script.

## 5. Verification boundaries

This result establishes successful scoped S1 FD lifecycle replay.

It does not establish:

- Capture completeness
- Independently verified child identity
- Independently verified socket ownership
- Coordinated witness validation
- Scenario B verification
- Database persistence

The expected process scope was obtained from the execution
environment rather than independently attested.

No external network target or database write was involved.

## 6. Next steps

1. Validate the S1 TCP Connect producer.
2. Compare independent same-child observations.
3. Validate coordinated process, socket and network witnesses.
4. Complete regression and integration verification.
