# Frontend — 침해사고 로그 분석 및 공격 추적 플랫폼

침해사고 로그 분석 결과(Event, Detection, Incident, Evidence, Attack Path)를 분석가가 읽기 쉽게 보여주는 웹 화면입니다.

> 현재는 Backend API 연동 전이며, 모든 화면은 **Mock Data(Sample)** 로 동작합니다.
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

- Backend API와 연결되어 있지 않습니다. (Mock Data 사용)
- Sidebar 메뉴 전환(라우팅)은 아직 구현하지 않았습니다.
- `EventFilter`는 조회 요청 쿼리만 만들며, 실제 필터링은 API 연동 후 동작합니다.