# v0.8 Detection — coordinated loopback witness diagnostic

2026-12-02 KST / candidate implementation; actual field execution pending.

## Contract

Caller explicitly approves deletion of the owned test tuple, supplies independently observed outside scope, and creates disposable loopback-only network namespace with tracking enabled beforehand. Require same boot/clock, distinct network namespace, only lo, empty baseline. No namespace creation, firewall rule, sysctl or privilege change in the module. This is not general authorization proof. Fixed parent listener, fixed traced child; no payload or remote traffic.

Start bounded 25s notification listener before tracer; internal events signal verified bind and receipt of a NEW envelope, not decoded tuple ownership. Child independently observes U1 connect, publishes private ready marker, waits for parent release, then closes and writes full frame. Parent accepts, waits for NEW, snapshots once, requires one direct TCP entry, releases child, validates P1/S1/U1 raw bytes and closes accepted socket. Only then delete exact original loopback TCP tuple with fixed conntrack command inside approved scope. Explicit delete is not natural expiry. Final full notification replay and witness diagnostic check same original/reply/zone/tuple, pair and clocks. Check snapshot after both CONNECT records and before both CLOSE records. Outer observation window covers listener and tracer; work deadline 20s, total target 28s, bounded worker/cleanup may overrun on error. No arbitrary data selection, retries, review or persistence. Preserve raw objects privately; normal temporary directory cleanup, abrupt kill can leave files.

## Validation

Seven coordinator synthetic/mock/private-file tests plus one listener signal test. No live bpftrace or live Conntrack in new tests; CI and actual isolated execution pending. Existing standalone public APIs preserved. Prior actual P1 and mixed snapshot smokes and corrected Lifecycle unit tests do not validate this coordinator. NEW signal is an envelope only; final replay must verify corresponding pair. A result is diagnostic only, not causal ownership, NAT validity, losslessness, audit/EVE association, or full Scenario B.

Next: real Kali field gates in recorded order, then actual Scenario B independent evaluation and approved integration. Do not force a verified label when any gate blocks.
