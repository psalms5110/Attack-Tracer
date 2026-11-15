# Development Log — 2026-11-15 / Chromium · FastAPI · PostgreSQL E2E

## 기본 정보

| 항목 | 내용 |
| --- | --- |
| 날짜 | 2026-11-15 (KST 기준 착수) |
| 작업 영역 | Team Integration / Frontend · Backend |
| 작업자 | L_kkkxn (팀장 지원), 기존 팀원 구현 보존 |
| 상태 | Completed — 합성 데이터 기반 브라우저 E2E 자동 검증 |
| PR | [#53](https://github.com/psalms5110/2026-fall-semester-capstone/pull/53) |
| 브라우저 CI | [GitHub Actions #43727817180](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43727817180) |

## 목적

PR #52에서 PostgreSQL → SQLAlchemy Repository → FastAPI TestClient까지 검증했다. 하지만 실제 React UI의 `Load local API`, `EventFilter` Apply/Reset, Previous/Next, HTTP 실패 후 Retry는 브라우저와 서버를 연결해 실행한 증거가 없었다. 이미 구현된 컴포넌트나 DB 계약을 변경하지 않고 CI 테스트만 추가했다.

## 변경 파일

- `backend/tests/seed_ci_browser_events.py`: GitHub Actions의 빈 임시 DB에 가공된 Event 25개를 기존 PostgresEventRepository로 저장한다.
- `frontend/e2e/ci-events-browser.mjs`: 실제 Chromium에서 React 화면을 조작하고 조회 결과를 확인하는 자동화.
- `.github/workflows/ephemeral-postgres-api.yml`: 기존 PostgreSQL→API 회귀 Job을 유지하고, 별도의 일회용 PostgreSQL 서비스 및 127.0.0.1에만 바인딩된 Uvicorn·Vite 개발 서버와 Chromium을 사용하는 Browser E2E Job 추가.
- 메인 README·개발 기록: 착수, 검증, 남은 통합 작업을 기재.

Frontend의 기존 `EventFilter.jsx`, `EventTable.jsx`, `EventsApiPreview.jsx`, `DashboardContent.jsx`, Backend의 API/Repository/DB 모델, Lab 자료는 변경하지 않았다. 브라우저 드라이버는 CI에만 설치하고 Frontend 제품 의존성에 추가하지 않았다.

## 실제 검증 기록

| 검증 항목 | 결과 |
| --- | --- |
| Mock 모드 기본값 및 사전 API 호출 0건 | Pass |
| Opt-in 후 25건 중 첫 페이지 20건 표시 | Pass |
| Next/Previous 실제 DB 2페이지 이동 | Pass |
| 기존 EventFilter Source Type 적용 | Pass |
| UTC 시간 + Source Type + Source IP 조합 | Pass |
| 0건 및 Disabled Next | Pass |
| Reset 및 원래 25건 복귀 | Pass |
| HTTP 503 오류 표시·Mock 무단 대체 방지·Retry 복구 | Pass |
| Mock 복귀 후 불필요한 API 호출 없음 및 브라우저 JS 오류 없음 | Pass |
| 기존 PostgreSQL Repository→FastAPI CI | Pass |
| Frontend·Backend 회귀, Lint/Build 및 GitGuardian | Pass |

최초 브라우저 CI에서는 실제 DB 조회와 Previous/Next가 성공한 뒤, 테스트의 `Event Filter` 폼 선택자가 UI의 2단계 상위 컨테이너를 제대로 찾지 못해 Timeout이 발생했다. 팀원의 UI 결함이 아니라 테스트 선택자 오류로 확인해 **E2E 테스트 파일만 최소 수정**했다. 재실행한 [CI #43727817180](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43727817180)에서 전부 통과했고, 기존 API/Frontend 테스트·보안 검사도 성공했다.

## 안전 경계 및 한계

- PostgreSQL 서비스는 GitHub-hosted Runner 실행마다 만들어지는 테스트 인스턴스이며 고정된 임시 DB 이름과 CI 환경 검사를 통해 공유 DB 초기화를 막는다. 결과 확인 후 자동으로 폐기된다.
- 테스트용 Event는 가공된 데이터이며 RECON-001, WEB-001, 실제 Incident나 Scenario B의 증거가 아니다.
- 실제 Uvicorn 네트워크 서버와 Chromium을 사용했지만 **Vite 개발 서버 기반의 CI E2E**이지 프로덕션 번들·배포 HTTPS·사용자 인증/인가·실 AWS Lab 검증은 아니다.
- Events 목록과 필터에 한정된 E2E이며 Detection·Incident·Attack Timeline·Attack Path 화면은 아직 Mock/미검증 경로다.

## 후속 작업

1. 실제로 검증된 단일 Lab Run을 기준으로 Detection/Incident가 DB에 저장되어 API와 브라우저까지 도달하는지를 확인한다.
2. 저장한 Event/Detection/Incident의 원본 증거·Reason 관계가 API 표현에도 유지되는지 검증한다.
3. 브라우저에서 민감정보 비노출·실패 시 상태 처리·인증 요구사항을 별도 통합 테스트로 다룬다.

진행률을 갱신할 때는 단일 Event 조회의 E2E 검증과 Scenario B 전체 Incident 재구성 미검증을 혼동하지 않는다.
