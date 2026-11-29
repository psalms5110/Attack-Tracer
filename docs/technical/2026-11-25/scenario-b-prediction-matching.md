# Development Log — 2026-11-25 독립 Ground Truth 및 엔진 예측의 정확한 기회별 대조

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 독립 Ground Truth 및 엔진 예측의 정확한 기회별 대조 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111) · [`4c74f7f`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/4c74f7f1d22f07eb8ac508167c4896aa01ff8976) |
| Base | `feat/scenario-b-replay-receipt-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

독립 검토자가 정의한 실제 관측 기회와 엔진의 replay 검증된 출력을 여덟 평가 대상별로 정확히 대조한다.

## 3. Work Performed

label은 하나의 reviewed Run 및 Event digest에 결합하며 별도 보존 receipt, 정확한 Event membership, 관련 source/category/action 조건을 요구한다. Correlation 기회는 관계 방향과 Event 순서를 보존한다. 완전 Scenario B 후보가 없어도 세 개 관계 gate를 독립적으로 재실행하여 해당 target의 예측을 검증한다.

| 검증 조건 | 처리 |
| --- | --- |
| 독립 case와 실제 출력이 정확하게 대응 | 해당 target의 confusion count에 반영 |
| 중복 기회·Run 밖 참조·임의 삽입 예측 | 입력 거부 |
| 출력이 존재하지만 대응 기회 없음 | unmatched coverage 집계 및 해당 target 지표 보류 |
| 독립 검토에서 제외 | excluded 집계; 분모에 포함하지 않음 |

보고서는 emitted/unmatched/excluded prediction coverage를 함께 제공한다. 누락된 실제 관측을 정상 기회로 생성하지 않고, 동일 요청의 Nginx/Suricata 관측을 자동 병합하지 않는다. 합성 회귀는 여덟 대상, 부분 결과, coverage, label 검증, private CLI를 검사한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45624151548](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151548) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45624151515](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151515) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

위 CI는 해당 PR의 정확한 head에 대한 결과이다. 실제 Lab 또는 팀 공용 DB에서 재실행한 결과가 아니다.

## 5. Deliverables

- [`detection-correlation/detection_engine/scenario_b_prediction.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/4c74f7f1d22f07eb8ac508167c4896aa01ff8976/detection-correlation/detection_engine/scenario_b_prediction.py) (added)
- [`detection-correlation/tests/test_scenario_b_prediction.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/4c74f7f1d22f07eb8ac508167c4896aa01ff8976/detection-correlation/tests/test_scenario_b_prediction.py) (added)
- [PR #111 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111/files)
- [Development Log Index](../../progress/README.md)

## 6. Issues & Limitations

지원하는 정확한 observed Event 기회만 평가한다. 미수집 단계나 arbitrary missing stage, 요청 단위 deduplication, 실제 negative opportunity 완전성 및 review 인증은 지원하지 않는다.

## 7. Next Steps & Dependencies

독립 Run을 별도로 검증한 후 confusion count 합산을 구성한다.

## 8. References

- [PR #111 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/4c74f7f1d22f07eb8ac508167c4896aa01ff8976)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-prediction-matching.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

- [관련 기술 계약: scenario-b-prediction-matching.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-prediction-matching.md)

