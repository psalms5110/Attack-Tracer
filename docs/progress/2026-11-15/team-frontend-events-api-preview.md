# Development Log — 2026-11-15 / Optional Local Events API Preview

## 기본 정보

| 항목 | 값 |
| --- | --- |
| 작성일 | 2026-11-15 (KST) |
| 영역 | 팀 통합 / Frontend·Backend 계약 |
| Author | L_kkkxn |
| Frontend 담당 | nagyeong-lee |
| PR | [#49](https://github.com/psalms5110/2026-fall-semester-capstone/pull/49) |
| 상태 | 코드 구현 및 자동 계약 테스트 통과 / 실DB·브라우저 E2E 미검증 |

## 1. 확인한 현황

- Backend `GET /api/v1/events`는 이미 `backend/app/api/routes.py`에 Read-only API로 구현되어 있다. `EventView`는 Raw Event를 반환하지 않는다.
- Frontend `DashboardContent.jsx`는 기존 `EventTable`과 정적 Mock Events를 사용한다. Event Filter는 Query 문자열을 보여주는 데 그치며 실제 요청을 보내지 않는다.
- 따라서 기존 화면이나 Backend 코드를 전면 교체하지 않고, Event 목록에만 명시적 선택 방식의 로컬 API Preview를 추가했다.

## 2. 변경 사항

- `frontend/src/utils/eventsApi.js`: Read-only 동일 Origin `GET /api/v1/events`, JSON/페이지/이벤트 응답 구조 최소 확인, `EventView`에 정의된 필드만 새 객체로 복사한다. 예상치 못한 `raw_event`, `raw_ref`, `source_fields`는 UI에 전달하지 않는다.
- `frontend/src/utils/eventsApi.test.js`: Contract/Whitelisting/비정상 응답/서버 오류/빈 목록/Abort Signal/필터 쿼리 호출을 확인하는 신규 Node 테스트 9개.
- `frontend/src/components/EventsApiPreview.jsx`: 기본 Mock 그대로 표시하고, `Load local API` 선택 시에만 로컬 Events를 조회한다. 로딩/오류/재시도 및 `Use sample` 복귀를 제공한다.
- `frontend/src/components/DashboardContent.jsx`: EventTable 자리의 코드 몇 줄만 Preview Wrapper 호출로 대체. Summary·Incidents·Detections·Evidence·Relationship·Event Filter는 그대로 유지한다.
- `frontend/vite.config.js`: 로컬 개발 서버에서 `/api`를 `127.0.0.1:8000`으로 프록시. 운영 프록시는 별도 구성 대상.
- `frontend/README.md`: 사전 준비, 로컬 실행, 위험 및 한계 기록.

## 3. 검증 결과

| 항목 | 결과 |
| --- | --- |
| Frontend Node 단위 테스트 | 18개 통과 (신규 9개 포함) |
| Frontend lint / Vite build | 통과 |
| Backend API·Parser·Normalizer·Ingestion | 33개 통과 |
| GitGuardian Security Checks | 통과 |
| 실제 PostgreSQL, AWS, 인증, 브라우저에서의 API↔React 통합 | 미검증 |

첫 CI: [GitHub Actions #43713720567](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43713720567). 최종 PR 헤드에 문서 변경이 들어간 경우 Checks를 다시 확인해야 한다.

## 4. 보호한 기존 구현과 위험

- 기존 React 컴포넌트·Mock 예제·Filter Preview·Backend Schema/API/Repository·Lab 자료 변경 없음. 기존 팀원 Draft PR도 수정·종료하지 않는다.
- Backend에 연결된 상태에서만 실제 Event를 불러오며, UI의 다른 통계/Detection/Incident는 여전히 Sample이므로 데이터 혼합을 금지한다.
- 응답 구조를 검증해도 Backend 권한 관리/데이터 격리/실DB 연결 성공을 보증할 수 없다. 오류 원문(비밀 경로/SQL 내역)을 브라우저 사용자에게 노출하지 않는다.
- 실 데이터는 HTTPS, API 권한 정책, Same-origin Reverse Proxy를 갖춘 통제된 환경에서만 사용하도록 후속 작업한다.

## 5. 다음 단계

Event Filter 실제 요청 적용과 Pagination 계약을 작은 작업 단위로 검증한다. 그 뒤 Detection·Incident 데이터를 목록/상세에 연결하되 기존 Mock과 실데이터를 섞지 않고, 별도의 테스트 DB 및 브라우저 E2E 검증을 진행한다. 시스템 전체 진행률은 코드 존재만으로 높이지 않는다.

---

## 6. Optional Local API Preview 실행과 응답 계약 (2026-11-16 보강)

### 6.1 Preview가 필요한 이유와 데이터 흐름

기존 Dashboard의 통계·Incident·Detection은 Mock 자료이며, `Recent Events`의 **사용자 선택된 한 표만** `GET /api/v1/events`로 전환한다. React 전체를 자동 Live로 전환하면 사용자에게 서로 다른 기준의 데이터를 한 화면의 동일 Incident처럼 오해시킬 수 있어 선택적 Preview로 경계를 분리했다.

```text
Default: React Dashboard → Sample Events → 기존 EventTable
사용자가 Load local API 클릭
    → EventsApiPreview
    → eventsApi.js (GET /api/v1/events?limit=20&offset=0)
    → Vite /api 개발 프록시
    → 127.0.0.1:8000 FastAPI (별도 DB 설정 필요)
    → 계약 검증 → EventTable
실패: 오류 상태·Retry 안내, Sample 데이터로 자동 전환하지 않음
```

### 6.2 계약 검증에서 제외할 원본 필드

`eventsApi.js`는 EventView에서 지원하는 `event_id`, `timestamp`, `source_type`, `event_category`, `event_action`, Host/Network 요약, HTTP Method·URL·Status만 허용 목록으로 전달한다. API 응답에 예상치 못하게 `raw_event`, `raw_ref`, `source_fields`가 들어오더라도 EventTable에는 복사하지 않는다. 빈 `items: []`는 빈 Event 결과이며 Mock으로 대체할 이유가 아니다.

### 6.3 로컬 재현: Mock부터 확인

```bash
cd ~/Projects/2026-fall-semester-capstone/frontend
npm ci
node --test src/utils/eventsApi.test.js
npm run lint
npm run build
npm run dev
```

기본 브라우저 주소는 `http://localhost:5173/`이다. **프론트엔드만 실행하면 Mock 화면을 볼 수 있고, Local API는 정상 조회되지 않을 수 있다.** 실제 Preview는 격리된 PostgreSQL 환경과 FastAPI를 별도로 시작한 뒤 사용자가 `Load local API`를 선택할 때만 동작한다. DB 연결 없이 Preview 버튼으로 실데이터가 나온다고 주장하지 않는다.

### 6.4 장애 분석 순서

| 현상 | 먼저 확인할 부분 | 금지할 추정 |
| --- | --- | --- |
| 기본 Sample 표시 | 정상 초기 상태 | API 연결 성공으로 간주하지 않음 |
| Local API 요청 실패 | 127.0.0.1:8000 서비스, Vite 프록시, API HTTP Status | Backend 테이블을 임의 삭제/재생성하지 않음 |
| HTML 또는 잘못된 JSON | API 대신 Vite Fallback 반환 여부 | 잘못된 응답을 Event로 표시하지 않음 |
| 응답 0건 | 조회 조건·DB에 실제 저장된 Event | 빈 목록을 Mock으로 보완하지 않음 |
| Response에 Raw 필드 | EventView Whitelist | 원본 Evidence를 Event 목록에 표시하지 않음 |

실제 DB→FastAPI→Chromium 연결은 이 작업 당시 **미검증**이며, 후속 [브라우저 E2E PR #53](team-browser-e2e-postgres-api.md)에서 합성 데이터로 별도 확인한 결과와 구분한다.
