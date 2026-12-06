# Frontend — 침해사고 로그 분석 및 공격 추적 플랫폼

> 2026-12-06 최신 체크포인트: #194 `5b969e0` Quality, Local Demo 포함 CI 5종 성공. 합성 데이터 시연과 승인된 실제 데이터 대조는 별개다. 최종 SHA 리허설 및 실제 Run UI 인수는 미완료. [중간점검](../docs/project-status-2026-12-06.md) · [사용자 가이드](../docs/user-guide-v07.md). 아래 이전 기록은 보존한다.


> 2026-11-30 통합 검토 후보: #170과 담당자 `feat/frontend-local-data` (7bd45f0)를 통합한다. 신규 CI 및 Local 실제 API 화면은 아직 검증 전이다. 기존 #159 CI 및 설치 절차는 [재현 가이드](../docs/reproduction-guide.md), [종합 검증](../docs/evaluation/scenario-b-consolidated-validation-20261128.md) 참조. 그래프는 Sample과 Local 구현을 구분하며, Local은 기존 #155의 제한·선택·zoom·관계 목록 및 검증된 projection을 유지한다.

침해사고 로그 분석 결과(Event, Detection, Incident, Evidence, Attack Path)를 분석가가 읽기 쉽게 보여주는 웹 화면입니다.

> 화면은 `react-router-dom` 기반의 Dashboard / Incidents / Detections / Events 페이지로 구성되며, 모든 페이지가 **Sample(Mock, 기본)** 과 **Local API(`?source=local`)** 두 데이터 모드로 동작한다. Header의 `Sample` / `Local API` 버튼으로 전환하고, 메뉴·목록·상세·탭 링크가 같은 모드를 유지한다. Local 모드는 로컬 FastAPI의 읽기 전용 GET만 사용하며, 실패해도 Mock으로 대체하지 않는다. Sample 모드의 Dashboard에는 기존 **Local Detection / Incident API Preview**(Load local results)도 그대로 남아 있다.
> Mock은 `docs/specs/examples`의 API Contract v0.1 예제 구조를 따르며, 실제 수집·탐지 결과가 아닙니다.

## 최신 사용 기준 (v0.7 통합 후보, 2026-12-03)

[사용자 가이드](../docs/user-guide-v07.md)는 #194 `01a0868`의 성공한 통합 CI 및 실제 컴포넌트/라우팅을 기준으로 작성했다. 독립 합성 [Local Demo](../demo/README.md)로 Dashboard, 서버 필터/페이지, Detection/Event 상세, Incident Reason 링크, Timeline, SVG 관계 그래프 및 metadata를 조회할 수 있다. Local 오류 시 Sample로 자동 대체하지 않는다. 현재 표준 화면은 제어된 표시 코드·HTTP method/status 등 허용 필드만 보여주며 원문 Evidence 및 임의 자유 텍스트는 일반 UI에 표시하지 않는다. #194는 미병합 검토 후보이며 운영 인증 및 실제 Run 화면 대조는 미완료.

아래 날짜별 과거 구현/Preview 설명은 당시의 기록이다. 특히 선택적 Local Preview만 지원하던 시기의 설명을 현재 전체 Local 모드 제약으로 읽지 않는다. 최신 실행 방법과 화면 흐름은 위 사용자 가이드를 우선한다.

## 최신 통합 검증 (2026-11-25)

