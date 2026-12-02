# v0.8 Detection — independent local U1 TCP connect smoke

2026-12-02 KST / implementation candidate / live execution pending.

## Baseline and purpose

Exact d22f0c8 Lifecycle tests on Kali 11/11 OK (operator report); three exact-head CI workflows completed/success. Actual corrected Lifecycle replay remains pending. Kali unavailable; advance the independent user workload without asserting kernel evidence.

## Contract

- Separate connect_witness_harness module; prior unconnected nine-operation harness unchanged. Parent binds one ephemeral IPv4 loopback listener, starts fixed Python child with only that port, no shell, closed inherited FDs, isolated interpreter. Explicit opt-in CLI. No external target, payload transfer, privilege changes, DB or trace attach.
- Child independently reads its own process reference, opens explicit blocking IPv4 TCP socket, reads SO_COOKIE, connects to 127.0.0.1 at the supervisor-owned port, checks actual local/peer endpoints, closes socket and checks stable identity. Four U1 completed observations: SOCKET, COOKIE, CONNECT, CLOSE. No fabricated kernel return.
- Private bounded versioned frame, exact field count, child PID/PPID/EUID/scope, strictly increasing timestamps, cookie/FD consistency, endpoint canonicality and parent accepted peer/local tuple comparison. Parent accepts after child exits; listener backlog allows the handshake. Unexpected peer fails closed. No peer identity authentication beyond tuple comparison.
- Reuse bounded child pipe and deadline helper; cleanup only owned child, wait up to 3 seconds after kill. Parent listener/accepted socket close on exit. Deadline not hard real-time. No readiness/snapshot handshake yet, no inherited FD completeness proof or kernel ownership assertion.
- Raw private reference/operations and operation digest in returned object; public CLI prints only aggregate status. No new data persisted. A user-side connect result is not a kernel witness.

## Tests and field gate

Seven mock/synthetic methods: framing and identity, existing U1 replay compatibility, FD/cookie/time/tuple rejection, fixed workload, invalid port/default timeout, parent supervision, approval. No live kernel/network test in these methods; exact-head CI and actual local smoke pending.

From detection-correlation in a trusted reviewed Linux worktree:

```bash
python3 -B -m detection_engine.connect_witness_harness --approve-local-connect-smoke
```

Expected aggregate: status local_user_connect_smoke_only, operation_count 4, peer_tuple_matched true, kernel_witness_verified false, capture_completeness_verified false, database_written false. This is a standalone loopback smoke, not a coordinated snapshot or S1/P1 same-child run.

Next: corrected lifecycle rerun; real S1 producer, coordinated connect held open for snapshot and same-child P1/U1/S1 comparison. Full Scenario B and AWS remain separate.
