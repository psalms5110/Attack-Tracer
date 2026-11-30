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
