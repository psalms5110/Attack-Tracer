# S1 TCP Connect, Same-child and Coordinated Witness

Kali Live Validation — 2026-12-06 KST

## 1. Scope and provenance

Operator-reported validation of fixed benign IPv4 loopback
workloads. This is a restricted technical checkpoint, not
an independent field review or Scenario B approval.

Source commit:
4f71b93bae5f491fcb2f06f80010d2e907f46210

FD lifecycle source:
1cd15d58df775fe89b0c4fab2c85db263fea90cf

A separately patched bpftrace 0.27.1 binary and private
fixed-child script invocation were used.

Binary SHA256:
4c88c5ec6f43ff868e495c7e3f4bd7c604e5cf3e65547e05ef92d20307411cdf

TCP Connect Probe SHA256:
aee2262a073fb33dd71edeabfd9315a6d745bd5b9ebf6598143739e11b637511

The committed probes and decoders were not modified
at runtime during committed live validation.

## 2. TCP Connect correction

- IPv4 TCP socket scope restriction.
- Nested non-null Socket Cookie pointer guards.
- Connect entry restricted to the tracked descriptor.

Existing strict stderr rejection, decoder,
kernel/syscall join and replay validation were preserved.

### Committed live validation

| Check | Result |
| --- | --- |
| Guarded compile | Exit 0, empty stderr |
| P1 EXEC | 1 |
| S1 records | 3 |
| K1 TCP4 | 1 |
| X1 CONNECT | 1 |
| REJECT | 0 |
| Socket operations | 4 |
| Connect index | 2 |
| Peer tuple match | True |
| Transport bytes | 677 |
| Runtime probe patch | False |
| Runtime decoder patch | False |
| Final status | PASS |

Transport SHA256:
a9588146209d3d13737ca90ee372a28f41cb1ba6975ea6946433a949c18106af

Socket regression: 25/25 passed in 0.031 seconds.

## 3. Independent Same-child validation

| Check | Result |
| --- | --- |
| Offline regression | 7/7 PASS |
| Guarded compile | Exit 0, empty stderr |
| Process reference match | True |
| Socket operations match | True |
| Peer tuple match | True |
| Operation count | 4 |
| Maximum reference lag | 14556 ns |
| Kernel transport bytes | 681 |
| Independent user frame bytes | 733 |
| Final status | PASS |

Kernel transport SHA256:
5e481a5cc4db987c80882008165d05b06ea480e39995fc5f00584b2cc104e586

Independent user frame SHA256:
27699b4323629e66819879450aa3f35d5b7249596a986ff72fdfb49d50a297aa

The diagnostic display labeled KERNEL_RECORDS reported
87 whitespace-separated fields, not 87 records.
The unchanged decoder required six transport records.

The observed reference lag is not proof of exact
operation time or a general performance guarantee.

## 4. Coordinated Witness validation

Performed inside a disposable loopback-only network
namespace with namespace-local tracking enabled.

| Check | Result |
| --- | --- |
| Offline regression | 7/7 PASS |
| Distinct network namespace | True |
| Same boot and clock namespace | True |
| Empty Conntrack baseline | True |
| Guarded compile | Exit 0, empty stderr |
| Connection held through snapshot | True |
| Process reference match | True |
| Socket operations match | True |
| Snapshot tuple match | True |
| Notification pair match | True |
| Snapshot records | 1 |
| Notification datagrams | 8 |
| Notification observations | 8 |
| Matched lifecycle pairs | 1 |
| Mapping type | direct |
| Blockers | None |
| Explicit test tuple deletion | Exit 0 |
| Isolated process exit | Success |
| Outside scope unchanged | True |
| Worktree clean | True |
| Final status | PASS |

Only the owned test tuple was explicitly deleted.
Natural expiry was not tested.

The NEW/UPDATE/DESTROY breakdown of the eight
observations was not included in the supplied output.

## 5. Full Detection regression

Source: 4f71b93bae5f491fcb2f06f80010d2e907f46210

| Check | Result |
| --- | --- |
| Tests executed | 777 |
| Failures | 0 |
| Errors | 0 |
| Skipped | 0 |
| Execution time | 11.418 seconds |
| Worktree | Clean |
| Full regression | PASS |

Local test log:
capstone-detection-regression.JFT9Gq

The local regression result is separate from GitHub CI.

## 6. Verification limitations

The following remain unverified:

- Capture completeness and losslessness.
- General socket ownership and operation-time attribution.
- Audit serial binding and external sensor association.
- NAT validity and natural Conntrack expiry.
- Stock system bpftrace and default CLI execution path.
- Actual Scenario B and independent Ground Truth.
- Actual database persistence and UI handoff.

Raw private transport was not independently inspected
during documentation preparation.

Reported digests and aggregate results were supplied
by the operator.

## 7. Conclusion and next steps

All nine tracked local Witness smoke gates passed
within their restricted diagnostic scope.

Full Detection regression passed with 777 tests.

The source and evidence documentation require remote
integration and exact-head CI before team approval.

Actual field execution, independent evaluation and
database authorization remain separate gates.
