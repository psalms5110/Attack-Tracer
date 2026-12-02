# v0.7 Detection Phase 12 — Mixed protocol projection

2026-12-01 KST / implementation candidate / AWS revalidation pending.

## Baseline

Shared head `1c32c6b2168b53800d6b1f93e941e98611a89014` passed all four CI
workflows. Detection head `078e2a6df137df7b4b92bc4d7b9e3d835fde1236`
passed three. Merge `2ef857b55b02571eca793044f896a22470f1be9e` preserved the 10 role changes and incorporated
33 independent shared changes without path conflicts; exact merged tree verified.
Merged-head CI was in progress at design time; see PR #184 for the latest status.

The strict acquisition module previously passed isolated direct/SNAT/empty,
scope/clock/digest and UDP rejection checks. That is not mixed-mode validation.

## Contract

- Preserve `acquire_ipv4_tcp_snapshot` and its strict all-or-error semantics.
  Add opt-in `acquire_ipv4_mixed_snapshot` and a pure offline
  `project_ipv4_tcp_payloads` function. Both acquisition APIs reuse the same
  scope checks, socket closure, transport, clock envelope and digest framing.
- Common IPv4 structure: bounded nfgenmsg, original/reply tuple, IPv4 address
  widths, matching protocol numbers, status width and optional zone width.
  Directional zones and ambiguous/duplicate known attributes reject the result.
  Protocol zero is rejected as reserved. TCP is decoded using the existing
  strict decoder; UDP uses port-width checks, ICMP uses its identifier/type/code
  widths. Known contradictory TCP/UDP/ICMP attributes are rejected.
- Non-TCP data is excluded from TCP analysis, not asserted to be a valid
  connection or NAT mapping. For other protocols only common fields and
  recognized scalar widths/pairs are checked; unknown attributes and
  unconsumed nested structures are opaque. No comprehensive non-TCP semantic
  validation, per-protocol NAT semantics or authenticity claim.
- All original payloads stay ordered and private in MixedConntrackSnapshot.
  The digest covers every payload, including excluded ones, with the existing
  domain prefix and length framing. TCP payload indices and exclusions use
  zero-based positions; duplicate payloads are retained. payload_count equals
  record_count plus excluded_count. record_count means decoded TCP records,
  not all kernel entries. Empty and non-TCP-only snapshots are valid.
- A failure in checked structure, scope, transport, limits or clock rejects the
  whole result. There is no automatic fallback, persistence, review, mapping
  or claim of table atomicity or lifetime. The offline projection separately
  bounds collection count and payload bytes; live transport retains its
  stricter datagram byte limit. The existing strict API does not silently
  change to mixed mode.

## Verification and next gate

Added synthetic tests for empty/TCP/UDP/mixed input, order/duplicates, ICMP and
generic exclusion, malformed common fields, mismatched directions, bounds,
mixed acquisition digest, strict compatibility, and transport/scope/clock
failures. No privileged or AWS execution by these tests. Exact-head CI must
be confirmed separately. Kali is currently unavailable; actual mixed TCP/UDP
loopback namespace smoke, independent protocol counts and hash/tuple check,
and post-test cleanup verification remain pending. Do not declare Phase 12
complete from synthetic tests alone.

Next: Phase 13 lifecycle/event loss design may proceed offline, but actual
subscription behavior, NAT lifetime and full same-Run witness are unverified.

## References

- [Linux UAPI conntrack attribute definitions](https://github.com/torvalds/linux/blob/master/include/uapi/linux/netfilter/nfnetlink_conntrack.h)
- [Conntrack acquisition foundation](conntrack-acquisition-foundation.md)
- [Detection follow-up Phase 12](../../roles/v07-followup/detection-correlation.md)

## Kali mixed snapshot smoke — 2026-12-02 KST

Operator-reported isolated namespace loopback trial without a ct rule transferred TCP/UDP successfully but returned zero payloads. After adding a namespace-local nftables output ct state rule, a fresh isolated trial returned baseline 0, TCP/UDP transfer success, conntrack CLI counts TCP 1 and UDP 1, module payloads 2, TCP records 1, UDP exclusion 1, expected original TCP tuple exactly once, direct mapping true, digest recomputation true and stable scope true. No collector code changes were needed. The two sequential counts agree in this limited trial, not an atomic table or losslessness proof. Digest recomputed using the same implementation, not an independent algorithm. No UDP tuple mapping, SNAT mixed trial, listener lifecycle, full field run or host cleanup verification claimed. Raw payloads were not shared. The namespace-local rule is part of the test setup, not a production firewall recommendation.
