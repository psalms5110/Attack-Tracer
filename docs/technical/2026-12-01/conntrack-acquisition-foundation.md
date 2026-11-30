# v0.7 — Conntrack acquisition foundation

2026-12-01 KST / Detection / Correlation / implementation candidate

## Baseline

Exact head `db1585dcbf531711f639736dcaa43ac8f196111f`:
[Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46460842128),
[Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46460842106),
[PostgreSQL/FastAPI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46460842091)
completed successfully. The preceding transport/decoder blobs were unchanged
from the successful isolated AWS smoke. No separate Quality run was returned.

## Implementation

- Explicit expected boot UUID and current thread network/time namespace
  device + inode identities. Check before acquisition, at socket creation,
  and after the read; no setns, automatic scope selection or privilege change.
  Expected scope is supplied by the authorized caller, not an authorization
  token. Caller must prevent namespace switching during the call.
- One fresh bound NETLINK_NETFILTER socket with the previously validated
  bounded CT_GET transport and strict decoder. Close on every path, no retries.
- Realtime nanoseconds bracketed by monotonic nanoseconds before and after
  acquisition. Reject samples wider than 10 ms, reversed time/order or
  combined offset envelope wider than 100 ms. These are conservative local
  consistency gates, not measured absolute accuracy or cross-sensor alignment.
- Immutable private raw payloads and decoded records; ordered length-prefixed
  payload SHA-256 with domain prefix. This covers CT_NEW payload bytes only,
  not wire headers, provenance, or full capture authenticity.
- Strict TCP-only projection for this first increment. Any non-TCP or invalid
  payload fails the entire acquisition; empty dumps accepted, duplicate
  records retained and missing zone remains None. Mixed protocol acquisition
  must be designed explicitly before deployment.
- No output, storage, audit serial assignment, NAT validity inference, or
  database/review writes. No existing mapping decisions are changed.

## Verification

Mocked acquisition tests cover scope mismatch at three boundaries, transport
failure/close, success and empty/duplicate records, digest order, invalid or
non-TCP rejection, local clock envelopes and discontinuity. No privileged
socket or AWS test is executed by the test suite. New CI and actual isolated
namespace module execution remain pending.

## AWS acquisition smoke — 2026-12-01 KST

Operator supplied complete aggregate stdout for exact head
`3bef1446f4cd995778dfd3a074acbaac7d36e77d`. All five Git blob integrity
checks (__init__, rules, transport, decoder, acquisition), separate network
namespace and loopback-only interface checks passed.

| Trial | Decoded records | Maximum clock sample width (ms) | Clock offset spread (ms) | Result |
| --- | ---: | ---: | ---: | --- |
| Empty snapshot | 0 | 0.001156 | 0.001156 | Passed |
| Direct TCP | 1 | 0.000540 | 0.000540 | Passed |
| SNAT TCP | 2 | 0.000647 | 0.000647 | Passed |

All three acquisitions passed boot identity, network/time namespace,
scope stability, independently bracketed monotonic ordering, realtime order,
sample width, offset spread, payload count and independent SHA-256 comparison.
Both TCP trials also passed bidirectional payload, unique original tuple,
original/translated tuple, mapping type and source address checks.
Incorrect scope was rejected; UDP payload exchange succeeded and unsupported
UDP acquisition was rejected as designed. Final module integrity and all six
reported validation flags including overall Validation passed were True.

Exact acquisition head CI: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46462346128),
[Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46462346202),
[PostgreSQL/FastAPI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46462346660)
completed/success. No separate Quality run was returned.

These are operator-provided aggregate results, not an independently executed
assistant host test. The clock measurements describe three local acquisition
brackets; they are not absolute accuracy, measured cross-sensor alignment,
or a NAT lifetime. Hash equality covers the defined framed CT_NEW payloads,
not original wire headers or authenticity. The reported UDP rejection is
the existing strict policy, not mixed-protocol support. No private identities,
raw tuples or payload digests are published. Host post-test cleanup/state
was not separately reported. Five transferred modules remain in the dedicated
AWS directory per the test procedure; no changes to existing host rules,
Docker, Suricata or DB were requested.

## Next gates

The exact-head CI and isolated acquisition smoke above are complete.
Next, design explicit mixed protocol projection and event lifetime/loss tracking.
Integrate operation-time process/socket observations and private evidence
references only after independent same-Run review and sensor coverage checks.

## References

- [Transport foundation and actual AWS smoke](conntrack-transport-foundation.md)
- [Decoder foundation](conntrack-decoder-foundation.md)
- [Python time](https://docs.python.org/3/library/time.html)
- [Linux time namespaces](https://www.man7.org/linux/man-pages/man7/time_namespaces.7.html)
