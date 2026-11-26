# Process–Socket–Flow phase 6a — independent witness collection feasibility

2026-11-26 KST. Parent #134 `c326f9f`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45742357762) and [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45742357720) completed/success.

## Why first inventory

Shared small AWS Lab already runs Docker, auditd, Nginx, Suricata and Tailscale. The previous five-file normal probes were separate administrator-triggered operations; they did not capture operation-time process/socket/creation or NAT witnesses. Do not synthesize them from audit or later /proc reads. Tracepoint availability, kernel BTF, tool installation, permissions, task namespace, monotonic clock and NAT observation capability must be checked before selecting a collector. A missing path under an unprivileged account is not proof the kernel lacks a feature.

## Read-only executable

`detection-correlation/detection_engine/witness_preflight.py` is standard-library-only and works as a standalone script. Run on the actual AWS host as existing non-root operator, after reviewing exact code and applicable CI. The CLI refuses root/non-Linux. Reads bounded boot ID and self stat/status, checks self namespace metadata, reports selected effective capability booleans, tool presence on PATH, BTF and conntrack table file metadata (never reads table contents), and readability of fixed tracepoint format metadata under tracefs/debugfs paths. Outputs only status/count/boolean labels, no boot ID, PID, namespaces, command paths, raw records, connection table, credentials or kernel trace data. No subprocesses, new connections, attachment, package installation, sudo, sysctl, mount, audit rule changes or output files. Exit 0 means inventory finished, NOT ready. Permission denied/not found/unavailable remain distinct. PATH presence and file access do not test kernel attachment, privileges, collector support or clock alignment. Self metadata is not target process evidence.

For an approved existing Kali checkout, stream this standalone script to existing SSH alias (no server clone/install, no privileged commands):

```bash
ssh capstone 'python3 -' < detection-correlation/detection_engine/witness_preflight.py
```

Review only aggregate stdout; don't upload actual identifiers. If tracefs or tools are unavailable, stop and ask Lab owner to evaluate an approved collector. Do not automatically escalate.

## Collection plan — proposed, not yet implemented

1. Approved single benign run, explicit bounded time, existing service identity and private endpoint. Set collection scope to dedicated test process/container and required operation types; preserve all competing observations and loss/drop metadata. No attack simulation is required for collection qualification.
2. Independent operation-time observer must obtain host-visible process identity, boot ID, PID/network namespace, process start ticks and monotonic timestamps with reviewed clock conversion. Record process creation and exec, socket allocation/connect operation including actual cookie/FD association. Track exit/close/dup/FD reuse and competing operations or withhold. A tracepoint format alone may not expose required fields; BTF-based instrumentation or another approved source may be needed. Do not invent cookie values from socket inode, PID or FD. Validate real capture and loss accounting in a separately approved low-volume session.
3. Separate socket tuple observation linked to same cookie and namespace; independently record NAT original/reply tuple, zone, namespace and actual validity from adequate observations, not a single point snapshot. For no-NAT case use exact directional tuple. Preserve sensor orientation, Flow start/end/report and competing observations; separate historical probes cannot be combined.
4. Preserve original private records and capture scope, independently associate operation records to audit serial and EVE line, construct reviewed witnesses only after field-by-field inspection. If any required datum is absent, keep candidate blocked. Standard workflow receipts do not replace mapping evidence.
5. Run opt-in bridge on isolated analysis PC and preserve complete evidence/approval snapshots. No automatic review, capture authenticity or DB write.

Five synthetic test methods cover positive metadata inventory, missing paths, malformed proc data, bounded/denied reads, and CLI root refusal. New CI and actual AWS inventory pending. No actual witness capture, kernel instrumentation or full mapping implemented in this phase; no server configuration, team DB or main changes.

## Operator-reported AWS basic inventory (2026-11-26 KST)

#135 exact head `25db0af`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790831), [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45744790796) completed/success. Operator reported manual read-only inventory from AWS, not execution of the standalone CLI. Architecture x86_64, kernel 7.0.0-1014-aws. bpftrace, bpftool, ss, auditctl, docker, nsenter and perf found on PATH; conntrack not found on PATH. BTF vmlinux regular root-owned readable mode; tracefs root-owned 0700; debugfs tracing permission denied; /proc/net/nf_conntrack not found. No actual kernel attachment, socket cookie, process creation, NAT or mapping observed. No inference of conntrack subsystem absence. Earlier pending statements describe the initial development state.

Next, with existing Lab owner authorization only, inspect versions, package metadata, fixed tracepoint format readability, BTF readability and netfilter aggregate sysctl file presence. No tracing attachment, package installation, rule changes or full conntrack dump. If unavailable, report rather than escalate. Select collector only after the actual metadata results; preserve independent operation-time evidence and review separately. No server identifiers or raw logs included here.

## Operator-reported AWS privileged metadata inventory (2026-11-26 KST)

Manual operator output, not standalone CLI execution. bpftrace v0.25.0 (package 0.25.0-1ubuntu1), bpftool v7.7.0 with libbpf v1.7 (package 7.7.0+7.0.0-44.44), perf 7.0.14. dpkg-query found no matching conntrack package. All 13 fixed tracepoint format paths readable by existing approved sudo account. nf_conntrack_count=56 and nf_conntrack_max=1048576 at inspection, not a capacity benchmark. Loaded modules include nf_conntrack, nf_conntrack_netlink, nf_nat and nfnetlink. No actual flow tuple, cookie, NAT lifetime, BPF load or attachment was observed. No configuration changes. Earlier pending statements refer to prior stages.

## Proposed narrow smoke test (not executed; separate Lab owner approval required)

Reference: [bpftrace 0.25 CLI documentation](https://bpftrace.org/docs/release_025/cli). The documented dry-run loads and attaches the probe before terminating; this is NOT a metadata-only check. First test one exec tracepoint with a nonmatching predicate, no process data printed; use a 20-second timeout plus 5-second termination grace. Stop on nonzero exit, warning or unexpected behavior. Only after a clean result, use the fixed benign /usr/bin/true child and cpid predicate, aggregate count only. The child runs with bpftrace privileges; do not substitute arbitrary commands, URLs, or untrusted programs. No network connection, packet/argument capture, global task output, pinned maps, service restart, or configuration change. Tracepoint may run a filter on other exec events; restrict duration and output. Report exit status and aggregate count, not private identifiers. This qualifies basic attachment/observation only; does not test operation-time cookie, namespace/FD lifecycle, NAT, or mapping.

```bash
sudo timeout --signal=INT --kill-after=5s 20s bpftrace --dry-run -e 'tracepoint:sched:sched_process_exec /pid == 0/ { @exec_count = count(); }'
echo "Exit code: $?"
# Only if the first result is clean, with the same approval:
sudo timeout --signal=INT --kill-after=5s 20s bpftrace -e 'tracepoint:sched:sched_process_exec /pid == cpid/ { @exec_count = count(); }' -c '/usr/bin/true'
echo "Exit code: $?"
```

Expected first exit 0; second exit 0 and a positive exec count. Exit 124 indicates timeout, not a pass. A zero/absent count requires investigation. If either fails, do not weaken kernel policy or retry with broader tracing. Conntrack userspace installation remains a separate Lab owner decision; no package or sysctl changes in this phase. Actual full independent witness collector remains unimplemented.
