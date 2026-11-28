# Development Log — 2026-11-25 검토 CSV 직접 평가 및 기존 Lab 자료 재사용 검토

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 검토 CSV 직접 평가 및 기존 Lab 자료 재사용 검토 |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108) · [`ebeff79`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ebeff7900c2a95c188b2cd9ce4dc1b3c2937b7c5) |
| Base | `feat/scenario-b-evaluation-targets-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

검토된 private CSV 레이블을 기존 평가 계산기로 연결하고 평가 자료 재사용 경계를 정한다.

## 3. Work Performed

엄격한 CSV 입력 검증, case/target별 평가 구조 및 제외 처리, 기존 지표 함수 재사용을 제공한다. 기존 과거 step 단위 자료와 case 단위 평가를 구분한다.

2026-11-25 KST / Detection & Correlation / [PR #108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108)

#107 최종 CI 통과. #108에 reviewed CSV 직접 집계 CLI와 회귀 테스트를 추가했다. 기존 1.1 JSON 평가 계산을 재사용하고 리뷰 문맥은 출력하지 않는다. 새 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076539): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076718): success.

[실측 자료 재사용 검토](../../evaluation/lab-dataset-reuse-review.md), [빈 CSV 양식](../../evaluation/reviewed-evaluation-template.csv) 및 실행법을 main 문서로 추가했다. 기존 Lab 자료의 형식과 한계를 확인했으며 실제 원본 검토·측정·DB 적용은 수행하지 않았다. 신규 기능은 Draft, 팀 승인 전 병합하지 않는다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45622076718](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076718) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45622076539](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076539) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #108 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../README.md).

## 6. Issues & Limitations

과거 보고서 수치를 현행 규칙 정확도로 사용하지 않는다. 실제 독립 정답과 판정 기회가 필요하다.

## 7. Next Steps & Dependencies

분석 replay와 snapshot receipt를 검증하고 예측 대조로 연결한다.

## 8. References

- [PR #108 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ebeff7900c2a95c188b2cd9ce4dc1b3c2937b7c5)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/reviewed-evaluation-csv.md)
- [공통 기록 기준](../TEMPLATE.md) · [Release Readiness](../../release-readiness.md)

