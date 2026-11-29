# Development Log — 2026-11-25 평가 대상 확장 및 실측 인수 절차

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 평가 대상 확장 및 실측 인수 절차 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107) · [`09911f4`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/09911f46b7ce867048fea41f14908e46e0661068) |
| Base | `integration/scenario-b-final-review-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

초기 평가기에서 지원하던 제한된 대상을 전체 Scenario B의 단계별 평가 계약으로 확장한다. 실제 평가 데이터가 없어도 평가 형식과 계산기를 합성 입력으로 검증할 수 있도록 하되, 실측 정확도와 분리한다.

## 3. Work Performed

평가 report schema 1.1에 아래 여덟 target을 등록한다.

| 범위 | 평가 대상 |
| --- | --- |
| Detection | DET-001, DET-002, DET-003, DET-004 |
| Correlation | CORR-RECON-WEB, CORR-WEB-HOST, CORR-HOST-OUTBOUND |
| Incident | SCENARIO-B-COMPLETE |

각 target은 별도의 confusion matrix와 판정 기회를 가진다. 동일 case ID는 서로 다른 target에서 사용할 수 있으나 같은 target 내 중복은 허용하지 않는다. 검토 제외 항목은 TP/FP/FN/TN 및 지표 분모에서 제외한다. 1.0 보고서의 지원 대상·출력·검증 정책은 그대로 보존한다.

테스트는 1.0 호환성, 여덟 대상, FP/FN/TN, 제외 항목, 잘못된 version, 민감한 입력 비노출 및 CLI를 다룬다. 정상 label이나 예측을 자동으로 생성하지 않으며 Detection/DB/API/UI는 변경하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45619705074](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705074) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45619705124](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705124) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

위 CI는 해당 PR의 정확한 head에 대한 결과이다. 실제 Lab 또는 팀 공용 DB에서 재실행한 결과가 아니다.

## 5. Deliverables

- [`detection-correlation/detection_engine/evaluation_report.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/09911f46b7ce867048fea41f14908e46e0661068/detection-correlation/detection_engine/evaluation_report.py) (modified)
- [`detection-correlation/tests/test_evaluation_report.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/09911f46b7ce867048fea41f14908e46e0661068/detection-correlation/tests/test_evaluation_report.py) (modified)
- [PR #107 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107/files)
- [Development Log Index](../../progress/README.md)

## 6. Issues & Limitations

실제 독립 label 및 관측 기회의 완전성은 아직 검증하지 않았다. 합성 테스트 통과를 실제 Precision/Recall/F1 또는 침해 성공 판단으로 확대하지 않는다.

## 7. Next Steps & Dependencies

검토자에게 실제 Case ID·target·판정 근거 및 제외 사유를 인수받고 CSV 입력을 기존 계산기에 연결한다.

## 8. References

- [PR #107 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/09911f46b7ce867048fea41f14908e46e0661068)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-evaluation-preparation.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

- [관련 기술 계약: scenario-b-lab-handoff.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-lab-handoff.md)

