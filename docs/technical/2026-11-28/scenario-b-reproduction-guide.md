# Development Log — 2026-11-28 안정화 Phase 07-I: 설치·실행 재현성 검토

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | L_kkkxn |
| Work Area | Shared Integration / Documentation |
| Task | 안정화 Phase 07-I: 설치·실행 재현성 검토 |
| Status | Completed (해당 head CI 3종 Passed; main 미병합) |
| Related Issue | N/A |
| Related PR / Commit | [PR #160](https://github.com/psalms5110/2026-fall-semester-capstone/pull/160) · [`92fad5d`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/92fad5d97d446f6f21718ebee9500b2558e7295c) |
| Base | `release/scenario-b-v05-final-review-20261128` |

> 2026-11-29 이력 정리. 아래 4절의 head별 CI는 재조회 결과이며, 다른 head의 성공이나 실제 실측·팀 승인을 뜻하지 않는다. 기존 상세 기록의 작성 당시 상태와 구분한다.

## 2. Objective

격리 환경에서 설치·실행·자동화 검증을 재현할 수 있는 기준을 만든다.

## 3. Work Performed

설치 의존성, 환경 설정, 계약·단위·CI 검증, 운영/공용 DB와의 분리 조건을 문서화했다.

2026-11-28 KST. #159 `113b4389719fd15e7976d8b82191d0123e8fe7bd` CI 3종/6 jobs 성공: [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194739) · [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194901) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46027194915). main `75a3382ca7e3db9b0001625a2a921ff3a826447d` 대비 ahead 67/behind 0. 정확한 workflow, job logs, package-lock, requirements, module README, API dependency/proxy, CI-only seed guard 확인.

- [설치 및 실행 재현 가이드](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/reproduction-guide.md) 작성: Sample-only, no-DB tests, existing CI disposable E2E, approved real DB/Lab 네 가지 경로 분리.
- Node 24.22.3/npm 11.19.1, Python 3.11.18, PG16.16, Frontend lockfile 및 주요 Python 설치 관측값 기록. Python 의존성 범위 변경 없음.
- #159 Detection 608 + 11 + 8 tests, Backend 64 passed/1 warning, Frontend 68 passed/0 failed, lint 3 warnings/0 errors, build success. Known state-in-effect warnings 3개와 별도 manual review 기록.
- Main/모듈 README/기술 문서 색인/시연 계획에 최신 안내 추가, 이전 개발 기록 유지. Frontend 담당자 추가 Dashboard 작업 및 코드 변경 없음. CI-only guard를 로컬에서 우회하지 않음.
- 새 PC, Windows, Codespaces에서 직접 실행하지 않았음. CI 재실행을 새 로컬 검증으로 주장하지 않음. 새 Markdown-only PR CI는 별도 확인; 팀 DB/AWS/main/기존 PR 변경 없음. 운영 공개 및 실제 Scenario B/independent labels 미완료.

### #160 exact head follow-up

`92fad5d97d446f6f21718ebee9500b2558e7295c`: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543015): completed/success · [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543153): completed/success · [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032542981): completed/success. [시연 실행서](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/scenario-b-demo-runbook.md) 후속. 실제 로컬 실행/승인 여부와 CI 상태는 구별한다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Frontend and Backend API Quality Checks | [Run 46032543015](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543015) | Passed |
| Detection Correlation Unit and Contract Tests | [Run 46032543153](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032543153) | Passed |
| Ephemeral PostgreSQL to FastAPI Integration | [Run 46032542981](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/46032542981) | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 실측 및 승인된 원본 증거 필요 | Not Tested |

## 5. Deliverables

- [PR #160 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/160/files) — 구현·테스트·문서 변경 범위.
- [Development Log Index](../../progress/README.md).

## 6. Issues & Limitations

문서 작성은 새로운 장비에서 설치 성공을 검증했다는 의미가 아니다.

## 7. Next Steps & Dependencies

승인된 별도 환경에서 가이드대로 실제 재현한다.

## 8. References

- [PR #160 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/160)
- [정확한 구현 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/92fad5d97d446f6f21718ebee9500b2558e7295c)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-28/scenario-b-reproduction-guide.md)
- [공통 기록 기준](../../progress/TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

