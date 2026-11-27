# Stabilization Phase 07-C — single team-review Release Candidate

2026-11-27 KST. Team review proposal, not merge/deploy permission. Actual field work paused while operator cannot use Kali.

## 1. Exact baseline

| Item | Value |
| --- | --- |
| main | `75a3382ca7e3db9b0001625a2a921ff3a826447d` |
| Verified functional head | [#148](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148) `ee80a5f26bb983b88cf687a9e42ee529128a364f` |
| Compare main → functional head | ahead 54 / behind 0, 157 files, +15464/-170 |
| Reverse compare | no main-only files |
| New RC branch | `release/scenario-b-v05-stabilized-20261127` |
| Exact baseline CI | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125307), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125354), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125926) all completed/success |

The new RC is a direct descendant of #148 with Markdown-only changes; no new functional merge, code change, SQL migration or workflow edit. Preserve all validated functional blobs. Exact RC CI is separate from parent verification. A later main change requires recompare before merge.

## 2. Cumulative review chain

```mermaid
flowchart TD
  A[main + previous v0.5 integration] --> B[139 Stabilization baseline]
  B --> C[140-144 Mapping persistence / intake / clocks / audit / CLI]
  C --> D[145 Same-process PostgreSQL and browser]
  D --> E[146 Field gates documentation]
  E --> F[147 Direct-child integration]
  F --> G[148 API boundary hardening]
  G --> H[Single RC team review]
  H --> I{Approvals and applicable verification}
  I -->|Pending| J[Keep Draft]
  I -->|Approved separately| K[Team decides merge and deployment scope]
```

| PR | Scope | Verified evidence / limit |
| --- | --- | --- |
| #139 | main integration | 3 CI passed, no team merge |
| #140 | mapping-aware persistence | original full wrapper replay, optional API |
| #141 | Flow interval / capture end | interval-aware intake, common Event timestamps unchanged |
| #142 | witness clock envelope | provisional 100/250 ms, not measured calibration |
| #143 | audit diagnostic classification | incomplete groups still reject strict mapping |
| #144 | private mapping CLI | owner-only output, no auto approval, explicit insert |
| #145 | same-process SNAT synthetic E2E | real disposable PG rollback and Chromium passed |
| #146 | field gates | docs only, smoke not executed |
| #147 | direct-child synthetic E2E | actual disposable DB and browser steps passed |
| #148 | API boundary | all 3 CI passed, temporary shared token only |

All ten PRs #139–148 directly inspected: open, draft, unmerged, mergeable at inspection, stacked base sequence as above (#139 base main). Do not individually merge or close before team agreement. Independently inspected #13, #14, #20, #21: open draft, mergeable false against main, respectively noise generator/handoff, Nginx parser, BASE consistency, WEB sample export. No independent merge or closure; owners must reconcile current equivalents and remaining delta. This is a targeted PR review, not an exhaustive inventory of all repository PRs.

## 3. Team evidence and boundaries

Preserve main's Lab record [2026-11-27 Telemetry readiness](telemetry-lab-readiness-and-handoff.md) unchanged (blob `dd4680670bb0a6fc33a0a3ae214c0c33cf61d6c0`). Owner-reported UTC/NTP, service/rule status and contract checks (5 examples, 6 mapper tests, 6 RAW tests, 43 preflight tests on `c8d956c`), actual UTC Run/RAW/review/labels pending. Existing NOISE IDs, non-RAW audit sample and step/case label limitations remain. Prior separate benign observations cannot be fused into one attack chain.

Both synthetic same-process and direct-child use exact CLI evidence replay, complete candidate, real disposable PostgreSQL transaction/rollback/readback and same live API/Chromium candidate. Selected privacy assertions passed, not full security audit. Independent witness/approval not stored in database; preserve full private wrapper outside Git. Existing generic persistence remains compatible, not globally forced through mapping route.

## 4. Approval matrix (all pending)

| Owner | Required before approval |
| --- | --- |
| Detection / Correlation | scope, strict evidence replay, false correlation controls, independent labels, real single Run evaluation |
| Telemetry / Lab | approved bounded eBPF smoke, operation-time identities/cookies, NAT lifetime, clock measurement, private Run and independent review |
| Backend / Data | review #148 token grammar compatibility, approved isolated DB, actual schema/001 migration, backup/restore, permissions and readback, private deployment policy |
| Frontend / Visualization | same-process/direct-child local API result and mock distinction, observed/inferred, metadata-only Evidence, sensitive display review |
| Entire team | exact head CI, current main, independent PR disposition, intended merge/deploy scope, separate approval |

## 5. Remaining gates

```mermaid
flowchart LR
  A[Synthetic integration verified] --> B[Team review]
  B --> C[Private isolated demo decision]
  D[Actual witness collection pending] --> E[Real single Run and labels]
  E --> F[Measured evaluation]
  G[User auth RBAC access audit TLS pending] --> H[Public deployment gate]
  C --> I[Final release decision]
  F --> I
  H --> I
```

Public deployment is not authorized; Event/Incident/etc read routes are anonymous and full Evidence has a shared dev token, not user identity. Token grammar 32–512 ASCII; existing nonconforming token requires separately approved rotation. Redaction heuristic, metadata reads full underlying evidence, unhandled errors/proxy policies separate. Actual operational user authentication/authorization/audit/TLS and field evaluation remain distinct requirements. A private synthetic demo must be labeled synthetic and separately approved. No official progress percentage change.

Next offline work: architecture and algorithm documentation (Phase 07-D) tied to validated code/contracts, with diagrams/equations and explicit limits. Field Phase 08/09 resumes only with approved actual capture. No AWS, team DB, main merge, old PR closure or deployment performed.

## CI follow-up — #149

Exact RC head `0b4f6701fdafb2b1ff845a5ada7fb5c58389aa7f`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001204445), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203480), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203472) all completed/success. Team approval and actual field work remain pending.

[Technical design](../../scenario-b-technical-design.md) describes this verified baseline.
