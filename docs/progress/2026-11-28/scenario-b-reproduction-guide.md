# Phase 07-I — 설치·실행 재현성 검토

2026-11-28 KST. #159 `113b4389719fd15e7976d8b82191d0123e8fe7bd` CI 3종/6 jobs 성공: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194739) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194901) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194915). main `75a3382ca7e3db9b0001625a2a921ff3a826447d` 대비 ahead 67/behind 0. 정확한 workflow, job logs, package-lock, requirements, module README, API dependency/proxy, CI-only seed guard 확인.

- [설치 및 실행 재현 가이드](../../reproduction-guide.md) 작성: Sample-only, no-DB tests, existing CI disposable E2E, approved real DB/Lab 네 가지 경로 분리.
- Node 24.22.3/npm 11.19.1, Python 3.11.18, PG16.16, Frontend lockfile 및 주요 Python 설치 관측값 기록. Python 의존성 범위 변경 없음.
- #159 Detection 608 + 11 + 8 tests, Backend 64 passed/1 warning, Frontend 68 passed/0 failed, lint 3 warnings/0 errors, build success. Known state-in-effect warnings 3개와 별도 manual review 기록.
- Main/모듈 README/기술 문서 색인/시연 계획에 최신 안내 추가, 이전 개발 기록 유지. Frontend 담당자 추가 Dashboard 작업 및 코드 변경 없음. CI-only guard를 로컬에서 우회하지 않음.
- 새 PC, Windows, Codespaces에서 직접 실행하지 않았음. CI 재실행을 새 로컬 검증으로 주장하지 않음. 새 Markdown-only PR CI는 별도 확인; 팀 DB/AWS/main/기존 PR 변경 없음. 운영 공개 및 실제 Scenario B/independent labels 미완료.

## #160 exact head follow-up

`92fad5d97d446f6f21718ebee9500b2558e7295c`: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543015): completed/success · [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543153): completed/success · [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032542981): completed/success. [시연 실행서](../../evaluation/scenario-b-demo-runbook.md) 후속. 실제 로컬 실행/승인 여부와 CI 상태는 구별한다.
