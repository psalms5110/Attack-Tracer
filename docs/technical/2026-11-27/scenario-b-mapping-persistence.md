# Development Log — 2026-11-27 안정화 Phase 02: mapping-aware persistence replay

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation / Backend |
| Task | 안정화 Phase 02: mapping-aware persistence replay |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #140](https://github.com/psalms5110/2026-fall-semester-capstone/pull/140) · [`331286c`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/331286cd0e68fc5f1cfab9f1dec6d5fc5a7bdf4f) |
| Base | `integration/scenario-b-v05-stabilization-20261127` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

private mapping 근거가 저장과 재조회 과정에서 검증 없이 우회되지 않게 한다.

## 3. Work Performed

opt-in plan/insert/verify가 원본 mapping wrapper를 재구성하고 완전하고 차단되지 않은 후보만 기존 atomic persistence에 전달하도록 구성했다. 실제 mapping replay 및 mock DB 경계 회귀 7개를 추가했다.

2026-11-27 KST. #139 exact head `5178edf603974fd057ebc5d4ec93aaf1302d583b`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45991349203), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45991349238), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45991349196) all completed/success. Current main `75a3382` ancestor; 45 ahead, 0 behind.

### New opt-in Python entry points

`mapping_persistence_workflow.py`: plan_mapping_storage(paths, source_ids, **inputs), insert_mapping_storage(engine, paths=..., source_ids=..., **inputs), verify_mapping_storage(engine, paths=..., source_ids=..., **inputs). Inputs exactly the previous bridge inputs (auditd_host, prepared, process_evidence, flow_evidence, preview, review, approval, optional lineage_evidence) plus mapping_result, the separately preserved full initial analyze_mapping_reviewed_run wrapper. No separately supplied normalized Events or workflow replacement. Uses original detected_at. Deep copies caller snapshots, re-ingests original RAW and replays all mapping stages via existing bridge, checks exact canonical wrapper including all diagnostics, review/approval hashes, stage reasons and receipt. Reuses standard verified_handoff and requires complete candidate, nonempty Host–Outbound reasons and zero mapping blockers. Offline plan no engine. Insert and verify delegate only after full replay; existing atomic new-only transaction and separate readback unchanged. No automatic retry. Caller must explicitly select authorized isolated PostgreSQL; Python API does not implement CLI destination check. No concurrent RAW edits allowed.

Results aggregate only, mapping_evidence_replayed true, mapping_evidence_persisted false, external_review_authenticated/capture_completeness_verified false. No new DB table or schema migration; canonical Incident/Path/Reason binding is stored, but independent witness/approval snapshots and wrapper must remain separately in private immutable storage. Existing legacy runner and storage APIs intentionally unchanged; this stricter policy is not globally enforced. Do not present result as DB-level mapping provenance or witness authentication. A fabricated jointly replaced baseline cannot be detected without independent preservation/review. Existing readback is not a full Event/Detection audit or one consistent DB snapshot.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45992409132](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992409132) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45992409022](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45992409022) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification

Seven synthetic unit methods: complete three-source mapping plan, insert/readback delegation, altered/missing wrapper, altered evidence/approval/review/prepared, changed raw bytes, partial candidate rejection, direct-child required lineage. Full RAW fixture with fabricated review and witness assertions; no real collection. Tests mock only DB delegation; existing PostgreSQL atomicity and API/Chromium regression remain separate. Actual mapping-specific PostgreSQL integration and private CLI remain future work. New CI pending. No main merge, AWS setting change or team DB write.

## 5. Deliverables

- [PR #140 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/140/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

mock DB는 실제 트랜잭션 보장이 아니며 원본 Witness와 독립 승인은 외부 조건이다.

## 7. Next Steps & Dependencies

mapping CLI와 일회용 DB 통합 회귀를 추가한다.

## 8. References

- [PR #140 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/140)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/331286cd0e68fc5f1cfab9f1dec6d5fc5a7bdf4f)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/scenario-b-mapping-persistence.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

