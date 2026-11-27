# Frontend — 침해사고 로그 분석 및 공격 추적 플랫폼

> 2026-11-28 최신 통합 후보 #159: CI 3종/6 jobs 성공. [설치 및 실행 재현 가이드](../docs/reproduction-guide.md)가 최신 코드 기준, 환경, DB 없는 검증 및 격리 CI/현장 실행의 구분을 안내한다. 아래 날짜가 명시된 설명은 기존 시점의 역사적 기록이며 현재 기능 상태는 최신 가이드와 [종합 검증](../docs/evaluation/scenario-b-consolidated-validation-20261128.md)을 우선한다. main 미병합, 실제 Lab 및 운영 승인 별도.

침해사고 로그 분석 결과(Event, Detection, Incident, Evidence, Attack Path)를 분석가가 읽기 쉽게 보여주는 웹 화면입니다.

> 화면은 `react-router-dom` 기반의 Dashboard / Incidents / Detections / Events 페이지로 구성된다. 목록·상세 화면과 Dashboard의 요약 카드·Recent Incidents/Detections·Relationship은 기존 **Mock Data(Sample)** 를 사용한다. Events 페이지의 **Load local API**는 실제 Event 목록만 조회한다. Dashboard 아래 별도 **Local Detection / Incident API Preview**에서 **Load local results**를 직접 선택하면 로컬 FastAPI의 Detection·Incident 목록과 선택한 Incident의 Timeline을 조회한다. 두 Preview는 기본적으로 비활성화되며 Mock과 실제 데이터가 섞이지 않는다.
> Mock은 `docs/specs/examples`의 API Contract v0.1 예제 구조를 따르며, 실제 수집·탐지 결과가 아닙니다.

## 최신 통합 검증 (2026-11-25)

