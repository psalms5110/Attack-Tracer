# Development Log — 2026-11-27 안정화 Phase 07-C: consolidated Release Candidate

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Shared Integration / Detection |
| Task | 안정화 Phase 07-C: consolidated Release Candidate |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #149](https://github.com/psalms5110/2026-fall-semester-capstone/pull/149) · [`0b4f670`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/0b4f6701fdafb2b1ff845a5ada7fb5c58389aa7f) |
| Base | `main` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

#148까지 검증한 안정화 기능을 하나의 main 대상 검토 후보로 구성한다.

## 3. Work Performed

누적 #139~148의 기능을 보존하고 현장 수집, 담당자 승인, 공용 DB 및 공개 인증 한계를 명시한다. 독립 초기 Lab PR 충돌은 별도 검토 대상으로 둔다.

2026-11-27 KST. Team review proposal, not merge/deploy permission. Actual field work paused while operator cannot use Kali.

### Exact baseline

| Item | Value |
| --- | --- |
| main | `75a3382ca7e3db9b0001625a2a921ff3a826447d` |
| Verified functional head | [#148](https://github.com/psalms5110/2026-fall-semester-capstone/pull/148) `ee80a5f26bb983b88cf687a9e42ee529128a364f` |
| Compare main → functional head | ahead 54 / behind 0, 157 files, +15464/-170 |
| Reverse compare | no main-only files |
| New RC branch | `release/scenario-b-v05-stabilized-20261127` |
| Exact baseline CI | [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125307), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125354), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46000125926) all completed/success |

The new RC is a direct descendant of #148 with Markdown-only changes; no new functional merge, code change, SQL migration or workflow edit. Preserve all validated functional blobs. Exact RC CI is separate from parent verification. A later main change requires recompare before merge.

### Cumulative review chain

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

### Team evidence and boundaries

Preserve main's Lab record [2026-11-27 Telemetry readiness](../../progress/2026-11-27/telemetry-lab-readiness-and-handoff.md) unchanged (blob `dd4680670bb0a6fc33a0a3ae214c0c33cf61d6c0`). Owner-reported UTC/NTP, service/rule status and contract checks (5 examples, 6 mapper tests, 6 RAW tests, 43 preflight tests on `c8d956c`), actual UTC Run/RAW/review/labels pending. Existing NOISE IDs, non-RAW audit sample and step/case label limitations remain. Prior separate benign observations cannot be fused into one attack chain.

Both synthetic same-process and direct-child use exact CLI evidence replay, complete candidate, real disposable PostgreSQL transaction/rollback/readback and same live API/Chromium candidate. Selected privacy assertions passed, not full security audit. Independent witness/approval not stored in database; preserve full private wrapper outside Git. Existing generic persistence remains compatible, not globally forced through mapping route.

### Approval matrix (all pending)

| Owner | Required before approval |
| --- | --- |
| Detection / Correlation | scope, strict evidence replay, false correlation controls, independent labels, real single Run evaluation |
| Telemetry / Lab | approved bounded eBPF smoke, operation-time identities/cookies, NAT lifetime, clock measurement, private Run and independent review |
| Backend / Data | review #148 token grammar compatibility, approved isolated DB, actual schema/001 migration, backup/restore, permissions and readback, private deployment policy |
| Frontend / Visualization | same-process/direct-child local API result and mock distinction, observed/inferred, metadata-only Evidence, sensitive display review |
| Entire team | exact head CI, current main, independent PR disposition, intended merge/deploy scope, separate approval |

### Remaining gates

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

### CI follow-up — #149

Exact RC head `0b4f6701fdafb2b1ff845a5ada7fb5c58389aa7f`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001204445), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203480), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203472) all completed/success. Team approval and actual field work remain pending.

[Technical design](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/scenario-b-technical-design.md) describes this verified baseline.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 46001204445](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001204445) | Passed |
| Frontend and Backend API Quality Checks | [Run 46001203480](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203480) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46001203472](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46001203472) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #149 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/149/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

기존 후보와 후속 #159/#165를 구분한다. 실제 실측 및 기능 병합은 미승인이다.

## 7. Next Steps & Dependencies

정확한 후보 CI 및 팀 승인 후 최신 통합 기준을 선택한다.

## 8. References

- [PR #149 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/149)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/0b4f6701fdafb2b1ff845a5ada7fb5c58389aa7f)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-stabilized-release-candidate.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

