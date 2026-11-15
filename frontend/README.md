# Frontend — 침해사고 로그 분석 및 공격 추적 플랫폼

침해사고 로그 분석 결과(Event, Detection, Incident, Evidence, Attack Path)를 분석가가 읽기 쉽게 보여주는 웹 화면입니다.

> 기본 화면은 기존 **Mock Data(Sample)** 를 유지한다. 단, Recent Events 표에서 **Load local API**를 직접 선택하면 로컬 FastAPI `GET /api/v1/events`를 조회하는 검증용 Preview가 동작한다. Incidents/Detections/요약 카드/Relationship/Evidence는 여전히 Mock이다.
> Mock은 `docs/specs/examples`의 API Contract v0.1 예제 구조를 따르며, 실제 수집·탐지 결과가 아닙니다.

## 기술 스택

| 구분 | 사용 |
|---|---|
| UI | React 19 |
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

개발 중 검증:

```bash
npm ci
npm test
npm run lint
npm run build
```

`npm test`는 Node의 내장 테스트 도구를 사용하여 심각도 표시 계약을 검증한다. GitHub PR에서는 [Frontend/Backend Quality Checks](../.github/workflows/team-quality-tests.yml)가 위 테스트·린트·빌드를 자동 실행한다. 이는 UI의 실제 API 연결이나 사용자 브라우저 통합 테스트를 대신하지 않는다.

## 선택적 로컬 Events API Preview (팀 통합 첫 단계)

기존 UI를 유지하기 위해 자동 API 요청이나 전체 데이터 소스 전환은 하지 않는다. API 연결은 Dashboard의 Recent Events에서 `Load local API`를 클릭할 때만 발생한다.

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

기존 EventFilter의 **Apply/Reset**은 `source_type`, `from`, `to`, `src_ip`를 사용하는 `GET /api/v1/events` 조회 조건을 갱신하며, 새 조건 적용 시 첫 페이지(`offset=0`)로 돌아간다. **Local API Events** 모드에서만 실제 조회를 수행한다. Sample 모드에서는 기존 예제 화면을 건드리지 않고 생성된 요청을 미리보기로만 표시한다.

Local API 응답이 성공하면 **Previous/Next** 버튼이 `offset`을 페이지 크기(`limit=20`)만큼 이동시키며 적용한 필터를 그대로 유지한다. 필터·페이지를 빠르게 전환하면 이전 요청을 취소하고, 이전 조회 결과를 새 조건의 결과처럼 표시하지 않는다. 0건 결과, 마지막 페이지, 조회 오류에서는 다음 페이지로 넘어가지 않는다. API 오류 시 Mock 데이터로 자동 대체하지 않는다.

이 기능은 `src/utils/eventsPagination.js` 및 `eventsPagination.test.js`의 합성 단위 테스트와 기존 `eventsApi.test.js`로 검증한다. 실제 브라우저 상호작용·격리된 PostgreSQL·인증·E2E 통합 검증은 아직 수행하지 않았다.

## 폴더 구조

```text
frontend/
├─ index.html
├─ vite.config.js
└─ src/
   ├─ main.jsx
   ├─ App.jsx
   ├─ index.css            # Tailwind 설정, glass / neon 공통 스타일
   ├─ components/          # Layout, Sidebar, Header, 공통 Component
   ├─ mocks/               # API Contract v0.1 구조의 Mock Data
   └─ utils/               # 시간 / 라벨 / 마스킹 / 쿼리 생성 함수
```

## 구현된 공통 UI (Phase 4)

| 구분 | Component |
|---|---|
| 틀 | `Layout`, `Sidebar`, `Header` |
| 값 표시 | `SeverityBadge`, `Confidence`, `Timestamp`, `EntityLabel`, `EvidenceKindBadge` |
| 목록 / 상세 | `EventTable`, `EvidencePanel`, `RelationshipList` |
| 조회 조건 | `EventFilter` (`source_type`, `from`, `to`, `src_ip`) |
| 상태 화면 | `LoadingState`, `ErrorState`, `EmptyState` |

## 화면 표시 원칙

- **없는 값을 만들지 않습니다.** `null`은 `Not scored` / `Unknown` / `Unknown time`으로 표시합니다.
- **심각도 전체 계약 지원**: `informational`, `low`, `medium`, `high`, `critical`을 서로 구분한다. 그 외 잘못된 값 또는 `null`은 중립 스타일을 사용하고 Critical로 추정하지 않는다.
- **시간은 UTC로 통일**합니다. (`YYYY-MM-DD HH:mm UTC`)
- **공격 성공을 단정하지 않습니다.** 탐지 결과는 Attempt(시도)로 표현하고, HTTP Status Code에는 색을 입히지 않습니다.
- **Observed / Inferred를 구분**합니다. 색, 글자, 선 모양(실선 / 점선)을 함께 사용합니다.
- Evidence 표시에서 Raw Object뿐 아니라 직렬화 JSON 문자열·Header·URL Query·Source/Detection 상세 필드의 알려진 민감 키를 `[REDACTED]`로 마스킹합니다. 이 동작은 화면 보조 방어이며 **Backend 정제·권한 통제·접근 감사의 대체가 아닙니다**. 모든 비밀값을 식별하는 완전한 마스킹은 보장하지 않습니다.
- `src/utils/maskSensitive.test.js`의 Node 단위 테스트가 JSON 문자열, 중첩 객체, URL, Header 예시의 회귀를 확인합니다.
- 화면 고정 문구는 영어, 서버가 보낸 값은 그대로 표시합니다.

자세한 규칙은 [`docs/frontend/ui-naming.md`](../docs/frontend/ui-naming.md)를 참고하세요.

## 관련 문서

| 문서 | 내용 |
|---|---|
| [`docs/roles/frontend-visualization-guide.md`](../docs/roles/frontend-visualization-guide.md) | Frontend / Visualization 역할 지침서 |
| [`docs/specs/api-contract.md`](../docs/specs/api-contract.md) | API Contract v0.1 |
| [`docs/specs/examples/`](../docs/specs/examples/) | API 응답 예제 |
| [`docs/frontend/ui-naming.md`](../docs/frontend/ui-naming.md) | 화면 용어 / 값 표시 규칙 |
| [`docs/progress/`](../docs/progress/) | 날짜별 진행 일지 |

## 진행 상황

| Phase | 내용 | 상태 |

| 1 ~ 3 | 화면 흐름, 정보 구조, Wireframe / Mock Data | 완료 |
| 4 | 공통 UI 구조 (Layout, 공통 Component, UI Naming) | 완료 |
| 5 이후 | Event / Detection 목록·상세, 라우팅, Incident 화면 | 예정 |

## 알려진 제한

- 기본 Dashboard는 Mock Data로 동작합니다. Recent Events만 사용자 선택 시 로컬 API Preview로 전환할 수 있으며, 실제 데이터베이스/전체 서비스 연결 검증은 아직 수행하지 않았습니다.
- Sidebar 메뉴 전환(라우팅)은 아직 구현하지 않았습니다.
- `EventFilter`의 Apply/Reset은 Local API Events 모드에서만 실제 요청을 보내며, Sample 모드에서는 여전히 쿼리 미리보기만 갱신합니다. 인증 및 브라우저 E2E는 미검증입니다.