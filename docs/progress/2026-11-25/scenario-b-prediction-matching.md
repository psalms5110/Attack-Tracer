# Development Log — Scenario B Prediction Matching

2026-11-25 KST / Detection & Correlation / [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111)

#110 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111) (`4c74f7f`, #110 기반)에 독립 레이블과 재실행 검증된 Event 기회별 예측을 정확히 대조하는 8개 대상 평가 기능을 추가했다. 미대응 출력이 있는 대상의 metrics는 보류한다. 신규 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151515): queued; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45624151548): success. 실제 Ground Truth·실측·정확도는 미확보.

Added exact observed-event opportunity matching, per-target prediction coverage and metric withholding. Reuses replay verification and existing evaluation 1.1. Independent labels remain externally reviewed. [Technical contract](../../evaluation/scenario-b-prediction-matching.md). No real data, measured performance, DB/API/UI changes or main feature merge.
