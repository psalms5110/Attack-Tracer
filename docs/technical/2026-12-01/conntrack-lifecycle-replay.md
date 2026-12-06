# v0.7 Detection Phase 13A — offline conntrack notification replay

2026-12-01 KST / offline foundation only / live subscription and AWS pending.

## Baseline

Phase 12 exact head `edaa098f2e77e276c33b412bf5caf5817db6e3cd` passed Detection
[46670419354](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46670419354),
Demo [46670419372](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46670419372)
and PostgreSQL/API [46670419384](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46670419384).
Mixed TCP/UDP live validation remains pending. The existing snapshot APIs and
mapping/review/persistence contracts are not changed.

## Design and boundaries

Linux ctnetlink broadcasts distinguish NEW, UPDATE and DESTROY groups.
NEW and UPDATE share CT_NEW; DESTROY uses CT_DELETE. NEW broadcast flags
use CREATE|EXCL in the narrow supported subset. The group is a supplied
NETLINK_PKTINFO group number (not a sockaddr bitmask). Sequence zero is
not a loss counter. CTA_ID is a 32-bit value, not a globally unique socket
cookie. The exact AWS kernel behavior has not been measured.

Replay requires a caller-supplied immutable tuple of EventDatagram objects,
expected scope, monotonic receiver window (up to 60 seconds), and explicit
loss_state="none_reported". Unknown/reported loss rejects the whole replay.
It does not establish absence of loss. Only the narrow unsolicited kernel
IPv4 notification envelope is accepted: group/type/flags agreement, zero
header seq/port and sender port, zero receive flags, bounded message framing.
Any unsupported family, control message, malformed known field, identity
conflict or limit exceedance rejects the entire result. No resynchronization
or retry. Other IPv4 protocols are classified and excluded from TCP pairing;
their semantics are not verified. All datagrams and ordered observation
indices are retained privately; the digest binds window, group, receive
time and original datagram bytes, not scope authenticity.

NEW opens a diagnostic generation; UPDATE and DESTROY must match ID,
original/reply tuples and optional zone. A missing zone stays None.
Overlapping directional tuples are conservatively rejected even across zones.
An unknown UPDATE or DESTROY is left-censored, not a generated NEW.
A matched NEW/DESTROY yields only observation indices; an unclosed NEW
remains open. Tuple reuse with different ID after DESTROY is permitted;
reuse of a retired TCP ID within the same window, duplicate NEW, ambiguous
tuples and late events reject the replay. No snapshot seeding or cross-window
pairing. No kernel creation/destruction timestamps or NAT validity interval
are emitted. Monotonic receive order does not prove actual event order.
Both capture_completeness_verified and nat_validity_verified remain False.

## Verification and next gates

Ten synthetic tests cover matched events, empty/left-censored, open/reuse,
competition/duplicates/late delivery, identity/zone mismatch, mixed protocol
and multi-message indexing, malformed headers/ID, loss/scope/order/flags,
bounds and digest stability. Exact-head CI pending. No actual kernel socket
is opened by the new module or tests.

Phase 13B: design separately approved bounded listener using NETLINK_PKTINFO,
ENOBUFS detection without NETLINK_NO_ENOBUFS, receive truncation/overrun guards,
scope/clock checks, explicit startup/shutdown and capture-loss accounting.
Live AWS tests must establish supported header/attribute shapes, separate
namespace and independently observed NEW/UPDATE/DESTROY, tuple reuse,
competition, startup/dump races and cleanup. No claim of complete event
capture, operation-time ownership or lifetime without independent evidence.

References:
- https://codebrowser.dev/linux/linux/include/uapi/linux/netfilter/nfnetlink.h.html
- https://codebrowser.dev/linux/linux/include/uapi/linux/netfilter/nfnetlink_conntrack.h.html
- https://github.com/torvalds/linux/blob/master/net/netfilter/nf_conntrack_netlink.c
- https://man7.org/linux/man-pages/man7/netlink.7.html
