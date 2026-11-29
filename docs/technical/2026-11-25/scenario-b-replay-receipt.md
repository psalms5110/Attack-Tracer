# Development Log — 2026-11-25 저장된 분석 결과 재실행 검증 및 snapshot receipt

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation |
| Task | 저장된 분석 결과 재실행 검증 및 snapshot receipt |
| Status | Completed (해당 head CI 2종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #110](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110) · [`b6a680b`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/b6a680be611828beda2c21a29c2fd2b8da1ebd5e) |
| Base | `feat/reviewed-evaluation-csv-20261125` |

> 2026-11-29 이력 정리. 4절의 head별 CI는 재조회 결과다. 기존 상세 기록의 당시 상태 및 과거 head 검증과 구분한다.

## 2. Objective

저장된 offline 분석 보고서가 정확한 reviewed Event 입력과 review, 기록된 detected_at으로 재생성되는지 검증한다.

## 3. Work Performed

원래 detector와 correlation/incident/path 구현을 다시 실행하여 canonical JSON을 비교한다. Python의 느슨한 값 비교 대신 canonical 표현을 사용하며 입력 순서 차이에 대해 정규화된 snapshot 기준을 유지한다.

private aggregate receipt에는 source/rule별 집계, 후보 membership·그래프 규모 또는 null, 정렬된 Event snapshot·review·report의 SHA-256이 포함된다. 별도로 보존한 expected receipt를 제공하면 이후 변경을 검출할 수 있다. 완전 후보가 없는 no_complete_candidate도 검증 가능한 결과이며 benign 판정을 의미하지 않는다.

회귀는 완전/불완전 preview, 순서 불변성, 변조 및 membership 불일치 거부, CLI 및 오류 메시지의 비공개 정보 보호를 다룬다. DB/API/UI는 변경하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45623357370](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357370) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 45623357270](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45623357270) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

위 CI는 해당 PR의 정확한 head에 대한 결과이다. 실제 Lab 또는 팀 공용 DB에서 재실행한 결과가 아니다.

## 5. Deliverables

- [`detection-correlation/detection_engine/scenario_b_replay.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/b6a680be611828beda2c21a29c2fd2b8da1ebd5e/detection-correlation/detection_engine/scenario_b_replay.py) (added)
- [`detection-correlation/tests/test_scenario_b_replay.py`](https://github.com/psalms5110/2026-fall-semester-capstone/blob/b6a680be611828beda2c21a29c2fd2b8da1ebd5e/detection-correlation/tests/test_scenario_b_replay.py) (added)
- [PR #110 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110/files)
- [Development Log Index](../../progress/README.md)

## 6. Issues & Limitations

receipt는 지정된 snapshot의 재현 일치 여부를 확인하는 도구이며 원본 인증, 과거에 실제로 실행되었다는 증명, 완전한 수집 또는 review 진위의 증명이 아니다.

## 7. Next Steps & Dependencies

독립 label을 한 Run의 replay 검증된 예측과 정확히 대응시킨다.

## 8. References

- [PR #110 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/b6a680be611828beda2c21a29c2fd2b8da1ebd5e)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-replay-receipt.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

- [관련 기술 계약: scenario-b-replay-receipt.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-replay-receipt.md)

