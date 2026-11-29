# Development Log — 2026-11-26 Process–Socket–Flow Phase 5: direct child creation witness

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Process–Socket–Flow Phase 5: direct child creation witness |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #134](https://github.com/psalms5110/2026-fall-semester-capstone/pull/134) · [`c326f9f`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/c326f9f84f8eae135d40d4f555dc3c0f57338ef2) |
| Base | `feat/scenario-b-mapping-review-bridge-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

직접 생성된 자식 프로세스의 실행 및 socket/Flow 근거를 부모 DET-003과 연결할 수 있는 제한적 경로를 마련한다.

## 3. Work Performed

자식이 소유한 phase 3 후보를 재실행하고 독립 creation Witness의 boot·namespace·lifetime·PPID·시각 및 경쟁 후보를 검증한다. 기존 same-process 모드와 승인 경계를 유지한다.

2026-11-26 KST. Parent #133 `1ba2909`: [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45742022579) success; [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45742022566) in progress at initial inspection.

### Contract

Add `compare_child_flow` and optional `lineage_evidence` to the existing opt-in mapping review bridge. With no argument the previous same-process behavior/output remains unchanged. With lineage evidence, use direct-child mode only (no mixing same-process and child candidates). Replay phase 3 and its child-owned socket evidence; no inherited FD. Evidence fields exactly schema_version (1.0), run_id, audit_sha256, process_evidence_sha256, flow_evidence_sha256, births. Each birth exactly parent_exec_serial, child_exec_serial, boot_id, pid_namespace, network_namespace, parent_pid, parent_start_ticks, child_pid, child_start_ticks, observed_at (UTC Z), monotonic_ns, evidence_ref. These are externally reviewed associations to a retained independent operation-time process creation record; do not infer birth from PPID or copy values from audit records. Same canonical JSON digest as previous phase.

Require same boot/PID/network namespace, distinct parent/child PID and consistent start ticks, child PPID observed at exec, increasing serials, birth monotonic clock strictly between parent/child exec, wall clock between audit exec observations, unique refs across phases. Require successful parent exec, same EUID and ABI, one parent supported operation and one observed child lifetime; competitors withhold even if missing birth witnesses. Parent-to-connect within 60s wall and monotonic time. Phase 2/3 checks still apply to actual child's own exec/socket/connect and Flow. No multi-hop, reparenting, namespace transitions, parent socket operations, or generalized process graph. All relevant competitors must be supplied; unobserved records are not ruled out.

### Integration

Child candidate retains connector_exec_serial and independent birth ref; host anchor becomes parent exec serial, which must separately satisfy existing DET-003, while Flow satisfies DET-004. Bind to regenerated raw Common Events as before. Preview includes lineage digest and explicit mode, so old approvals cannot survive lineage changes. Existing independently supplied review and full pair-set checks unchanged. No public schema/Detection/Reason change, no auto review, no assertion of actual parentage or socket ownership. Existing same-process/legacy paths preserved.

Six synthetic tests cover child connector -> parent shell -> existing Host–Outbound gate, no creation witness, scope/digest, identity/order/duplicate refs, observed competing child, and changed birth after approval. New CI and actual process creation/operation-time collection pending. Existing separate benign probes cannot prove parentage. Next: collector feasibility and real benign same-run evidence acquisition with team approval; do not fabricate missing witnesses. No server settings, main merge or DB change.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45742357762](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45742357762) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45742357720](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45742357720) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #134 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/134/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

다단계 자손·상속된 socket·실제 소유권 및 인과관계는 지원하거나 입증하지 않는다.

## 7. Next Steps & Dependencies

mapping 통합 저장/브라우저 검증 및 실제 creation Witness를 확보한다.

## 8. References

- [PR #134 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/134)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/c326f9f84f8eae135d40d4f555dc3c0f57338ef2)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-child-flow-mapping.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

