# Development Log — 2026-11-25

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 |
| Author | somm3122 |
| Work Area | Shared |
| Task | Ephemeral PostgreSQL → FastAPI → Chromium Browser CI 재검증 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [Commit 1dacd74](https://github.com/psalms5110/2026-fall-semester-capstone/commit/1dacd74c397e9193b1a8d847c271a6c9563c70d2) |

## 2. Objective

이전 Ephemeral PostgreSQL to FastAPI Integration CI에서 Chromium 브라우저 테스트가 실제 UI 라우팅 변경 이후에도 이전 Dashboard 경로와 요소를 검사하여 실패했다.

수정된 Events 페이지 기준 E2E 테스트가 최신 main에서 정상적으로 동작하는지 확인하고, 일회용 PostgreSQL부터 FastAPI 및 Chromium 브라우저까지의 통합 검증 결과를 기록한다.

## 3. Work Performed

- 최신 원격 main 변경 사항을 로컬 main에 fast-forward로 반영했다.
- 기존 E2E 테스트가 실제 Events 목록 페이지(`/events`)를 대상으로 검사하도록 수정된 내용을 확인했다.
- Mock Events 기본 표시, 명시적 Local API 전환, 페이지네이션, 필터, 빈 결과, API 오류 및 재시도 검증 항목을 확인했다.
- GitHub Actions의 `Ephemeral PostgreSQL to FastAPI Integration` 워크플로를 `main` 브랜치에서 수동 실행했다.
- 실행 정보:
  - Workflow: Ephemeral PostgreSQL to FastAPI Integration
  - Run: #54
  - Run ID: `45516564645`
  - Commit: `1dacd74c397e9193b1a8d847c271a6c9563c70d2`
  - Branch: `main`
  - Trigger: workflow_dispatch
  - Duration: 2m 4s

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Disposable PostgreSQL, Repository and FastAPI | GitHub Actions Run #54 | Passed |
| Chromium browser + Vite + FastAPI + disposable PostgreSQL | GitHub Actions Run #54 | Passed |
| Mock Events 기본 표시 및 자동 API 요청 방지 | Chromium E2E | Passed |
| 실제 Events API 조회 및 페이지네이션 | Chromium E2E | Passed |
| Source Type 및 UTC·Source IP 복합 필터 | Chromium E2E | Passed |
| 빈 결과 처리 및 Mock 데이터 대체 방지 | Chromium E2E | Passed |
| API 오류 표시 및 재시도 | Chromium E2E | Passed |
| 실제 Lab Scenario B 원본 증거 연속 재현 | 본 CI 범위 외 | Not Tested |

실행 결과: **Success**

GitHub Actions 실행:
[Ephemeral PostgreSQL to FastAPI Integration #54](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45516564645)

## 5. Deliverables

- CI 워크플로: `.github/workflows/ephemeral-postgres-api.yml`
- Chromium E2E 테스트: `frontend/e2e/ci-events-browser.mjs`
- 검증 실행 결과: GitHub Actions Run #54
- 개발 기록: `docs/progress/2026-11-25/ephemeral-postgres-api-ci-verification.md`
- Commit: `1dacd74`

## 6. Issues & Limitations

- Issue: 기존 Chromium E2E 테스트가 Dashboard에 남아 있지 않은 Events UI 요소를 검사하여 timeout이 발생했다.
- Resolution: 실제 Events 목록 페이지(`/events`)와 현재 UI 요소에 맞춰 테스트 경로 및 선택자를 수정했다.
- Limitation: 이번 검증은 GitHub Actions의 일회용 PostgreSQL과 합성 테스트 데이터를 이용한 통합 검증이다. 실제 Lab 원본 로그 및 전체 Scenario B의 연속 재현을 증명하지 않는다.
- Warning: `actions/setup-node@v4` 실행 과정에서 Node.js 20 deprecation 경고가 발생했다. 이번 실행의 실패 원인은 아니며 CI는 정상 성공했다.

## 7. Next Steps & Dependencies

- 다음 작업: Backend/Data Phase 9의 남은 Evidence 원본 추적성 및 실제 원본 증거 검증 상태를 별도로 확인한다.
- 다른 담당 영역에 필요한 전달 사항: Events 라우팅 기준 Chromium E2E 통합 검증 성공 결과 공유.
- 선행 조건 또는 차단 요인: 실제 Lab 원본 증거 및 전체 Scenario B 검증은 별도 확인이 필요하다.

## 8. References

- [GitHub Actions Workflow](https://github.com/psalms5110/2026-fall-semester-capstone/actions/workflows/ephemeral-postgres-api.yml)
- [GitHub Actions Run #54](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45516564645)
- [Commit 1dacd74](https://github.com/psalms5110/2026-fall-semester-capstone/commit/1dacd74c397e9193b1a8d847c271a6c9563c70d2)
