# Development Log — 2026-11-27 안정화 Phase 07-A: direct-child mapping integration

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Backend / Frontend |
| Task | 안정화 Phase 07-A: direct-child mapping integration |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #147](https://github.com/psalms5110/2026-fall-semester-capstone/pull/147) · [`7407f11`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/7407f111b55c6b2f843d26b3f9ca15b9c7ab955b) |
| Base | `docs/scenario-b-witness-field-gates-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

direct-child mapping이 실제 저장 및 브라우저 조회 경로에서 같은 부모/자식 증거를 유지하는지 검증한다.

## 3. Work Performed

독립 합성 direct-child fixture로 부모 anchor·자식 연결을 확인하고 변조·누락·downgrade 및 늦은 PK 제약 실패 rollback을 검사했다. 기존 ten-table row와 API/Chromium 결과를 비교했다.

2026-11-27 KST. Actual Lab phase 08 paused because operator cannot currently use Kali. Parent #146 `ca57df0248fc0ca60f97e82381cf07473ecd8ba0` documents #145 CI success; no production code change since validated `3717faf`. This is a CI-only extension, no real evidence acquisition or new mapping behavior.

### Architecture and acceptance

```mermaid
flowchart LR
  P[Parent shell exec] -->|Independent creation witness| C[Direct child exec]
  C --> S[Child socket and connect]
  S --> N[Reviewed synthetic SNAT tuple]
  N --> F[Suricata Flow]
  P --> D[DET-003]
  F --> O[DET-004]
  D --> R[Host outbound reason]
  O --> R
  R --> I[Incident candidate]
  I --> B[PostgreSQL and browser]
```

Use existing synthetic direct-child fixture and separate namespace, preserve the validated same-process test unchanged in intent. Actual child is a synthetic curl exec; only parent shell matches DET-003. Both normalized exec Events stored, only parent participates in the seven-event Incident. Require exact parent/child/connect serials in the test fixture and exact parent/Flow reason anchors. These are fixture values, not a generalized claim of real process causation.

$$
E_{parent}\in I,\qquad E_{child}\notin I,\qquad
R_{host,outbound}=[E_{parent},E_{flow}]
$$

Both cases retain four Detections, three Reasons, exact observed/inferred Attack Path anchors and null confidence. Browser renders the same persisted candidate through live loopback FastAPI, no mocked API. Additional privacy regression checks creation witness references/serial fields and child executable display, not a comprehensive privacy proof.

| Stage | Events | Detections | Incidents |
| --- | ---: | ---: | ---: |
| Prior browser fixtures | 41 | 12 | 4 |
| After verified same-process fixture | 49 | 16 | 5 |
| After direct-child fixture (expected) | 58 | 20 | 6 |

The child fixture appends nine normalized Events and four Detections. Incident membership remains seven Events, four Detections, three Reasons. No collision with prior fixture IDs. Preserve exact previous table row multisets.

### Negative tests

Reuse the same CLI and real PostgreSQL test path from Phase 07: partial candidate, altered approval/process/flow/result/RAW, wrong DB, missing confirmation, actual late duplicate binding SQL error and exact ten-table rollback, explicit successful insert/readback and duplicate rejection. In child mode additionally mutate creation reference, remove lineage file, and attempt mode downgrade after removing lineage while retaining approved child preview/result. Each must fail before insert; row snapshots unchanged. Restore test fixture bytes only; no editing of real reviewed evidence. Both modes use separate private browser expectation files, guarded CI-only database, no automatic production retry.

### Scope

No new production code, SQL migration, API or UI behavior, collection, team DB or main changes. New CI pending. Same-process baseline #145 already verified, direct-child end-to-end success requires new CI. Actual independent witnesses, clock calibration, full real Scenario B and broader operational security remain pending. Do not mistake synthetic lineage for measured lineage.

### CI follow-up

#147 exact head `7407f11`: [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969102) and [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969073) completed/success; both new direct-child integration and browser steps successful. Detection-only workflow not executed at this test-only head. No actual Lab acquisition.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45998969073](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969073) | Passed |
| Frontend and Backend API Quality Checks | [Run 45998969102](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45998969102) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #147 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/147/files) — 실제 구현·회귀·문서의 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 자식 프로세스의 소켓 소유권이나 공격 인과관계를 입증하지 않는다.

## 7. Next Steps & Dependencies

실제 Witness 및 Backend/Frontend 인수 검토를 진행한다.

## 8. References

- [PR #147 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/147)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/7407f111b55c6b2f843d26b3f9ca15b9c7ab955b)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-direct-child-integration.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

