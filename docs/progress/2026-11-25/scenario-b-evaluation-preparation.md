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

전체 Scenario B의 탐지 및 관계·사건 단위 평가 대상을 명시적으로 관리한다.

## 3. Work Performed

기존 평가 대상과 호환되는 versioned full Scenario B 평가 계약 및 실제 인수 절차를 정리했다. 판정 불가능한 기회와 정상/비정상 label을 구분한다.

2026-11-25 KST / Detection & Correlation / [PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107)

[PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107) (`09911f4`, #106 기반)에서 평가 JSON schema 1.1을 추가해 DET-001–004, CORR-RECON-WEB, CORR-WEB-HOST, CORR-HOST-OUTBOUND, SCENARIO-B-COMPLETE를 각각 집계한다. 1.0 계약은 그대로 유지. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705124): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705074): success. #106 PG/Chromium 조회: Disposable PostgreSQL, Repository and FastAPI: success; Chromium browser + Vite + FastAPI + disposable PostgreSQL: success. 독립 Ground Truth와 판정 기회 목록이 필요하며 실측·정확도 수치·공용 DB 변경 없음.

- Added schema 1.1 evaluation targets, preserving schema 1.0 exact target set and report version.
- Added synthetic regression checks for all eight targets, compatibility, FP/FN/TN, exclusions, malformed version and CLI.
- Prepared actual Lab handoff and private label/command templates in [Scenario B Lab Handoff](../../evaluation/scenario-b-lab-handoff.md).
- No real evidence or labels obtained, no actual performance values or DB writes. New CI must pass before declaring implementation verified.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Detection Correlation Unit and Contract Tests | [Run 45619705074](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705074) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 45619705124](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705124) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #107 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107/files) — 실제 구현·회귀·문서 변경 범위.
- [Development Log Index](../README.md).

## 6. Issues & Limitations

정답 데이터가 확보되기 전까지 Precision/Recall/F1 등 실제 정확도는 확정하지 않는다.

## 7. Next Steps & Dependencies

검토 CSV 및 실제 판정 기회 입력을 지원한다.

## 8. References

- [PR #107 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/09911f46b7ce867048fea41f14908e46e0661068)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-25/scenario-b-evaluation-preparation.md)
- [공통 기록 기준](../TEMPLATE.md) · [Release Readiness](../../release-readiness.md)

