# Development Log — Scenario B Multi-Run Evaluation

2026-11-25 KST / Detection & Correlation / [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113)

#111 Detection 및 PostgreSQL/API/Chromium 최종 CI 성공. [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113) (`fcbc8c7`, #111 기반)에 2–100개 독립 Run의 재실행 기반 평가와 대상별 혼동행렬 합산을 추가했다. 중복 Run/Event/raw_ref 및 합성·실측 자료 혼합을 거부하고 미대응 예측이 있는 Run이 포함되면 해당 대상의 합산 metrics를 보류한다. 신규 CI: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273832): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45628273949): in_progress. 실제 Lab 자료·정답·실측 성능 미확보.

Added per-Run independent replay and pooled per-target metrics, conservative duplicate checks, coverage withholding and private file bundle CLI. Shared count-based metrics calculation retains the old single-case contract. [Technical contract](../../evaluation/scenario-b-multi-run-evaluation.md). Main #112 mapper files unchanged. Actual Lab experiment, ground truth, feature merge and DB application not performed.
