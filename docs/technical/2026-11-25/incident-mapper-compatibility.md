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

Incident v0.1.0 매퍼가 불완전한 membership 및 비계약 필드를 저장 가능한 후보로 변환하지 않도록 한다.

## 3. Work Performed

빈 implicit Event 집합, 계약에 맞지 않는 UTC timestamp, 정규화 후 중복 Reason ID, 잘못된 Reason container·status·severity 및 Incident 범위 밖 Detection 참조를 거부한다.

Detection 레코드의 선택적 미제공 정책은 보존한다. 제공된 경우에는 참조가 Incident membership을 벗어나지 않아야 한다. 기존 Scenario B producer, storage mapper와 replay ID 알고리즘을 변경하지 않는다.

회귀는 explicit ID를 가진 canonical/storage Incident의 정확한 동등성, optional HTTP pair, JSON Schema, DB에 접속하지 않는 Backend prepare 및 잘못된 membership을 검사한다.

### 세부 구현 및 입력 계약 (당시 기록)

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

위 CI는 해당 PR의 정확한 head에 대한 결과이다. 실제 Lab 또는 팀 공용 DB에서 재실행한 결과가 아니다.

## 5. Deliverables

- [`README.md`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/eb5fb5a78b758322d97b864098bb7162eb1937e0/README.md) (modified)
- [`detection-correlation/detection_engine/incident_contract_mapper.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/eb5fb5a78b758322d97b864098bb7162eb1937e0/detection-correlation/detection_engine/incident_contract_mapper.py) (modified)
- [`detection-correlation/tests/test_incident_contract_mapper.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/eb5fb5a78b758322d97b864098bb7162eb1937e0/detection-correlation/tests/test_incident_contract_mapper.py) (modified)
- [`detection-correlation/tests/test_scenario_b_mapper_compatibility.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/eb5fb5a78b758322d97b864098bb7162eb1937e0/detection-correlation/tests/test_scenario_b_mapper_compatibility.py) (added)
- [PR #115 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/115/files)
- [Development Log Index](../../progress/README.md)

## 6. Issues & Limitations

일반 label 기반 chain Reason ID 정책은 변경하지 않았고 실제 DB 저장과 실제 원본 근거 검토는 별도다.

## 7. Next Steps & Dependencies

전체 후보 구성 실패의 집계 진단과 분석·평가 Workflow를 연결한다.

## 8. References

- [PR #115 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/115)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/eb5fb5a78b758322d97b864098bb7162eb1937e0)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/incident-mapper-compatibility.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