main의 선택적 Event/Detection/Incident/Timeline 조회와 별개로 [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95)에서 Local Incident 상세 및 Attack Path 관계 목록을 포함한 전체 합성 Scenario B 브라우저 검증이 통과했다 ([CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427638459)). 기존 Mock과 실제 데이터는 분리하며, 전체 후보는 8 Event/5 Detection/4 Reason, 9 Node/11 Edge(Observed 8 / Inferred 3)인 합성 fixture다. 그래프 캔버스나 실제 Event/Evidence drill-down은 이 PR의 구현 범위가 아니다. [#82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) Evidence metadata/접근 보호는 별도 검토가 필요하다. 아직 main 미병합이며, 아래 설명은 기존 main 구현 기준이다. [전체 기준선](../docs/project-status-2026-11-25.md).

## 기술 스택

| 구분 | 사용 |
|---|---|
| UI | React 19 |
| 라우팅 | React Router (`react-router-dom`) |
| 번들러 / 개발 서버 | Vite 8 |
| 스타일 | Tailwind CSS v4 (`@tailwindcss/vite` 플러그인) |

## 실행 방법

저장소를 받은 뒤 `frontend` 폴더에서 실행합니다.

```bash
cd frontend
npm install
npm run dev
```

터미널에 표시되는 주소(보통 `http://localhost:5173`)를 브라우저로 엽니다.

> 2026-11-20에 `react-router-dom`이 추가되었습니다. 이전에 받은 저장소라면 `npm install`(또는 `npm ci`)을 다시 실행해야 합니다.

개발 중 검증:

```bash
npm ci
npm test
npm run lint
npm run build
```

`npm test`는 Node의 내장 테스트 도구로 심각도 표시, Evidence 마스킹, 상세 경로·ID 참조 조회, API 응답 처리·페이지 이동 계약을 검증한다. GitHub PR에서는 [Frontend/Backend Quality Checks](../.github/workflows/team-quality-tests.yml)가 위 테스트·린트·빌드를 자동 실행한다. 이는 UI의 실제 API 연결이나 사용자 브라우저 통합 테스트를 대신하지 않는다.

> 2026-11-20에는 spending limit으로 CI 실행이 제한됐으나 2026-11-25 확인한 #95 Quality 및 Chromium CI는 성공했다. 계정 한도·향후 실행 가능성은 별도이며 수동 재실행은 최소화한다.

## 화면 구성 / 라우팅 (Phase 5~6)

| 경로 | 화면 | 내용 |
|---|---|---|
| `/` | Dashboard | 요약 카드, Recent Incidents / Detections (클릭 시 상세), Local API Preview, Relationships |
| `/events` | Event 목록 | EventFilter, Event 표 (Sample / Local API 선택), 행 클릭 시 상세 |
| `/events/:eventId` | Event 상세 | 관련 Detection(`event_ids` 참조), Event 필드 + Evidence |
| `/detections` | Detection 목록 | Detected, Type, Severity, Rule, Assessment, Confidence, Event 수 |
| `/detections/:detectionId` | Detection 상세 | Rule·Assessment·Confidence, 관련 Event 링크, Detection Basis(Reason·Matched Fields) + Evidence |
| `/incidents` | Incident 목록 | Title, Status, Start–End, Severity, Confidence, Detection / Event 수 |
| `/incidents/:incidentId` | Incident 상세 | 요약, Overview(Correlation Reasons, 관련 Detection / Event) / Timeline / Attack Path 탭 (`?tab=`) |
| 그 외 | Not found | `Resource not found` |

- 상세 화면은 API 연동(Phase 10) 전까지 **Mock 데이터에서만** ID를 찾는다. 없는 ID는 `Resource not found`로 표시하고, 다른 값으로 대체하지 않는다.
- 참조 대상이 Mock에 없으면 링크를 만들지 않고 `Not available in sample data`로 표시한다.
- ID는 URL 인코딩만 하고 의미를 해석하지 않는다 (`src/utils/routes.js`).
- Incident 상세의 Timeline / Attack Path 탭은 자리만 있으며 Phase 7·8에서 구현한다.

화면 흐름과 Wireframe은 [`docs/frontend/screen-flow.md`](../docs/frontend/screen-flow.md), [`docs/frontend/wireframes.md`](../docs/frontend/wireframes.md)를 참고한다.

## 선택적 로컬 Events API Preview (팀 통합 첫 단계)

기존 UI를 유지하기 위해 자동 API 요청이나 전체 데이터 소스 전환은 하지 않는다. API 연결은 **Events 페이지**에서 `Load local API`를 클릭할 때만 발생한다.

실습용 승인된 PostgreSQL 또는 격리된 테스트 DB가 준비된 경우에만 Backend를 시작한다. 실제 데이터베이스를 임의로 초기화하거나 `create_all()`을 마이그레이션으로 사용하지 않는다.

```bash
# 별도 터미널에서, 저장소 루트 기준
# DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME은 승인된
# 개인 환경 설정을 통해 주입하고 README/터미널 공유 기록에 출력하지 않는다.
PYTHONPATH=backend python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 다른 터미널
cd frontend
npm ci
npm run dev
```

Vite 개발 서버는 같은 개발 머신의 `127.0.0.1:8000`으로 `/api` 경로만 프록시한다. Backend CORS/DB Schema/API를 수정하지 않는다. 운영 환경에서는 별도의 HTTPS 및 Same-origin reverse proxy와 접근 통제가 필요하며 현재 미구현이다.

클릭 후 Local API 성공 시 Event 목록만 바뀌고, Event가 0건이면 그대로 빈 목록을 보여준다. API 연결 오류·응답 계약 위반 시 오류 화면을 표시하고 Mock 자료로 몰래 대체하지 않는다. `Use sample`로 기존 화면에 돌아갈 수 있다. 다른 Mock 영역의 요약 값과 API Event 건수는 섞지 않는다.

EventFilter의 **Apply/Reset**은 `source_type`, `from`, `to`, `src_ip`를 사용하는 `GET /api/v1/events` 조회 조건을 갱신하며, 새 조건 적용 시 첫 페이지(`offset=0`)로 돌아간다. **Local API Events** 모드에서만 실제 조회를 수행한다. Sample 모드에서는 기존 예제 화면을 건드리지 않고 생성된 요청을 미리보기로만 표시한다.

Local API 응답이 성공하면 **Previous/Next** 버튼이 `offset`을 페이지 크기(`limit=20`)만큼 이동시키며 적용한 필터를 그대로 유지한다. 필터·페이지를 빠르게 전환하면 이전 요청을 취소하고, 이전 조회 결과를 새 조건의 결과처럼 표시하지 않는다. 0건 결과, 마지막 페이지, 조회 오류에서는 다음 페이지로 넘어가지 않는다. API 오류 시 Mock 데이터로 자동 대체하지 않는다.

Local API로 불러온 Event 행을 클릭하면 Event 상세로 이동하지만, 상세 화면은 아직 Mock에서만 조회하므로 `Resource not found`가 표시될 수 있다 (상세 API 연동은 Phase 10).

이 기능은 `src/utils/eventsPagination.js` 및 `eventsPagination.test.js`의 합성 단위 테스트와 기존 `eventsApi.test.js`로 검증한다. 실제 브라우저 상호작용·격리된 PostgreSQL·인증·E2E 통합 검증은 아직 수행하지 않았다.

## 선택적 로컬 Detection / Incident / Timeline API Preview (2026-11-17)

WEB-001 실측 Event 6건과 Detection 2건, Incident 후보 1건이 격리된 PostgreSQL에 저장되고 FastAPI에서 조회되는 것을 확인한 이후, 기존 Dashboard를 변경하지 않고 독립된 읽기 전용 검증 패널을 추가했다.

- 기본 화면에서는 API 요청을 자동 실행하지 않는다. 기존 Recent Incidents/Detections와 요약 카드는 계속 Mock이다.
- Dashboard 아래 **Local Detection / Incident API Preview**에서 `Load local results`를 누르면 같은 출처의 `GET /api/v1/detections?limit=20&offset=0` 및 `GET /api/v1/incidents?limit=20&offset=0`을 요청한다.
- 결과 목록에서 `View timeline`을 누르면 해당 Incident의 `GET /api/v1/incidents/{incident_id}/timeline`을 조회한다. Timeline의 Event ID 집합과 선택된 Incident의 Event 참조가 다르면 화면에서 오류를 표시한다.
- 조회가 실패하거나 응답 계약이 맞지 않으면 Mock 결과를 대신 보여주지 않는다. `Try again`으로 재조회하고 `Hide local results`로 패널을 비활성화한다.
- 브라우저로 넘기는 값은 검증한 표시 필드의 허용 목록으로 제한한다. Detection `reason`·`matched_fields`, Incident 자유 입력 제목·Reason 설명, Timeline 자유 입력 `label`, 모든 원본 Evidence·`raw_ref`는 패널에 전달하지 않는다.
- 이 패널은 각 목록 최대 첫 20건만 보여주는 검증 Preview다. 전체 목록 페이지 전환, 권한 제어, 상세 Evidence/Attack Path UI, 실제 운영 환경은 이번 범위에 포함되지 않는다.

### 실제 WEB-001 로컬 확인 절차

실측 데이터는 Git에 넣지 않는다. 2026-11-17에 검증한 개인 Kali 환경의 **캡스톤 전용** PostgreSQL(`127.0.0.1:55433`, `web001_test`)에 Event·Detection·Incident 데이터가 그대로 남아 있고, Uvicorn이 해당 DB를 대상으로 `127.0.0.1:8000`에서 실행되는지 확인한다. 타 프로젝트 CyberTrend의 `55432` 포트·볼륨은 건드리지 않는다.

```bash
# Kali: 사용자 개인 DB가 정상 준비된 경우에만, 별도 터미널
cd ~/Projects/2026-fall-semester-capstone/frontend
npm ci
npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

브라우저 `http://127.0.0.1:5173`에서 Dashboard의 `Local Detection / Incident API Preview`를 찾고 `Load local results`를 누른다. 정상적인 WEB-001 데이터만 들어 있는 전용 DB라면 Detection 2건과 Incident 후보 1건이 표시되어야 한다. 해당 Incident의 `View timeline`을 누르면 연결된 Event 2건이 시간순으로 표시되어야 한다.

이는 **예상 동작**이며, 2026-11-17 시점에는 실제 Kali 브라우저에서 WEB-001 데이터를 조회한 화면 검증 결과를 아직 확보하지 않았다. 해당 수동 검증 후 실제 출력/화면과 테스트 범위를 Progress에 별도 기록한다.

### 자동 검증

`src/utils/resultsApi.test.js`는 수동 데이터 유출을 피하기 위한 Projection, API 응답 계약·참조 검사, 0건/실패 처리 단위 테스트를 수행한다. 별도 `e2e/ci-results-browser.mjs`는 GitHub Actions 일회용 PostgreSQL에 생성한 **합성 Event 25건 / Detection 2건 / Incident 후보 1건**으로 Chromium→Vite→FastAPI→PostgreSQL 연결, Opt-in·Timeline·503 오류 및 재시도·0건·Mock 비혼합을 검증한다. 이 합성 CI는 실제 WEB-001 실습 기록의 검증을 대신하지 않는다.

## 폴더 구조

```text
frontend/
├─ index.html
├─ vite.config.js
└─ src/
   ├─ main.jsx
   ├─ App.jsx              # BrowserRouter + Layout + Routes
   ├─ index.css            # Tailwind 설정, glass / neon 공통 스타일
   ├─ pages/               # Event / Detection / Incident 목록·상세 페이지
   ├─ components/          # Layout, Sidebar, Header, 공통 Component
   ├─ mocks/               # API Contract v0.1 구조의 Mock Data (sampleData.js: 상세 조회용 묶음)
   └─ utils/               # 경로 / ID 조회 / 시간 / 라벨 / 마스킹 / 쿼리 생성 함수
```

## 구현된 공통 UI

| 구분 | Component |
|---|---|
| 틀 | `Layout`, `Sidebar`(URL 기준 메뉴 강조), `Header`, `PageHeader` |
| 값 표시 | `SeverityBadge`, `StatusBadge`, `Confidence`, `Timestamp`, `EntityLabel`, `EvidenceKindBadge` |
| 목록 / 상세 | `EventTable`, `EvidencePanel`, `RelationshipList` |
| 조회 조건 | `EventFilter` (`source_type`, `from`, `to`, `src_ip`) |
| 상태 화면 | `LoadingState`, `ErrorState`, `EmptyState` |

## 화면 표시 원칙

- **없는 값을 만들지 않습니다.** `null`은 `Not scored` / `Unknown` / `Unknown time`으로 표시합니다.
- **심각도 전체 계약 지원**: `informational`, `low`, `medium`, `high`, `critical`을 서로 구분한다. 단계 목록과 스타일·라벨은 `src/utils/severity.js` 한 곳에서만 정의한다. 그 외 잘못된 값 또는 `null`은 색과 글자 모두 `Unknown`(중립 스타일)으로 표시하고 Critical로 추정하지 않는다.
- **Incident `candidate`는 확정 사고가 아닙니다.** `StatusBadge`는 `Candidate`로 표시하고 경고색이나 확정 표현을 쓰지 않습니다.
- **시간은 UTC로 통일**합니다. (`YYYY-MM-DD HH:mm UTC`)
- **공격 성공을 단정하지 않습니다.** 탐지 결과는 Attempt(시도)로 표현하고, HTTP Status Code에는 색을 입히지 않습니다.
- **Observed / Inferred를 구분**합니다. 색, 글자, 선 모양(실선 / 점선)을 함께 사용합니다.
- **Evidence는 렌더링 전에 한 번에 마스킹합니다.** `src/utils/evidenceView.js`가 Event·Detection 전체를 `maskSensitive()`로 정제한 뒤 `EvidencePanel`은 정제된 값만 표시합니다. Raw Object, 직렬화 JSON 문자열, Header, URL Query, Process·Host·User, Source/Detection 상세 필드(`matched_fields` 포함)의 알려진 민감 키·값을 `[REDACTED]`로 바꿉니다. 이 동작은 화면 보조 방어이며 **Backend 정제·권한 통제·접근 감사의 대체가 아닙니다**. 모든 비밀값을 식별하는 완전한 마스킹은 보장하지 않습니다.
- `src/utils/maskSensitive.test.js`, `src/utils/evidenceView.test.js`의 Node 단위 테스트가 JSON 문자열, 중첩 객체, URL, Header 예시와 화면 출력값 전체의 원문 노출 여부를 확인합니다.
- 화면 고정 문구는 영어, 서버가 보낸 값은 그대로 표시합니다.

자세한 규칙은 [`docs/frontend/ui-naming.md`](../docs/frontend/ui-naming.md)를 참고하세요.

## 관련 문서

| 문서 | 내용 |
|---|---|
| [`docs/roles/frontend-visualization-guide.md`](../docs/roles/frontend-visualization-guide.md) | Frontend / Visualization 역할 지침서 |
| [`docs/specs/api-contract.md`](../docs/specs/api-contract.md) | API Contract v0.1 |
| [`docs/specs/examples/`](../docs/specs/examples/) | API 응답 예제 |
| [`docs/frontend/screen-flow.md`](../docs/frontend/screen-flow.md) | 사용자 흐름 / 화면 목록 / 경로 |
| [`docs/frontend/wireframes.md`](../docs/frontend/wireframes.md) | Wireframe / Component 구조 / Mock 대응 |
| [`docs/frontend/ui-naming.md`](../docs/frontend/ui-naming.md) | 화면 용어 / 값 표시 규칙 |
| [`docs/progress/`](../docs/progress/) | 날짜별 진행 일지 |

## 진행 상황

| Phase | 내용 | 상태 |
|---|---|---|
| 1 ~ 3 | 화면 흐름, 정보 구조, Wireframe / Mock Data | 완료 |
| 4 | 공통 UI 구조 (Layout, 공통 Component, UI Naming) | 완료 |
| 5 | Event / Detection 목록·상세, 라우팅 (Mock 기반) | 완료 |
| 6 | Incident 목록·상세, Correlation Reasons, 관련 Detection / Event 링크 (Mock 기반) | 완료 |
| 7 ~ 9 | Attack Timeline, Attack Path, Evidence Review | 예정 |
| 10 | Backend API 연동 (현재 Event 목록·Detection/Incident/Timeline Preview만 선택적 조회) | 부분 구현 |

## 알려진 제한

- 목록·상세 화면과 Dashboard의 요약/Recent Incidents/Detections/Relationship은 Mock이며, Events 페이지의 Event 표와 Dashboard의 Detection·Incident·Timeline Preview만 사용자 선택 시 로컬 API 데이터를 보여준다. 전체 서비스/실제 React 브라우저 WEB-001 통합은 아직 미검증이다.
- 상세 화면(`/events/:id`, `/detections/:id`, `/incidents/:id`)은 Mock에서만 조회한다. 상세 API 연동은 Phase 10에서 진행한다.
- `EvidencePanel`은 Event의 `raw_event`, `raw_ref`, `source_fields`를 읽지만, API 계약상 EventView에는 이 필드가 없고 Evidence Endpoint(`redacted_raw_event`)로 받아야 한다. Phase 9~10에서 계약에 맞춘다.
- Mock Incident의 `correlation_reasons`가 빈 배열이라, Correlation Reason이 있는 경우의 화면은 브라우저로 확인하지 못했다.
- `EventFilter`의 Apply/Reset은 Local API Events 모드에서만 실제 요청을 보내며, Sample 모드에서는 여전히 쿼리 미리보기만 갱신합니다. 인증 및 브라우저 E2E는 미검증입니다.
- `EventsApiPreview`, `LocalResultsApiPreview`에 lint 경고(set-state-in-effect) 3건이 남아 있다.

## Local API 상세·Attack Path·Evidence 변경안 (Draft, 2026-11-25)

아래는 #76/#79/#80/#82 및 #95에서 작업한 변경 내용이다. 기존 main 화면·실행 안내를 대체하지 않는다.

| 선택적 경로 | 표시 / 요청 | 현재 검증 |
| --- | --- | --- |
| Dashboard Local Preview | Load local results → View local detail | #95 합성 브라우저 CI |
| `/incidents/:incidentId?source=local` | Incident 상세, Reason ID·Event/Detection 참조, Timeline | #95 합성 브라우저 CI |
| `&tab=path` | 저장된 Attack Path를 탭 선택 시 GET | #95 합성 브라우저 CI |
| `/events/:eventId?source=local` | Event 요약, 사용자 요청 시 Evidence metadata | #80/#82 별도 합성 검증; #95에 미포함 |

- 기본 Sample 화면 유지, 명시적 Local 모드에서만 same-origin GET. 실패 시 Mock 대체 금지, 요청 중단 및 Retry 지원.
- Attack Path의 Node/Edge ID, 소속 Event, 같은 Incident의 Reason 및 Event 부분집합을 확인한다. 원본 label/relation 자유 텍스트는 UI에 전달하지 않는다. 404는 미저장, 503/응답 계약 오류는 재시도 가능한 오류. 저장된 관계 목록은 공격 성공이나 인과관계를 확정하지 않는다.
- #80의 초기 Evidence UI는 원문을 표시하지 않아도 HTTP 응답에 원본 참조가 존재할 수 있다. #82에서는 서버 metadata-only Endpoint를 사용하고 ID·Source·스키마 검증과 오류 처리(401/403/404/5xx/HTML)를 유지한다. main dfa5688의 서버 Gate/metadata를 보존하고 [PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99)에서 #95와 Local Event UI를 결합했다. 신규 통합 CI 및 기능 병합은 미완료이며 완전한 인증·권한·감사를 보장하지 않는다.
- #95 전체 후보 브라우저 검증에서 8 Event/5 Detection/4 Reason, 9 Node/11 Edge(Observed 8 / Inferred 3), 실제 UTC 정렬, 탭 선택 이전 Path 요청 없음, 부분 후보 재조회까지 확인했다. 실측 데이터나 그래프 캔버스는 아니다.

[화면 흐름 변경안](../docs/frontend/screen-flow.md#local-api-상세-화면-및-evidence-변경안--draft), [API 접근 경계](../docs/specs/api-contract.md), [상세 Chromium 기록](../docs/progress/2026-11-25/scenario-b-browser-roundtrip.md).
