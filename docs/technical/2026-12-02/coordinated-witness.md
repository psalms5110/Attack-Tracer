# v0.8 Detection — coordinated loopback witness diagnostic

2026-12-02 KST / candidate implementation; actual field execution pending.

## Contract

Caller explicitly approves deletion of the owned test tuple, supplies independently observed outside scope, and creates disposable loopback-only network namespace with tracking enabled beforehand. Require same boot/clock, distinct network namespace, only lo, empty baseline. No namespace creation, firewall rule, sysctl or privilege change in the module. This is not general authorization proof. Fixed parent listener, fixed traced child; no payload or remote traffic.

Start bounded 25s notification listener before tracer; internal events signal verified bind and receipt of a NEW envelope, not decoded tuple ownership. Child independently observes U1 connect, publishes private ready marker, waits for parent release, then closes and writes full frame. Parent accepts, waits for NEW, snapshots once, requires one direct TCP entry, releases child, validates P1/S1/U1 raw bytes and closes accepted socket. Only then delete exact original loopback TCP tuple with fixed conntrack command inside approved scope. Explicit delete is not natural expiry. Final full notification replay and witness diagnostic check same original/reply/zone/tuple, pair and clocks. Check snapshot after both CONNECT records and before both CLOSE records. Outer observation window covers listener and tracer; work deadline 20s, total target 28s, bounded worker/cleanup may overrun on error. No arbitrary data selection, retries, review or persistence. Preserve raw objects privately; normal temporary directory cleanup, abrupt kill can leave files.

## Validation

Seven coordinator synthetic/mock/private-file tests plus one listener signal test. No live bpftrace or live Conntrack in new tests; CI and actual isolated execution pending. Existing standalone public APIs preserved. Prior actual P1 and mixed snapshot smokes and corrected Lifecycle unit tests do not validate this coordinator. NEW signal is an envelope only; final replay must verify corresponding pair. A result is diagnostic only, not causal ownership, NAT validity, losslessness, audit/EVE association, or full Scenario B.

Next: real Kali field gates in recorded order, then actual Scenario B independent evaluation and approved integration. Do not force a verified label when any gate blocks.

## Follow-up — final implementation and verification (2026-12-07 KST)

The coordinator does not infer that a notification belongs to the child solely from its arrival. It establishes the test tuple using the accepted TCP peer and local endpoint, holds the child connection through a snapshot and compares the full independent replay before approving deletion. The final source is [coordinated_witness.py](../../../detection-correlation/detection_engine/coordinated_witness.py).

```text
listener ready
  → child connects and signals ready
  → parent accepts / NEW envelope observed
  → snapshot (exactly one direct TCP entry)
  → release child
  → child closes and publishes U1
  → independent P1/S1/U1 comparison
  → explicit deletion of owned loopback tuple
  → final notification replay and diagnostic comparison
```

The snapshot ordering condition is:

```text
max(t_kernel_connect, t_user_connect)
  <= t_snapshot_start <= t_snapshot_end <= t_release
  <= min(t_kernel_close, t_user_close)
```

These are observed monotonic boundaries inside the bounded test; they do not establish arbitrary kernel event time or an external packet timestamp. The original test is limited to a disposable namespace, same boot/clock as the outside reference, loopback only, empty baseline, tracking enabled and explicit deletion approval.

| Observation | Kali | AWS committed #200 |
| --- | --- | --- |
| Snapshot records | 1 | 1 |
| Notification datagrams / observations | 8 / 8 | 8 / 8 |
| Mapping type | direct | direct |
| Lifecycle pair / tuple match | true | true |
| Blockers | 0 | 0 |
| Explicit deletion exit | 0 | 0 |
| Outside scope unchanged | true | true |

Both are operator-reported limited diagnostics. [Kali](../2026-12-06/s1-tcp-same-child-coordinated-live-validation.md) · [AWS](../2026-12-07/aws-witness-child-launch-validation.md). Explicit deletion does not establish natural expiry; a direct loopback tuple does not validate SNAT/DNAT or the actual container path. No database write or full Scenario B verification.
