# Development Log — 2026-11-25 Incident 계약 매퍼 보강

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | Incident 계약 매퍼 보강 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #115](https://github.com/psalms5110/2026-fall-semester-capstone/pull/115) · [`eb5fb5a`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/eb5fb5a78b758322d97b864098bb7162eb1937e0) |
| Base | `integration/scenario-b-v05-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

Incident 계약 매퍼가 불완전하거나 범위 밖인 Event·Detection·Reason 참조를 저장 가능한 결과로 만들지 않도록 한다.

## 3. Work Performed

빈 Event 집합, UTC 계약 위반, 중복 정규화 Reason ID, 잘못된 상태·심각도, Incident 범위 밖 Detection 참조를 거부한다. 기존 선택적 Detection 입력과 canonical/storage 동일성을 유지하는 회귀를 작성했다.

2026-11-25 KST / Detection & Correlation, with Telemetry / Lab review

### Baseline

#114 head `ad72f9f61cb9bced70dfb5daebffc1997f8c0297`: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45635424565), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45635424705), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45635424225) all completed/success.

### Findings and implementation

The generic mapper could emit duplicate Reason IDs rejected by Backend, raise IndexError for an empty implicit Event list, accept non-schema UTC forms, and accept a supplied Detection whose Event membership lies outside the Incident. Reject these inputs before producing the contract. Validate reason containers and malformed status/severity consistently. Preserve existing optional detection list behavior: when no Detection records are supplied only IDs are mapped, not verified.

New regression tests reconstruct the synthetic full Scenario B with/without optional Nginx evidence, map canonical and storage-projected Incidents with their existing IDs, check exact equality (including Reason IDs and membership), validate JSON schema and call Backend preparation without any DB connection. Negative tests reject cross-Incident Detection membership and duplicate Reason identity. Existing producer, storage, replay, and identity derivation algorithms are unchanged. Generic auto-generated chain Reason IDs remain label-based; separate policy review required before using arbitrary chain summaries for DB persistence.

### Status and limits

Code and tests prepared for a stacked Draft PR against #114, not merged into main. New CI required; no real Lab data, shared database write, evaluation metric, team approval or progress percentage change. Mapper mapping does not authenticate evidence, replace Scenario B replay or establish attack causality. Review requested from responsible areas before integration.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45637642238](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45637642238) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45637642690](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45637642690) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #115 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/115/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../README.md).

## 6. Issues & Limitations

일반 label 기반 Reason ID 정책은 별도이며 실제 DB와 실제 증거 검증은 미완료다.

## 7. Next Steps & Dependencies

Scenario B 구성 실패 진단과 분석/평가 통합을 진행한다.

## 8. References

- [PR #115 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/115)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/eb5fb5a78b758322d97b864098bb7162eb1937e0)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/incident-mapper-compatibility.md)
- [공통 기록 기준](../TEMPLATE.md) · [Release Readiness](../../release-readiness.md)

