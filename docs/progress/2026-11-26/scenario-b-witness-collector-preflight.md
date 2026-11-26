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
