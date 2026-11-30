# v0.7 — Conntrack transport foundation

2026-12-01 KST / Detection / Correlation / implementation candidate

## Baseline

PR #184 decoder head 47c4ca48992fc3be9789f30fdf7223418ad5843c:
[Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46456423298),
[Disposable Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46456423450),
[PostgreSQL/FastAPI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46456423408) all
completed successfully. No separate Quality run was returned for that head.
These results do not verify this new change.

## Scope

- A caller-owned, fresh bound unicast AF_NETLINK/SOCK_RAW/NETLINK_NETFILTER
  socket in an approved namespace is required. The module sends only a
  single IPv4 CT_GET dump request; it never creates a socket on import.
- Validate datagram and aligned message framing, kernel sender, response
  sequence and destination port ID, multipart flags, interruption, overrun,
  truncation, and successful NLMSG_DONE. No ACK is requested.
- This narrow contract accepts a four-byte zero completion status only.
  Extended completion payloads and unexpected acknowledgments are rejected,
  not silently ignored. Host compatibility needs an actual bounded check.
- Default deadline 5 s (maximum 10 s), 4096 records, 8 MiB total datagrams,
  8192 datagrams, 64 KiB per receive. Any error rejects the whole result;
  do not reuse the socket or automatically retry.
- Return immutable raw payloads only after success. Empty dump is valid.
  Preserve non-TCP data at the transport layer: the IPv4/TCP decoder is a
  separate strict projection. No raw output or persistence is added.
- The socket type, protocol and address checks do not independently prove
  namespace identity or freshness; the caller must enforce these.
- Clean completion is not an atomic snapshot, proof of capture completeness,
  NAT validity interval, process identity or independent witness authenticity.
  No change to existing correlation or storage paths.

## Verification

Fake-socket tests exercise request construction, multipart response and
decoder integration, empty completion, wrong identities, truncation, loss,
interruption, malformed responses, limits, deadline and missing completion.
The live AWS reader has not been exercised. No AWS settings or shared DB
changes are made. No privileged CI or socket creation in these tests.

## AWS module smoke — 2026-12-01 KST

Operator provided complete aggregate stdout for exact modules from head
`76c5cf13419bae95c938cb946917e2c8b5ba95c0`. Their Git blob checks both passed
(transport `a5cf8ed84048928c3089675c0d5cd890871ce97d`, decoder
`ce39890151e5dcebf2c72a7cf1f181b16a91a739`). Separate network namespace and
loopback-only interface checks both passed.

| Test | Observed output | Result |
| --- | --- | --- |
| Empty IPv4 dump | Empty dump accepted: True | Passed |
| Direct TCP | 1 decoded record; all 10 comparison checks True | Passed |
| Isolated SNAT TCP | 2 decoded records; all 10 comparison checks True | Passed |
| Zone | Zone explicitly present: False in both connection trials | Absent; preserved as None |
| Final | Module integrity, empty/direct/SNAT validation and Validation passed: True | Passed |

For both TCP trials, bidirectional payload, transport completion, unique original
tuple, original/translated tuple, mapping type, source address, unchanged
destination and reply direction all passed. The second dump includes two
records; the test matches the unique current original tuple rather than
assuming all records belong to the second connection.

Exact transport head CI:
[Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46458495674),
[Disposable Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46458495737),
[PostgreSQL/FastAPI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46458495925)
all completed/success. No separate Quality run returned.

Scope: supplied output verifies the actual module compatibility and bounded
loopback direct/SNAT snapshots. The assistant did not execute the host test
independently. No raw tuples or identifiers are published. Zone absence is
not evidence of zone 0. Actual Docker/host NAT, live event loss/lifetime,
non-TCP projection, operation-time binding and audit/EVE evidence remain
unverified. Existing services and host firewall were not requested to change;
independent post-test cleanup/state checks were not supplied. Transferred two
module files remain in the dedicated AWS directory for later verification.

## Next gates

Run the exact new CI, then an approved isolated namespace probe using a fresh
socket and a known single TCP connection. Confirm actual reply header,
completion framing and decoder compatibility before adding live acquisition.
Bind boot/namespace/clock independently and retain private raw references.
Do not manufacture NAT lifetime, audit serial mapping or review.

## References

- [Kernel Netlink userspace API](https://docs.kernel.org/userspace-api/netlink/intro.html)
- [Conntrack Netlink specification](https://docs.kernel.org/netlink/specs/conntrack.html)
- [Decoder foundation](conntrack-decoder-foundation.md)
