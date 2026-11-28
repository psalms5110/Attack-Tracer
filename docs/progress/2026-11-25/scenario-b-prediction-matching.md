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

독립 검토자가 정의한 판정 기회와 엔진 예측을 정확히 대조한다.

## 3. Work Performed

Run 및 target별 정확한 기회 참조, 재실행 검증 및 중복·누락·불일치 입력 거부로 예측을 매핑한다. 정답은 엔진 출력에서 자동 생성하지 않는다.

2026-11-25 KST / Detection & Correlation / [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111)

#110 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111) (`4c74f7f`, #110 기반)에 독립 레이블과 재실행 검증된 Event 기회별 예측을 정확히 대조하는 8개 대상 평가 기능을 추가했다. 미대응 출력이 있는 대상의 metrics는 보류한다. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151515): queued; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151548): success. 실제 Ground Truth·실측·정확도는 미확보.

Added exact observed-event opportunity matching, per-target prediction coverage and metric withholding. Reuses replay verification and existing evaluation 1.1. Independent labels remain externally reviewed. [Technical contract](../../evaluation/scenario-b-prediction-matching.md). No real data, measured performance, DB/API/UI changes or main feature merge.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45624151548](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151548) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45624151515](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151515) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #111 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../README.md).

## 6. Issues & Limitations

실제 독립 Ground Truth가 없는 경우 정확도는 확정할 수 없다.

## 7. Next Steps & Dependencies

검증된 서로 다른 Run을 합산하는 평가 경로를 추가한다.

## 8. References

- [PR #111 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/4c74f7f1d22f07eb8ac508167c4896aa01ff8976)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-prediction-matching.md)
- [공통 기록 기준](../TEMPLATE.md) · [Release Readiness](../../release-readiness.md)

