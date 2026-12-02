# v0.8 Detection — fixed S1 TCP connect producer candidate

2026-12-02 KST / offline implementation candidate; actual compile/attach and field smoke pending.

## Contract

One supervisor-owned ephemeral IPv4 loopback listener, fixed bpftrace binary and isolated fixed Python child with one blocking socket, SO_COOKIE, synchronous connect and close. No caller-supplied external target, arbitrary PID, payload transfer, implicit elevation, DB or persistence. Tracer and child run with caller privileges. Caller independently approves trusted local isolated environment; little-endian Linux, initial PID/user namespaces and zero time offsets. No general collector claim.

P1 EXEC plus S1 SOCKET/COOKIE/CLOSE. K1 observes typed tcp_v4_connect fexit separately: kernel return, child PID/TID, pending syscall FD, struct sock skc_cookie, family/protocol, source/destination address and port (source skc_num host order, destination bswap). X1 records syscall exit identity, FD and return. The parser requires exact ordered six-line transport, both returns zero, K1 timestamp strictly between prior COOKIE and X1, matching PID/TID/FD, then reconstructs the canonical S1 CONNECT from these observed fields only. Existing replay requires previously bound SO_COOKIE equal to the kernel struct cookie and matching child P1 identity; no synthetic user stream. Independent parent accept tuple must match. Parent accepts after tracer exits. Kernel return at tcp_v4_connect is not by itself blocking syscall success. No arbitrary stripping or partial output; stderr and bounds remain strict. Full private transport hash retained; replay raw represents derived canonical S1 rows, not original tracer stdout. No requester authentication or capture completeness/ownership assertion.

## Validation

Five synthetic/mock methods for fixed source, join, raw transport/trailer, bad identity/return/cookie/order/tuple, fixed invocation and cleanup. No bpftrace compilation or network in those tests. Exact-head CI and live execution pending. Actual tracepoint fields, fexit args.sk/BTF availability, sk_protocol/skc_cookie read, signedness/cast warnings, native endianness and output ordering must be verified on Kali before integration. No same-child independently transferred U1 yet; no concurrent snapshot, natural expiry, Docker NAT or audit/EVE association.

## References

- https://bpftrace.org/docs/release_027/language
- https://bpftrace.org/docs/release_027/stdlib
- https://github.com/torvalds/linux/blob/master/net/ipv4/tcp_ipv4.c
- https://github.com/torvalds/linux/blob/master/include/net/sock.h

## Signed FD consistency — 2026-12-03 KST

Apply the same signed FD argument conversion as the fixed FD producer after operator-reported actual FD warning. This is preventive for connect and dependent same-child/coordinated probes; no observed connect failure yet. Keep strict diagnostics, cookie and tuple validation. New CI and actual execution pending.
