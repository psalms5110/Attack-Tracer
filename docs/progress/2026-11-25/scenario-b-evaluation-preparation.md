# Development Log — Scenario B Evaluation Preparation

2026-11-25 KST / Detection & Correlation / [PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107)

[PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107) (`09911f4`, #106 기반)에서 평가 JSON schema 1.1을 추가해 DET-001–004, CORR-RECON-WEB, CORR-WEB-HOST, CORR-HOST-OUTBOUND, SCENARIO-B-COMPLETE를 각각 집계한다. 1.0 계약은 그대로 유지. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705124): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45619705074): success. #106 PG/Chromium 조회: Disposable PostgreSQL, Repository and FastAPI: success; Chromium browser + Vite + FastAPI + disposable PostgreSQL: success. 독립 Ground Truth와 판정 기회 목록이 필요하며 실측·정확도 수치·공용 DB 변경 없음.

- Added schema 1.1 evaluation targets, preserving schema 1.0 exact target set and report version.
- Added synthetic regression checks for all eight targets, compatibility, FP/FN/TN, exclusions, malformed version and CLI.
- Prepared actual Lab handoff and private label/command templates in [Scenario B Lab Handoff](../../evaluation/scenario-b-lab-handoff.md).
- No real evidence or labels obtained, no actual performance values or DB writes. New CI must pass before declaring implementation verified.
