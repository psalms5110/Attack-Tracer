# Development Log — 2026-11-15 / Chromium · FastAPI · PostgreSQL E2E

## 기본 정보

| 항목 | 내용 |
| --- | --- |
| 날짜 | 2026-11-15 (KST 기준 착수) |
| 작업 영역 | Team Integration / Frontend · Backend |
| Author | L_kkkxn |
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

---

## 브라우저 End-to-End 테스트 설계와 실행 조건 (2026-11-16 보강)

### CI가 띄우는 구성요소와 네트워크 범위

`.github/workflows/ephemeral-postgres-api.yml`의 `browser-e2e` Job은 선행 `isolated-db-api`가 성공했을 때 새 임시 PostgreSQL 서비스를 준비한다. 두 Job은 같은 DB를 지속적으로 공유하는 것이 아니라 서로 독립적인 일회용 DB를 사용한다. 외부 서비스가 아닌 같은 CI Runner의 Loopback에서 Uvicorn `127.0.0.1:8000`과 Vite `127.0.0.1:5173`을 기동한다.

```text
Chromium (Playwright)
  ↓ http://127.0.0.1:5173/  [Vite 개발 서버]
  ↓ /api/v1/events?limit=20&offset=0
Vite Proxy → http://127.0.0.1:8000/  [Uvicorn/FastAPI]
  ↓ PostgresEventRepository
임시 PostgreSQL (가공된 25개 Event)
```

### CI 내부에서 실행되는 실제 단계

```bash
# GitHub Actions의 browser-e2e Job에만 적용되는 설명이다.
python backend/tests/seed_ci_browser_events.py

cd frontend
npm ci
npm install --no-save --no-package-lock playwright@1.56.1
npx playwright install --with-deps chromium
# 워크플로가 Uvicorn/Vite를 기동하고 /openapi.json과 /를 확인한 뒤:
node e2e/ci-events-browser.mjs
```

이 명령을 일반 사용자 DB에서 그대로 실행하지 않는다. `seed_ci_browser_events.py`는 GitHub Actions·임시 DB 이름·User·Host 환경 검사를 통과해야 하며 이미 테이블이 있으면 시드 작업을 거부한다. `npm install --no-save --no-package-lock`는 CI 전용 브라우저 드라이버이며 제품 `package.json`에 Playwright 의존성을 추가하지 않는다.

### 브라우저 자동화가 실제로 확인하는 화면 변화

| 동작 | 확인하는 응답/화면 |
| --- | --- |
| 초기 접속 | `Sample Events`·API 요청 0건 |
| `Load local API` | 25건 중 20건 표시, ID `ci_browser_event_25` 확인 |
| Next → Previous | 두 번째 페이지 5건 및 첫 페이지 복귀 |
| Source Type=Suricata | 3건으로 좁혀지는 실제 DB 필터 |
| UTC+Nginx+Source IP | 2건 일치하는 복합 필터 |
| 미존재 Source IP | 0건, Next 비활성화, Mock 대체 없음 |
| Reset | 25건 기준 첫 페이지로 복귀 |
| HTTP 503 가로채기 | 오류 메시지·Retry 후 DB 결과 재표시 |
| `Use sample` | Mock 복귀 후 추가 API 호출 없음 |

테스트는 Playwright가 React 화면에서 실제 버튼·폼을 조작한 결과를 확인한다. 초기 브라우저 테스트는 `Event Filter`의 Heading 상위 컨테이너를 잘못 선택해 Timeout이 났지만, 실제 데이터 조회와 페이지 전환은 성공한 상태였다. **기존 팀원 UI 코드는 변경하지 않고 테스트 선택자만 수정**했고, [최종 CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43728346096)에서 브라우저와 Backend/Frontend 테스트·GitGuardian 모두 성공했다.

### 검증 경계

실제로 연결된 것은 합성 Event 목록과 필터/페이지 및 실패 처리다. Detection·Incident·Evidence의 DB→React 통합, 사용자 인증/인가, 프로덕션 빌드 배포, HTTPS, AWS Lab의 단일 Scenario B는 이 테스트 대상이 아니다. 따라서 Event 목록 E2E의 성공을 전체 Attack Path E2E 성공으로 표기하지 않는다.
