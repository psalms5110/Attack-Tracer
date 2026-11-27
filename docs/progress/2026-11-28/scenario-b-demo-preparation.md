# Phase 07-J — 최종 시연 시나리오 및 판정표 준비

2026-11-28 KST. #159 exact head 3 workflows/6 jobs success. #160 `92fad5d97d446f6f21718ebee9500b2558e7295c`: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543015): completed/success · [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543153): completed/success · [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032542981): completed/success. main 기준 누락 없는 문서 후속. No new field experiment or live browser session.

- [최종 시연 실행서](../../evaluation/scenario-b-demo-runbook.md) 신규: 10분 제안, Sample/Offline synthetic/Integrated synthetic/Field partial/Field complete 구분, 실제 UI 클릭 순서와 판정 기준, 좁은 no-DB 회귀 실행법, 성능 및 실측 근거, 실패 대체 절차, 빈 리허설 기록.
- Exact sources: RAW/Mapping tests, CI fixture seeds, Chromium tests, UI components, 실제 부분 검증 기록 및 paired performance 기록. RAW 5 detections vs Incident 4, same-process 8/direct-child 9 normalized Events, shared 7/4/3 membership 구분. Graph totals는 fixture별 기대값 사용.
- 기존 #159 CI는 실제 disposable PG/API/Chromium이지만 live demo URL이나 screenshot artifact는 아니다. 승인된 별도 시연 DB 필요. CI-only seed guard 변경 금지.
- README, evaluation/demo plan, reproduction guide, consolidated validation, RC, technical index 및 progress 문서에 연결. 기존 발표/실험 기록 보존.
- 10분은 제안이며 발표 시간 확정/리허설/시연용 DB 준비는 미수행. 로컬 명령 조합 미실행. Frontend Dashboard 추가 작업, 코드/의존성/SQL/workflow, AWS/공용 DB/main 변경 없음. 신규 문서 PR CI 및 담당자 승인 별도.
