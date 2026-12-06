# v0.8 Detection Phase 15A — supervised independent local FD smoke

2026-12-02 KST. Baseline #184 exact 1a49983: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46688211336), [PostgreSQL/API](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46688211935), [Local Demo](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46688211824) completed successfully.

## Scope

A fixed, separate Python child runs the existing unconnected own-FD workload. Private stdout pipe transfers the original binary child reference and nine U1 rows; no command/target input, stdin, raw stdout display, network connection, tracer or privilege change. Parent uses an explicitly supplied scope and validates child PID/PPID/EUID, reference scope, monotonic window, canonical row fields, fixed operation order and FD/cookie lifecycle. Output is bounded during read, timeout 10 seconds, child is killed/reaped on failure. Trusted checkout/interpreter and stable local scope required. The deadline covers child I/O and normal exit; OS process creation/kill/reap are not a hard real-time guarantee. No authenticated transport or independent kernel observation is claimed.

## Run (approved local Linux only)

From repository root, with trusted checkout and existing dependencies:

```bash
cd detection-correlation
python3 -m detection_engine.witness_harness --approve-local-fd-smoke
```

Expected successful summary: status local_user_fd_smoke_only, operation_count 9, fd_reused true or false, all authority flags false. Nonzero exit is a blocked/failed smoke. No raw reference/FD/cookie data printed or saved by CLI. Programmatic result retains raw bytes privately in memory. This is not a standalone P1/S1 replay and must never manufacture an exec record to satisfy that contract.

## Verification and limits

Six tests authored: frame roundtrip, malformed framing, identity/time, fixed operation contract, bounded pipe/exit/timeout with controlled test children, explicit CLI approval. New exact-head CI pending; no actual Linux FD workload execution by this change. No changes to existing mapping, replay, persistence, APIs, main, AWS or teammate branches. Next: approved actual local smoke, independent P1/S1 producer and supervised connect workload; then same-scope listener/snapshot and audit/EVE field evidence. No Scenario B real run or independent evaluation is complete.
