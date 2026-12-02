# v0.8 Detection — fixed S1 kernel FD lifecycle producer candidate

2026-12-02 KST / offline implementation candidate; actual compile/attach and field smoke pending.

## Scope

Fixed trusted bpftrace binary, fixed /usr/bin/python3 isolated inline child with two unconnected IPv4 TCP sockets, SO_COOKIE, F_DUPFD_CLOEXEC and close. No arbitrary PID/command, connect, payload, privilege escalation or persistence. Tracer and child run at caller's existing privileges. Only separately approved local isolated Lab use. Initial PID/user namespaces, BTF, zero time offsets and exact tracepoint fields must be independently checked. P1 tracepoint and socket syscall enter/exit probes filter by cpid. Global attach is not general monitoring.

## Transport and semantics

P1 EXEC and nine S1 rows (SOCKET COOKIE DUP COOKIE CLOSE SOCKET COOKIE CLOSE CLOSE). Fixed state machine, initialized scalar maps, operation-return checks, tracked close, explicit REJECT on unexpected tracked operation, END count and map cleanup. SO_COOKIE is observed from the successful syscall return buffer via a bounded 8-byte read and optlen check; it is not an independent read of struct sock sk_cookie. Kernel task fields captured at operation exit. Source is narrow: unrelated startup/close operations and other syscalls are not represented; no general coverage claim. Exact same-child P1/S1 parsing/replay, strict order/identity, cookie generation, expected sequence and all tracked FDs closed. Retain full stdout and SHA-256; only no trailer or observed two LF trailer accepted. Any stderr, nonzero exit, excess bytes, time/scope or replay failure rejected. Fixed child stdout empty by design. No completeness or independent U1 proof.

## Verification

Five synthetic/mock methods cover fixed source, replay and trailer, invalid framing/identity/ops, subprocess options and strict diagnostic/bounds. CI does not compile or run bpftrace. Live kernel field names, signedness/cast warnings, map and format syntax, verifier, exit ordering, output loss and child cleanup need actual Kali verification. The tracepoint SO_COOKIE buffer read is a candidate observation, not independent kernel ownership. TCP CONNECT S1 kernel return and tuple producer, same-child independent U1, synchronized Conntrack snapshot, Docker NAT and Scenario B remain pending.

## Reference

- https://bpftrace.org/docs/release_027/language
- https://bpftrace.org/docs/release_027/stdlib
- https://bpftrace.org/docs/release_025/cli

## Kali signed FD diagnostic — 2026-12-03 KST

Operator-reported first live CLI at 4002a44 blocked; bounded diagnostic showed bpftrace 0.27.1 implicit uint64-to-int64 conversion warnings at FD map comparisons. Keep stderr fail-closed. Cast tracepoint FD arguments to signed int64 at assignments and direct predicates to match syscall returns and -1 sentinel. No cookie or replay rule change. Source assertions added; actual corrected rerun and CI pending. U1 standalone connect already passed separately.
