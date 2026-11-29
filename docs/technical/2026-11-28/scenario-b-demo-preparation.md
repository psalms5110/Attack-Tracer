# Development Log — 2026-11-28 안정화 Phase 07-J: 최종 시연 실행서

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | L_kkkxn |
| Work Area | Shared Integration / Documentation |
| Task | 안정화 Phase 07-J: 최종 시연 실행서 |
| Status | Completed (문서 작성; 별도 PR CI 기록 없음·팀 검토 대기) |
| Related Issue | N/A |
| Related PR / Commit | [PR #161](https://github.com/psalms5110/2026-fall-semester-capstone/pull/161) · [`9c9fb35`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/9c9fb353aba9e9759d75293f1bd6d9433ee86bad) |
| Base | `docs/scenario-b-reproduction-20261128` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

최종 시연을 재현 가능한 순서와 중단 조건으로 정리한다.

## 3. Work Performed

후보 SHA, 격리 DB/API/UI, 합성·부분 실측·실제 전체 Run의 구분과 증거 부족 시 대체 시연 기준을 기록했다.

2026-11-28 KST. #159 exact head 3 workflows/6 jobs success. #160 `92fad5d97d446f6f21718ebee9500b2558e7295c`: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543015): completed/success · [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543153): completed/success · [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032542981): completed/success. main 기준 누락 없는 문서 후속. No new field experiment or live browser session.

- [최종 시연 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-demo-runbook.md) 신규: 10분 제안, Sample/Offline synthetic/Integrated synthetic/Field partial/Field complete 구분, 실제 UI 클릭 순서와 판정 기준, 좁은 no-DB 회귀 실행법, 성능 및 실측 근거, 실패 대체 절차, 빈 리허설 기록.
- Exact sources: RAW/Mapping tests, CI fixture seeds, Chromium tests, UI components, 실제 부분 검증 기록 및 paired performance 기록. RAW 5 detections vs Incident 4, same-process 8/direct-child 9 normalized Events, shared 7/4/3 membership 구분. Graph totals는 fixture별 기대값 사용.
- 기존 #159 CI는 실제 disposable PG/API/Chromium이지만 live demo URL이나 screenshot artifact는 아니다. 승인된 별도 시연 DB 필요. CI-only seed guard 변경 금지.
- README, evaluation/demo plan, reproduction guide, consolidated validation, RC, technical index 및 progress 문서에 연결. 기존 발표/실험 기록 보존.
- 10분은 제안이며 발표 시간 확정/리허설/시연용 DB 준비는 미수행. 로컬 명령 조합 미실행. Frontend Dashboard 추가 작업, 코드/의존성/SQL/workflow, AWS/공용 DB/main 변경 없음. 신규 문서 PR CI 및 담당자 승인 별도.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| PR-triggered workflow | 조회한 실행 목록에 별도 기록 없음 | Not Tested / 확인 불가 |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #161 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/161/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

실제 리허설과 단일 전체 Run·팀 승인은 미완료다.

## 7. Next Steps & Dependencies

실제 리허설 후 승인된 데이터와 시연 환경을 확정한다.

## 8. References

- [PR #161 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/161)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/9c9fb353aba9e9759d75293f1bd6d9433ee86bad)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-28/scenario-b-demo-preparation.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

