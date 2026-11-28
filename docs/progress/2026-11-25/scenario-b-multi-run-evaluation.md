# Development Log — 2026-11-25 독립 Run 재실행 및 평가 합산

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 독립 Run 재실행 및 평가 합산 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113) · [`fcbc8c7`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/fcbc8c73df60603602f3cc200cabdbdfc2501c72) |
| Base | `feat/scenario-b-prediction-matching-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

서로 독립적인 Run의 평가 결과를 재실행 검증 후 합산하되 원본과 평가 기회가 섞이지 않게 한다.

## 3. Work Performed

Run별 분석·예측·labels의 정확한 대응과 중복/충돌 경계를 검증하고 합산 가능한 평가 집계를 구성한다. 독립 Run을 하나의 사건으로 결합하지 않는다.

2026-11-25 KST / Detection & Correlation / [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113)

#111 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113) (`fcbc8c7`, #111 기반)에 2–100개 독립 Run의 재실행 기반 평가와 대상별 혼동행렬 합산을 추가했다. 중복 Run/Event/raw_ref 및 합성·실측 자료 혼합을 거부하고 미대응 예측이 있는 Run이 포함되면 해당 대상의 합산 metrics를 보류한다. 신규 CI: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273832): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273949): in_progress. 실제 Lab 자료·정답·실측 성능 미확보.

Added per-Run independent replay and pooled per-target metrics, conservative duplicate checks, coverage withholding and private file bundle CLI. Shared count-based metrics calculation retains the old single-case contract. [Technical contract](../../evaluation/scenario-b-multi-run-evaluation.md). Main #112 mapper files unchanged. Actual Lab experiment, ground truth, feature merge and DB application not performed.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45628273832](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273832) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45628273949](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273949) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #113 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../README.md).

## 6. Issues & Limitations

합산된 합성 평가 결과는 실제 성능 수치가 아니며 기존 서로 다른 실측 자료를 임의 연결하지 않는다.

## 7. Next Steps & Dependencies

최신 main 기반 통합 후보에 평가 도구를 반영하고 실제 판정 기회를 확보한다.

## 8. References

- [PR #113 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/fcbc8c73df60603602f3cc200cabdbdfc2501c72)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-multi-run-evaluation.md)
- [공통 기록 기준](../TEMPLATE.md) · [Release Readiness](../../release-readiness.md)