main의 선택적 Event/Detection/Incident/Timeline 조회와 별개로 [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95)에서 Local Incident 상세 및 Attack Path 관계 목록을 포함한 전체 합성 Scenario B 브라우저 검증이 통과했다 ([CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427638459)). 기존 Mock과 실제 데이터는 분리하며, 전체 후보는 8 Event/5 Detection/4 Reason, 9 Node/11 Edge(Observed 8 / Inferred 3)인 합성 fixture다. 그래프 캔버스나 실제 Event/Evidence drill-down은 이 PR의 구현 범위가 아니다. [#82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) Evidence metadata/접근 보호는 별도 검토가 필요하다. 아직 main 미병합이며, 아래 설명은 기존 main 구현 기준이다. [전체 기준선](../docs/project-status-2026-11-25.md).

## 기술 스택

| 구분 | 사용 |
|---|---|
| UI | React 19 |
| 라우팅 | React Router (`react-router-dom`) |
| 번들러 / 개발 서버 | Vite 8 |
| 스타일 | Tailwind CSS v4 (`@tailwindcss/vite` 플러그인) |
| 아이콘 | Phosphor Icons (`@phosphor-icons/react`, duotone) |

## 실행 방법

저장소를 받은 뒤 `frontend` 폴더에서 실행합니다.

```bash
cd frontend
npm install
npm run dev
```

터미널에 표시되는 주소(보통 `http://localhost:5173`)를 브라우저로 엽니다.

> 2026-11-20에 `react-router-dom`이 추가되었습니다. 이전에 받은 저장소라면 `npm install`(또는 `npm ci`)을 다시 실행해야 합니다.
>
> 2026-12-01에 `@phosphor-icons/react`가 추가되었습니다. 마찬가지로 `npm install`(또는 `npm ci`)을 다시 실행해야 합니다. Docker 데모는 `package-lock.json`으로 설치하므로 별도 조치가 필요 없습니다.

개발 중 검증:

```bash
npm ci
npm test
npm run lint
npm run build
```

`npm test`는 Node의 내장 테스트 도구로 심각도 표시, Evidence 마스킹, 상세 경로·ID 참조 조회, API 응답 처리·페이지 이동 계약을 검증한다. GitHub PR에서는 [Frontend/Backend Quality Checks](../.github/workflows/team-quality-tests.yml)가 위 테스트·린트·빌드를 자동 실행한다. 이는 UI의 실제 API 연결이나 사용자 브라우저 통합 테스트를 대신하지 않는다.

> 2026-11-20에는 spending limit으로 CI 실행이 제한됐으나 2026-11-25 확인한 #95 Quality 및 Chromium CI는 성공했다. 계정 한도·향후 실행 가능성은 별도이며 수동 재실행은 최소화한다.

## 화면 구성 / 라우팅

| 경로 | Sample (기본) | Local API (`?source=local`) |
|---|---|---|
| `/` | Analysis Pipeline(Mock 개수), Recent 목록, Log Source 분포(Sample 목록 기준), Local API Preview, Relationships (Mock) | Analysis Pipeline = 목록 API `total` (오류 시 `Unavailable`) + 칩(소스별·Rule별·상태별), Recent 5건, Log Source 분포(소스별 `total`, 클릭 시 필터된 Events), Attack Path 미리보기 |
| `/events` | EventFilter, Event 표 (Sample / Load local API 선택) | API 조회로 시작, 필터·페이지 동일 |
| `/events/:eventId` | 관련 Detection, Event 필드 + Evidence (Mock) | Event 요약 + `Load evidence metadata` |
| `/detections` | Detection 표 (Mock) | Detection 표 + Previous / Next |
| `/detections/:detectionId` | Rule·근거·Evidence (Mock) | Rule·Version·Assessment·Confidence, 관련 Event **전체** 링크 |
| `/incidents` | Incident 표 (Mock) | Incident 표(ID·Status·시간·Severity·Confidence·Event / Detection / Reason 수) + Previous / Next |
| `/incidents/:incidentId` | Overview / Timeline / Attack Path 탭 (Mock) | 같은 탭 구조, Detection·Event·Reason Event가 Local 상세 링크 |
| 그 외 | `Resource not found` | `Resource not found` |

- **데이터 모드**는 URL(`?source=local`)에 있어서 새로고침·뒤로가기에도 유지된다 (`src/utils/dataMode.js`). 상세 화면에서 모드를 바꾸면 해당 목록으로 이동한다 (Sample과 Local은 ID가 다름).
- ID는 URL 인코딩만 하고 의미를 해석하지 않는다 (`src/utils/routes.js`). Sample에서 참조 대상이 Mock에 없으면 링크를 만들지 않는다.
- **Timeline**은 응답 순서와 정밀도를 그대로 보여주며 클라이언트에서 다시 정렬하지 않는다. 항목을 누르면 같은 모드의 Event 상세로 이동한다.
- **Attack Path**는 응답의 Node / Edge만 SVG로 그린다. Observed 초록 실선, Inferred 보라 점선, 알 수 없는 값은 회색 점선(Observed처럼 그리지 않음). 라벨 없는 Node는 `Host 1`, `Activity 2` 같은 타입별 별칭을 쓰고, Node·Edge를 선택하면 연결 관계와 참조 Event 링크를 보여준다. 화살표는 저장된 관계 방향이며 인과관계·공격 성공을 확정하지 않는다. Local은 기존 관계 목록도 함께 표시한다. 100% 줌은 그래프 전체를 상자 크기에 맞춰 스크롤 없이 보여주고, 확대할 때만 스크롤된다. 원 위의 자리는 선 교차가 줄어들도록 정하되(노드 24개 이하, 같은 입력이면 항상 같은 배치) 번호는 저장된 ID 순서를 유지한다.
- Local 모드는 안전한 표시 계약 전까지 Incident 제목, Reason 설명, Detection `reason`·`matched_fields`, Event 네트워크·HTTP·Host 필드, Timeline·Node 라벨, Edge relation을 표시하지 않는다.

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

Local API로 불러온 Event 행을 클릭하면 Local Event 상세(`/events/:id?source=local`)로 이동한다.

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
   ├─ pages/               # Event / Detection / Incident 목록·상세 (모드에 따라 Sample / Local 화면 선택)
   ├─ hooks/               # useDataMode(URL → 모드), useLocalRequest(취소·재시도·이전 응답 무시)
   ├─ components/          # Layout, Sidebar, Header, 공통 Component
   ├─ mocks/               # API Contract v0.1 구조의 Mock Data (sampleData.js: 상세 조회용 묶음)
   └─ utils/               # 데이터 모드 / 경로 / ID 조회 / Local API 읽기 / Timeline·Attack Path 표시 데이터 / 시간 / 라벨 / 마스킹 / 쿼리 생성
```

## 구현된 공통 UI

| 구분 | Component |
|---|---|
| 틀 | `Layout`(스크롤 배경 그라데이션), `Sidebar`(아이콘 레일, 마우스 올림·Tab 시 펼침, URL 기준 메뉴 강조, 모드 유지), `Header`(데이터 모드 전환), `PageHeader`(모드 배지) |
| Dashboard | `AnalysisPipeline`(Events → Detections → Incidents, 칩·비율 막대), `LogSourceChart`, `DetectionStatisticsCharts`, `LocalPathPreview` |
| 값 표시 | `SeverityBadge`, `StatusBadge`, `Confidence`, `Timestamp`, `EntityLabel`, `EvidenceKindBadge` |
| 목록 / 상세 | `EventTable`, `EvidencePanel`, `RelationshipList`, `Pager`, `AttackTimeline`, `AttackPathGraph` |
| Local 화면 | `LocalDashboard`, `LocalIncidentList`, `LocalDetectionList`, `LocalIncidentDetail`, `LocalDetectionDetail`, `LocalEventDetail`, `LocalAttackPathPanel` |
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
| 7 | Attack Timeline (두 모드, 서버 순서 유지, Event 링크) | 완료 |
| 8 | Reconstructed Attack Path (SVG 그래프, Node / Edge 선택, 별칭 라벨) | 완료 |
| 9 | Evidence Review (Sample Evidence Panel, Local Evidence Metadata) | 완료 (전체 Evidence 열람은 권한 계약 후) |
| 10 | Backend API 연동 (데이터 모드, Dashboard·목록·상세·Timeline·Attack Path·Evidence Metadata) | 완료 (Docker 합성 데이터로 Local 화면 확인, 실데이터는 11-2) |
| - | Dashboard Log Source 분포 차트, Attack Path 미리보기 | 완료 |
| - | Dashboard Rule / Severity 차트 | 구현 후보 (신규 CI 확인 필요) |
| 11-1 | Docker 로컬 데모(합성 데이터)에서 Local 화면 검증 | 완료 (2026-12-01, `develop/v0.7` 073aa2b) |
| 11-2 | 실제 AWS 로그 기반 재검증 | 대기 (실데이터 검증 완료 후) |
| 12 | 사용성 개선 (아이콘 레일, Analysis Pipeline, 그래프 맞춤·교차 감소, 표 ID 줄임, 어두운 스크롤바, 배경) | 완료 (#186) |
| 13 | 화면 연결·오류 경계 (Reason→Event 재현, Loading/Empty/Error/Retry, 상태 수 실패 처리) | 완료 (2026-12-05, 합성 데이터) |
| 14 | 해상도·키보드·그래프 규모(24 / 60·120) 검증 | 완료 (2026-12-05, Chrome, 터치 미검증) |
| 15 | 시연 순서·문서 정리, 최종 head 재확인 | 시연 가이드 초안 완료, 최종 확인은 마감 전 |

## 알려진 제한

- 2026-11-28 데이터 모드·Local 화면은 단위 테스트, lint, build, Sample 화면과 Local 오류 상태로 확인했다. Local 화면은 2026-12-01·2026-12-05 Docker 로컬 데모(합성 데이터)로 확인했다. Chromium E2E·CI는 공통 head `e6310bb`에서 성공했다. 실데이터 화면은 아직 확인하지 않았다.
- Sample `EvidencePanel`은 Mock Event의 `raw_event`, `raw_ref`를 읽는다. Local은 Evidence Metadata만 조회하며, 전체 Evidence 열람 UI는 권한·정제 계약 전까지 만들지 않는다.
- Detection Rule/Severity 집계 및 차트는 통합 후보에 구현했다. Incident Status별 집계 API는 없으며, Dashboard Pipeline은 Incidents 목록 API의 상태 필터 `total`로 상태별 수를 표시한다 (상태 수만큼 `limit=1` 요청). Incident `total`은 저장된 기록 수이며 독립적인 공격 건수가 아니다.
- Attack Path 그래프의 다수 노드 배치는 Docker 로컬 데모의 합성 Incident(9 Node / 11 Edge)로 브라우저 확인했다 (2026-12-01). 실데이터 규모는 미확인.
- Mock Incident의 `correlation_reasons`가 빈 배열이라, Sample 모드에서 Correlation Reason이 있는 화면은 확인하지 못했다.
- `EventFilter`의 Apply/Reset은 Local API Events 모드에서만 실제 요청을 보내며, Sample 모드에서는 여전히 쿼리 미리보기만 갱신합니다. 인증 및 브라우저 E2E는 미검증입니다.
- `EventsApiPreview`, `LocalResultsApiPreview`에 기존 lint 경고(set-state-in-effect) 3건이 남아 있다.

## 데이터 모드 통합 및 Local 화면 연결 (2026-11-28)

Frontend / Dashboard 기능 개선 요청서(2026-11-25)의 개발 순서 1~3을 통합 후보 #106 위에서 반영했다. 아래 Draft 섹션의 Local 상세·Attack Path·Evidence Metadata 검증 로직(`resultsApi.js`, `eventsApi.js`)은 그대로 사용한다.

- Header 데이터 모드 전환, 모든 링크·탭의 모드 유지 (`src/utils/dataMode.js`, `src/hooks/useDataMode.js`)
- Dashboard Log Source 분포(`fetchSourceDistribution`: 전체·소스별 `total`, 비율은 합계가 맞을 때만) → `/events?source_type=…` 필터 연결, Attack Path 미리보기(Incident 선택 시에만 요청)
- Local Dashboard: 카드 = `GET /api/v1/{events|detections|incidents}?limit=1&offset=0`의 `total`, Recent 5건
- Local 목록·상세: `fetchIncidentsPage`, `fetchDetectionsPage`(요청한 limit / offset과 응답 일치 검증), `fetchLocalDetectionDetail`(ID 일치 검증). 기존 안전 projection 유지, `detection_type`·`rule_version`은 코드 형식만 허용
- Incident 상세의 Detection / Event / Reason Event 참조를 Local 상세 링크로 연결, Timeline 세로 표시, Attack Path 그래프 추가 (기존 관계 목록·E2E가 확인하는 화면 구조 유지)
- 테스트: `dataMode.test.js`, `localPagesApi.test.js`, `incidentViews.test.js`, `logSource.test.js`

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

[화면 흐름 변경안](../docs/frontend/screen-flow.md#local-api-상세-화면-및-evidence-변경안--draft), [API 접근 경계](../docs/specs/api-contract.md), [상세 Chromium 기록](../docs/technical/2026-11-25/scenario-b-browser-roundtrip.md).

## 2026-11-30 — Detection 분포 차트 (통합 후보)

Local Dashboard는 `GET /api/v1/statistics/detections`의 한 응답으로 Rule/Severity 차트를 그린다. 고정 버킷·정수·합계·순서를 검증하고 실패 시 Retry를 제공한다. 0건은 N/A 비율로 표시하며 오류를 0건이나 Sample로 대체하지 않는다. Sample은 기존 mock Detection 배열에서 독립 계산한다. 차트에는 목록 필터 API가 없는 상태에서 임의의 클릭 필터를 추가하지 않는다. 전체 레코드 수는 공격 건수와 다르다. [집계 계약](../docs/specs/api-contract.md) 참조. 이전 #171/#172 CI는 모두 통과했으나 이번 차트 후보의 신규 CI는 별도다.

## 2026-11-30 — Local 목록 필터

Detection Rule/Severity 및 Incident Severity/Status를 서버에서 필터링한다. Local Dashboard Rule 및 유효 Severity 링크는 해당 필터가 설정된 Detection 목록으로 이동한다. URL로 필터 상태를 유지하고 변경 시 offset을 0으로 되돌린다. Incident Unknown은 미산정(NULL)이며 Detection Unknown은 방어용 통계 버킷이라 링크 없음. Sample 모드는 이번 필터 기능의 대상이 아니다. [계약](../docs/specs/api-contract.md) 참조.

## 2026-12-01 — Phase 11-1 검증 및 Phase 12 사용성 개선

`develop/v0.7`(073aa2b)의 Docker 로컬 데모(합성 데이터)로 Local 화면을 검증했다 (Dashboard 8 / 5 / 1, Rule 1 / 2 / 1 / 1, Attack Path 9 Node / 11 Edge, Evidence Metadata, 모드 유지). [검증 기록](../docs/progress/2026-12-01/local-demo-verification.md).

검증에서 찾은 문제를 바탕으로 다음을 개선했다. 표시 규칙은 [ui-naming.md](../docs/frontend/ui-naming.md) 8장, 12.1~12.3장을 따른다.

- **Sidebar → 아이콘 레일**: 평소 아이콘만 보이고, 마우스를 올리거나 Tab으로 들어가면 본문 위로 펼쳐진다. 링크 이름·모드 유지는 그대로다.
- **Dashboard Analysis Pipeline**: 요약 카드 3개를 `Events → Detections → Incidents` 흐름으로 표시한다. 칩과 비율 막대는 이미 조회하는 Log Source·Detection 통계를 재사용하고, Local Incident 상태별 수만 상태 필터 `total`을 추가로 요청한다. 실패 시 `Unavailable` + `Try again`, 기존 `local-total-*` testid 유지.
- **Attack Path 그래프**: 100% = 상자에 맞춤, 선 교차를 줄이는 원 배치 (`attackPathSeats.test.js`). E2E가 확인하는 줌 표시(`125%`, `100%`)·testid는 유지.
- **표**: 긴 ID는 화면에서만 줄이고 툴팁·실제 글자에는 전체 ID 유지, 최소 너비 축소.
- **스타일**: 어두운 스크롤바(`color-scheme: dark`), 스크롤 배경 그라데이션, 하늘색 네온 유리 테두리. 장식에는 보라·초록·노랑·빨강을 쓰지 않는다.
- **Log Source 표기**: 분류 먼저, 저장된 `source_type` 값을 그대로 함께 표시. 링크 이름(접근성·E2E)은 그대로다.

로컬 확인: `npm run lint`(기존 경고 3건, 오류 0), `npm test`, Docker 데모 화면. Chromium E2E·신규 CI는 별도 확인이 필요하다.

## 2026-12-05 — Phase 13·14 검증

[v0.7 후속 지침](../docs/roles/v07-followup/frontend-visualization.md)의 Phase 13·14를 Docker 로컬 데모(합성 데이터, head `b28c4cd`)로 수행했다. [진행 기록](../docs/progress/2026-12-05/ui-stability-verification.md), [시연 가이드](../docs/frontend/demo-guide.md).

- **Reason → Event 링크**: 재현되지 않음. 현재·당시(`073aa2b`) 코드 모두 링크를 그리며 API `correlation_reasons[].event_ids`와 화면이 일치한다. 링크로 인지하기 어려웠던 칩 스타일만 수정했다.
- **오류 경계**: API 일시정지(Loading), 정지(Error), 복구(Retry)에서 0·Sample 대체 없이 `Loading…` / `Unavailable` + `Try again`을 표시한다. Pipeline 카드에서 상태 문구가 단계 이름과 겹치던 문제를 수정했다.
- **테스트**: Incident 상태 수 실패 처리(`incidentStatusCounts.test.js`), 그래프 규모·의미 보존(`attackPathScale.test.js`: 24 / 25 Nodes, 60 / 120 상한, 초과 시 목록 대체). 전체 125건 통과.
- **해상도·키보드**: Chrome 일반 창과 667px 폭, Tab/Enter·포커스 표시 확인. 터치 기기는 미검증.
- 데모 API는 `stop` 후 `start`로 재시작되지 않는다(seed 안전장치). 복구 확인은 `pause` / `unpause`, 재시작은 `down` 후 `up --build --force-recreate`.
