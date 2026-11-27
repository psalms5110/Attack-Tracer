# Stabilization Phase 08 — Independent Witness field verification gates

2026-11-27 KST. Baseline #145 `3717fafb734552d5d958c8ccfc1436da81435646`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600480), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600495), [PostgreSQL/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45995600391) completed/success. Both new mapping rollback and browser steps success. No change to this validated code snapshot.

## Evidence boundary

Operator-reported AWS metadata: x86_64 AWS kernel 7.0.0-1014-aws, bpftrace 0.25.0, bpftool 7.7.0/libbpf 1.7, readable BTF and 13/13 fixed tracepoint formats with sudo, loaded conntrack/NAT modules, no conntrack userspace package. These are metadata observations, not instrumentation or capture verification. Earlier benign network/host probes were separate and cannot be combined into a complete scenario. No actual smoke output received as of this record.

```mermaid
flowchart TD
  A[Verified synthetic CLI DB browser] --> B[Reviewed AWS metadata]
  B --> C{Lab owner approves bounded smoke}
  C -->|Yes| D[Single exec tracepoint load and attach]
  D --> E{Clean exit and benign child count}
  E -->|Yes| F[Design next narrow field test]
  C -->|No| G[Keep field gate pending]
  E -->|No| G
  F --> H[Process identity and clock]
  H --> I[Socket identity and lifecycle]
  I --> J[Tuple and NAT lifetime]
  J --> K[Independent audit and EVE review]
```

| Gate | Current status | Minimum acceptance |
| --- | --- | --- |
| Synthetic integration | CI verified | Same synthetic candidate through database and browser |
| Kernel metadata | Operator reported | Available tools, BTF and fixed format readability |
| Basic attach/exec count | Pending | Clean exit 0 on each approved test; positive child count |
| Process/clock observation | Pending | Actual operation-time identities and measured clock conversion |
| Socket/FD lifecycle | Pending | Actual cookie and descriptor association, account for reuse and competing events |
| Tuple/NAT | Pending | Reviewed direction, namespace and validity interval; no inference from a snapshot |
| Independent review | Pending | Original same-Run raw evidence, exact membership and separately reviewed associations |

Follow the exact bounded commands in [previous smoke plan](../2026-11-26/scenario-b-witness-collector-preflight.md#proposed-narrow-smoke-test-not-executed-separate-lab-owner-approval-required). Stop after load/attach failure, warning or timeout. Only after clean result run fixed benign child test. No install, broad trace, service changes or full conntrack dump. Report exit code and aggregate count only. No kernel policy weakening. Smoke success is not evidence of cookie, FD, lineage, NAT or clock alignment. Next implementation choices depend on actual output; provisional clock envelopes from Phase 04 are not measured accuracy.

No AWS command was executed by this documentation change. No team DB or main changes, no new collector or claims of actual acquisition. Separate Lab owner authorization is required for attachment.
