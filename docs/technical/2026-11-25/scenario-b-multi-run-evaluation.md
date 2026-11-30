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

서로 독립적으로 보존된 Run의 평가 결과를 합산하되 원본 참조와 기회 집합이 중복되거나 혼합되지 않게 한다.

## 3. Work Performed

2~100개 명시적 private Run bundle을 #111 방식으로 각각 재실행·평가한다. 중복 Run ID, 겹치는 Event ID/raw_ref snapshot 및 synthetic/lab_reviewed dataset 혼합은 거부한다.

합산은 비율의 산술 평균이 아니라 target별 count 합을 사용한다. 예를 들어 pooled precision = ΣTP / (ΣTP + ΣFP)이다. Recall·F1 등의 지표도 합산 count에서 계산하며, 제외 항목을 분모에 추가하지 않는다. 어느 한 Run에 대응되지 않은 출력이 있으면 해당 target의 pooled metrics를 보류한다. Run별 집계 보고서는 입력 순서로 식별하고 비공개 identity는 노출하지 않는다.

기존 binary evaluator와 검증된 count 기반 산식을 공유하되 기존 보고서 형식을 보존한다. 합성 회귀는 불균등 표본 크기, coverage 보류, 제외, 중복/혼합 입력, receipt mismatch 및 CLI를 검사한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45628273832](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273832) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45628273949](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273949) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

위 CI는 해당 PR의 정확한 head에 대한 결과이다. 실제 Lab 또는 팀 공용 DB에서 재실행한 결과가 아니다.

## 5. Deliverables

- [`detection-correlation/detection_engine/evaluation.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/fcbc8c73df60603602f3cc200cabdbdfc2501c72/detection-correlation/detection_engine/evaluation.py) (modified)
- [`detection-correlation/detection_engine/scenario_b_multi_run.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/fcbc8c73df60603602f3cc200cabdbdfc2501c72/detection-correlation/detection_engine/scenario_b_multi_run.py) (added)
- [`detection-correlation/tests/test_scenario_b_multi_run.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/fcbc8c73df60603602f3cc200cabdbdfc2501c72/detection-correlation/tests/test_scenario_b_multi_run.py) (added)
- [PR #113 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113/files)
- [Development Log Index](../../progress/README.md)

## 6. Issues & Limitations

서로 다른 Run을 합산한다고 하나의 사건으로 연결하지 않는다. 입력의 실제 독립성·판정 정책 동등성·Ground Truth 진위는 별도의 외부 검토가 필요하다.

## 7. Next Steps & Dependencies

실제 독립 Run과 판정 기회 확보 후 별도 평가하고 최신 통합 후보와 연결한다.

## 8. References

- [PR #113 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/fcbc8c73df60603602f3cc200cabdbdfc2501c72)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-multi-run-evaluation.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

- [관련 기술 계약: scenario-b-multi-run-evaluation.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-multi-run-evaluation.md)

