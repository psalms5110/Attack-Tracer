# Development Log — 2026-11-26 Process–Socket–Flow Phase 4: RAW mapping review bridge

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-26 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Process–Socket–Flow Phase 4: RAW mapping review bridge |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #133](https://github.com/psalms5110/2026-fall-semester-capstone/pull/133) · [`1ba2909`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/1ba290971a0b434d3d83c9711cd34015a58d5d28) |
| Base | `feat/scenario-b-socket-flow-mapping-20261126` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

독립 mapping 검토와 RAW workflow의 재생성된 Event 사이의 정확한 대응을 확보한다.

## 3. Work Performed

원본 RAW snapshot 재수집이 아닌 재-ingest 및 mapping replay로 audit serial/EVE line과 regenerated Event, DET-003/004를 대응시킨다. 별도의 일치하는 승인 및 전체 pair membership을 요구한다.

2026-11-26 KST. Parent #132 `3d59c6d` [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45741505236) and [PG/API/Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45741505243) completed/success.

### Contract

Private Python API, no CLI or DB. `prepare_mapping_review(paths, source_ids, auditd_host=..., prepared=..., process_evidence=..., flow_evidence=..., identity=..., endpoint=...)` requires three distinct stable pre-scoped nonempty RAW files (1 MiB each), exact previous prepare package and no ingestion errors. Re-ingest with existing pipeline and compare original bytes before/after; reject EVE line boundary disagreement. Same audit and EVE bytes replay phases 2/3. Bind exec serial/physical syscall line and EVE Flow ID/physical line to regenerated Event IDs, source locators and Event snapshot digests. Verify existing DET-003 and DET-004 rules; a connector executable such as curl does not automatically qualify as DET-003. Require tuple witnesses for every supported connect to avoid silently omitting a competitor. Missing coverage withholds all pairs. Return private stage-eligible pair previews and blockers, no review assertions.

`analyze_mapping_reviewed_run(..., preview=..., review=..., approval=..., detected_at=...)` regenerates the complete preview. Use unchanged existing review schema, exact Run and Event set, independent review links for exactly all stage-eligible preview pairs (not a favorable subset). A separate externally reviewed approval object has exact fields schema_version (1.0), run_id, preview_sha256, review_sha256, review_ref; digests use existing canonical JSON serializer. Review flags remain caller-provided and validated by the existing gate. The reviewer must actually inspect original witnesses, competing observations, provenance and limitations before attesting. A digest is not a signature; no automatic approvals. Retain private original bytes, witnesses, prepare package, preview, review, approval and output separately. No raw output publishing; caller must restrict private storage. Trusted immutable inputs only; not adversarial race protection.

Reuses build_run_package and existing Host–Outbound gate; returns private wrapper with mapping/approval/review digests, stage reasons and existing workflow package. Partial case retains no complete Incident; complete case still needs existing Recon/Web review gates. Existing non-mapping runner, storage and replay contracts are unchanged and do not automatically enforce this opt-in bridge. To preserve stronger provenance, keep and revalidate the wrapper and inputs externally; standard workflow receipts alone do not bind new witnesses. No claim of ownership/authenticity/completeness, no automatic persistence.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45742022579](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45742022579) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45742022566](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45742022566) | Passed |

| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### Verification

Six synthetic methods cover same-process shell fixture -> original audit/EVE binding -> independent synthetic approval -> existing gate plus partial workflow, missing approval/flags, omitted or substituted pairs, modified preview/review, original bytes/Run membership, missing tuple coverage and stage-rule mismatch. Synthetic shell socket operations are fabricated, not proof that an ordinary shell itself opens sockets. New CI and actual evidence collection pending. Descendant lineage, independent operation-time collector, actual NAT/Flow evidence, full same-Run and independent labels remain pending. No server settings, main merge, team DB or official percentage changes.

## 5. Deliverables

- [PR #133 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/133/files) — 실제 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

자동 승인·원본 진위 인증·DB 저장은 이 작업 범위가 아니다.

## 7. Next Steps & Dependencies

direct-child lineage 경로 및 저장 경계의 replay를 별도로 검증한다.

## 8. References

- [PR #133 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/133)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/1ba290971a0b434d3d83c9711cd34015a58d5d28)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-26/scenario-b-mapping-review-bridge.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

