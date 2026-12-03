# v0.7 Detection Phase 14A-2 — fixed benign exec producer

2026-12-02 KST / implementation candidate / real bpftrace and AWS pending.

## Baseline

Phase 14A-1 exact head `ef950c09f51ec22cd03ce013a1a0b569d4b6a194` passed Detection
[46682562908](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46682562908),
Demo [46682562881](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46682562881)
and DB/API [46682562929](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46682562929).
Phase 12/13C actual smoke remains pending. Previous single-child reports do
not validate this new implementation.

## Narrow producer

New `process_observation_producer.py` contains a fixed bpftrace 0.25 program
and explicit `capture_benign_exec(expected_scope=...)` entry point. It
uses sched_process_exec and pid == cpid, a fixed trusted /usr/bin/bpftrace
and /usr/bin/sleep 1 child, no arbitrary PID or command, no shell invocation
by the Python wrapper, no privilege escalation, environment inheritance,
network action, unsafe option or persistence. The child runs with the
tracer's existing privileges. Only separately authorized isolated Lab use
is supported; confirm installed binary/version/BTF and initial PID/user
namespace before execution. A tracepoint attaches globally but the predicate
restricts emitted data to the fixed child. No unrelated process output is
requested. The producer does not capture path, argv, memory or secrets.

The operation-time P1 EXEC record supplies host monotonic ns explicitly
using nsecs(monotonic), task TGID/TID, real parent TGID, cred effective UID,
PID and user namespace levels, PID/user/network/time namespace inodes,
and task start_boottime. For the supported level-zero PID namespace use
thread_pid->numbers[0].ns, never pid_ns_for_children. The existing P1
decoder rejects nonleader/noninitial namespaces and mismatching scope.
Probe read failures may yield zero values, so -k requests diagnostics and
any stderr is rejected. These assumptions about kernel field access and
bpftrace compilation are unverified on the actual AWS kernel.

## Execution and validation

- Pre/post self references check operator scope, zero time offsets, tick rate
  and stable identity. They are NOT independent references for the child.
- One fixed invocation, private process group, controlled environment,
  20-second monotonic run budget, stdout maximum 1024 bytes, any stderr
  rejects, bounded pipe reads, exit zero required. On failure before reap,
  signal only the invocation's own process group and wait at most 3 seconds;
  always close pipes. No retry, no arbitrary signal target. Successful wait
  does not independently prove descendant cleanup or child exit status.
  This is not a hard real-time limit on Popen/kernel scheduling or cleanup.
- Existing clock brackets and offset checks across the operator references
  and producer interval. Require raw P1 timestamp within capture bounds,
  exact one line, matching scope and decoder contract. Keep raw capture
  private, SHA-256 of raw line and fixed probe source. No review flags.
- Absence of diagnostics is only none_reported loss, not proof of lossless
  capture or of correct kernel reads. No claim of authentication, complete
  capture, independent child identity, audit serial binding or operation-time
  verification. No changes to existing mapping/replay/DB contracts.

## Verification

10 synthetic/mock tests cover fixed source/command, raw validation,
multiple output/operator change, preflight/time boundaries, process creation
options, failure cleanup, nonzero exit, bounded cleanup, pipe read and
diagnostic/overflow/deadline. No actual bpftrace compile/load/attach or
privileged process is run by the tests. New exact-head CI pending.

## Next gates

Phase 14A-2 is a single benign exec producer candidate, not a full process
collector. On Kali/AWS availability, first inspect exact source and approved
environment, then verify real compilation/attach, child PID and kernel
fields, independent benign child identity, actual loss diagnostics and
cleanup. Do not run on the shared host without Lab authorization. A
separately coordinated independent child reference and executable/audit
association are still required. Fork/exec/exit, nonleader support and
Socket Lifecycle Collector are subsequent work.

## References

- [bpftrace 0.25 standard library](https://bpftrace.org/docs/release_025/stdlib)
- [bpftrace 0.25 CLI](https://bpftrace.org/docs/release_025/cli)
- [Linux PID definitions](https://github.com/torvalds/linux/blob/master/include/linux/pid.h)
- [Phase 14A-1 foundation](process-identity-foundation.md)

## Kali v0.8 transport compatibility follow-up

On bpftrace 0.27.1, operator-reported bounded stdout was 116 bytes: one 113-byte P1 line with 14 tab-separated fields followed by two empty LF lines. The prior strict decoder rejected the transport; no validated P1 capture yet. The producer now accepts exactly one P1 LF-terminated record with either no trailer or exactly two extra LF bytes. Other shapes, additional records, stderr, nonzero exit and bounds remain rejected. Full stdout and its digest are retained privately alongside the unchanged decoder record and record digest. This is an observed transport accommodation, not a claim about all bpftrace versions or losslessness. New CI and actual rerun pending.

## Kali P1 smoke result — 2026-12-02 KST

Operator-reported exact HEAD 6ed9391: P1_EXEC_CAPTURE_SUCCESS, one record, tracer exit 0, 116 transport bytes, 114 decoder bytes, two trailing bytes. All completeness, operation-time verification, child identity and audit binding flags false. No raw private values supplied. Exact-head Detection, Local Demo and PostgreSQL/API workflows all completed/success. This is actual bounded producer smoke, not independently authenticated same-child evidence or AWS compatibility.
