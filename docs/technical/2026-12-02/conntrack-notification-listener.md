# v0.7 Detection Phase 13B — bounded notification listener

2026-12-02 KST / implementation candidate / mocked tests and live AWS pending.

## Baseline

Exact Phase 13A head `1aa0dafe9f70f9b72042f38b7c1e601e0f0e31df` passed
[Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46672894744),
[Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46672894745) and
[PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46672895206).
Phase 12 mixed live smoke is still pending. Prior direct/SNAT snapshot smoke
does not establish event capture or lifecycle. No existing replay, snapshot,
mapping, review, API or persistence contract is changed.

## Listener contract

`capture_ipv4_notifications(expected_scope=..., duration_ns=...)` is an
explicit synchronous opt-in API. The caller independently approves scope,
keeps the current thread in that scope, and arranges any concurrent workload.
It owns one fresh NETLINK_NETFILTER raw socket, checks scope before creation,
after creation, after bind, at shutdown and after close. It sets and verifies
NETLINK_PKTINFO=1, NETLINK_NO_ENOBUFS=0 and requests a socket-local receive
buffer of 256 KiB; records the actual reported buffer size. It binds all three
groups (bitmask 7), verifies the local address and closes on every exit.
No privilege change, setns, sysctl change, network packet generation,
CT_GET, snapshot seeding, worker callback, retry, logging or DB writes.
A multicast subscription itself may affect kernel event-generation behavior;
it is not a read-only preflight and must be separately authorized.

The receiver window starts at the end of the initial clock sample immediately
before bind, so includes setup. The separately returned post-bind ready
observation is not the exact subscription timestamp. The requested duration
is positive and at most 30 seconds. Every receive uses the remaining absolute
monotonic deadline. A timeout is accepted only at/after deadline and within
100 ms overshoot; a packet received at/after deadline, a processing overrun,
clock reversal or early timeout fails the whole capture. Final clock bracket
uses the existing 10 ms sample width and 100 ms offset spread policies.
These are local receiver times, not event occurrence times or sensor alignment.
The receive window is bounded, not a hard real-time bound on setup or decoding.

The only accepted ancillary message is one native-u32 NETLINK_PKTINFO group
(1/2/3). It must match the kernel sender address (port 0, corresponding group
bitmask). Nonzero receive flags, missing/duplicate/unknown ancillary data,
oversized/empty datagrams, limits (8 MiB / 8192 datagrams) and any socket
error fail closed. ENOBUFS from recvmsg or pending SO_ERROR is explicitly
rejected. The replay then checks all headers and payloads, 4096-observation
limit, scope, ordering, protocol and competition. A non-IPv4 notification
or unsupported shape rejects the entire result rather than disappearing.
The subscription is not an IPv4 filter. No partial result is returned.

After socket close, raw datagrams are passed to existing Phase 13A replay.
The result includes scope, window, raw data and group/time/datagram digest
inside replay, clock brackets, post-bind readiness observation, timeout
observation and actual receive buffer. No reported receive error is represented
as loss_state="none_reported", never "lossless". It does not prove kernel event
generation, absence of silent loss, absence of pending events at close, exact
startup/shutdown boundary or capture completeness. No NAT validity interval,
operation-time ownership, independent review or persistence is emitted.
The capture and its raw metadata are private.

## Tests and next gates

13 mock-based tests cover empty/success, NEW/UPDATE/DESTROY, setup and scope
guards, options and bind, ENOBUFS/I/O and pending loss, ancillary/sender/flags,
deadline and limits, replay rejection and final clock. These tests open no
real kernel sockets. Exact-head CI remains separate.

Phase 13C requires an explicitly approved disposable network namespace,
independent host-vs-test scope confirmation, real mixed TCP/UDP snapshot smoke,
listener readiness/workload coordination and real header/ID/group/flag
observations. Verify event-generation configuration, permissions, bounded
NEW/UPDATE/DESTROY evidence against independent benign test actions, loss and
startup/dump races, tuple reuse, post-test cleanup and limitations. No change to
shared AWS sensors, firewall or sysctl is authorized by this implementation.
A complete observed pair still does not establish a verified NAT lifetime.
Kali is unavailable; actual AWS tests remain pending.

## References

- [Linux Netlink UAPI](https://github.com/torvalds/linux/blob/master/include/uapi/linux/netlink.h)
- [Linux af_netlink recvmsg implementation (source reference)](https://code.googlesource.com/linux/torvalds/linux/+/fdce8bd38037a4a2b2961ca4abffaab195690b30/net/netlink/af_netlink.c)
- [netlink(7)](https://man7.org/linux/man-pages/man7/netlink.7.html)
- [Phase 13A replay](../2026-12-01/conntrack-lifecycle-replay.md)
- [Phase 12 projection](../2026-12-01/conntrack-mixed-projection.md)

## Kali notification header compatibility — 2026-12-02 KST

Operator-reported actual diagnostic in an isolated namespace with local ct rule and explicit deletion: delete exit 0; seven datagrams, NEW 1 (0x100/0x600), UPDATE 5 (0x100/0), DESTROY 1 (0x102/0). All observed sender ports and sequences zero; only DESTROY header port nonzero. Strict replay rejected the header. The decoder now permits a nonzero unsigned header port only for DESTROY; kernel sender, multicast group, flags, sequence, bounded raw datagrams and identity pairing checks remain unchanged. Header port is not authenticated requester identity. Regression includes seven synthetic observations and rejection of wrong sender, sequence, flags, kind or ID; NEW/UPDATE nonzero port still rejected. Actual rerun and exact-head CI pending. No natural expiry, losslessness, or NAT validity claim.

## Corrected live replay — 2026-12-03 KST

Operator-reported actual Kali rerun at d22f0c8: namespace_isolated, listener_ready_before_workload, tcp_transfer_success and scope_stable true; snapshot_tuple_matches 1; delete_exit_code 0; datagram_count/observation_count 7/7; matched NEW/UPDATE/DESTROY 1/5/1; matched_lifecycle_pairs 1; loss_state none_reported. Both capture_completeness_verified and nat_validity_verified false. Limited direct TCP explicit-deletion smoke passed; no raw data independently inspected, no natural expiry or NAT lifetime established. Next U1/S1 live gates on reviewed 4002a44 head. See progress section 3.65.
