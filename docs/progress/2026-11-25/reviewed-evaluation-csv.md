# Development Log — Reviewed Evaluation CSV

2026-11-25 KST / Detection & Correlation / [PR #108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108)

#107 최종 CI 통과. #108에 reviewed CSV 직접 집계 CLI와 회귀 테스트를 추가했다. 기존 1.1 JSON 평가 계산을 재사용하고 리뷰 문맥은 출력하지 않는다. 새 CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076539): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45622076718): success.

[실측 자료 재사용 검토](../../evaluation/lab-dataset-reuse-review.md), [빈 CSV 양식](../../evaluation/reviewed-evaluation-template.csv) 및 실행법을 main 문서로 추가했다. 기존 Lab 자료의 형식과 한계를 확인했으며 실제 원본 검토·측정·DB 적용은 수행하지 않았다. 신규 기능은 Draft, 팀 승인 전 병합하지 않는다.
