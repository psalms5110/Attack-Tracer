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

기존 13열 검토 case worksheet를 JSON으로 수동 변환하지 않고 평가할 수 있게 하고, 실제 레이블과 과거 step 기반 자료의 차이를 명확히 한다.

## 3. Work Performed

표준 라이브러리 CSV adapter가 UTF-8/BOM, 정확한 header·row 폭, true/false label, dataset kind, review metadata와 exclusion 조건을 검사한다. 기존 schema 1.1 집계 함수를 재사용하고 입력 크기 제한을 적용한다.

기존 expected_label의 임의 변환이나 예측 자동 생성은 지원하지 않는다. CLI는 비공개 파일 또는 stdin을 받으며 오류는 일반화하고 결과에 case ID 및 비공개 문맥을 출력하지 않는다.

회귀는 JSON 보고서와의 정확한 동등성, 잘못된/중복/legacy/미검토 입력 거부, BOM/CRLF 및 비노출을 검사한다. 원본 CSV의 데이터 자체를 변경하지 않는다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45622076718](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076718) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45622076539](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076539) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

위 CI는 해당 PR의 정확한 head에 대한 결과이다. 실제 Lab 또는 팀 공용 DB에서 재실행한 결과가 아니다.

## 5. Deliverables

- [`detection-correlation/detection_engine/evaluation_csv.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/ebeff7900c2a95c188b2cd9ce4dc1b3c2937b7c5/detection-correlation/detection_engine/evaluation_csv.py) (added)
- [`detection-correlation/tests/test_evaluation_csv.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/ebeff7900c2a95c188b2cd9ce4dc1b3c2937b7c5/detection-correlation/tests/test_evaluation_csv.py) (added)
- [PR #108 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108/files)
- [Development Log Index](../../progress/README.md)

## 6. Issues & Limitations

review metadata의 존재는 원본 근거의 진위나 독립 검토를 인증하지 않는다. 실제 reviewed labels가 없으므로 실제 정확도는 N/A이다.

## 7. Next Steps & Dependencies

저장된 분석 결과의 정확한 replay와 receipt 검증을 선행한 뒤 실제 독립 case를 engine prediction과 연결한다.

## 8. References

- [PR #108 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/ebeff7900c2a95c188b2cd9ce4dc1b3c2937b7c5)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/reviewed-evaluation-csv.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

- [관련 기술 계약: lab-dataset-reuse-review.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/lab-dataset-reuse-review.md)
- [관련 기술 계약: reviewed-evaluation-template.csv](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/reviewed-evaluation-template.csv)

