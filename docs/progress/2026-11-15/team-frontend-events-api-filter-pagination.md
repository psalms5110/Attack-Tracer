# Development Log — 2026-11-15 / Events API Filter & Pagination Integration

## 기본 정보

| 항목 | 내용 |
| --- | --- |
| 날짜 | 2026-11-15 (KST) |
| 영역 | Team Integration / Frontend / Backend API Contract |
| 작업 | 기존 EventFilter와 Read-only Events API Preview의 연결 및 페이지네이션 |
| Author | L_kkkxn |
| Frontend 담당 | nagyeong-lee |
| 상태 | Completed (unit/contract CI), 실제 DB 및 브라우저 E2E 미검증 |
| PR | [#50](https://github.com/psalms5110/2026-fall-semester-capstone/pull/50) |
| 자동 검사 | [GitHub Actions #43716482773](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43716482773) |

## 관찰 및 결정

- 기존 `DashboardContent.jsx`에 `EventFilter`의 Query 상태는 이미 존재했지만 `EventsApiPreview.jsx`는 독립적으로 `buildEventsQuery({})`만 전송해 필터를 적용하지 않았다.
- `EventTable`은 목록·건수·offset을 표시하지만, API Preview에는 Previous/Next 제어가 없었다.
- 새 구조로 전면 교체하지 않고, 기존 `query`를 Preview의 Prop으로 전달한다. `EventFilter`·`EventTable` 자체는 변경하지 않는다.
- 모든 API 호출은 기존처럼 사용자 `Load local API` 선택 이후에만 시작한다. 기존 Mock 화면과 타 영역의 Mock 통계는 유지한다.

## 구현

1. `frontend/src/components/DashboardContent.jsx`: 기존 Query를 Preview에 전달하고 Page 변경 Callback은 `offset`만 변경한다. Apply/Reset은 이미 `buildEventsQuery()`로 기본 offset=0을 만들므로 기존 구현을 그대로 활용한다.
2. `frontend/src/components/EventsApiPreview.jsx`: Query/Retry 변경 시 GET 재호출, 요청 취소, 상태별 Loading/Error/Empty 유지. 응답을 해당 Query와 묶어 이전 조건 결과를 새 결과로 오표시하지 않는다. 페이지 응답의 `limit`·`offset`·`total`을 통해 Previous/Next를 활성화한다.
3. `frontend/src/utils/eventsPagination.js`: Query의 필터·limit은 유지하고 offset만 수정하는 순수 함수 및 Pagination 계산 함수.
4. `frontend/src/utils/eventsPagination.test.js`: 필터 유지, Apply/Reset offset 초기화, 첫/중간/마지막 페이지, 결과 0건, 유효하지 않은 offset 등 신규 테스트 6건.
5. `frontend/README.md`: 사용법, Mock/API 분리, 유효한 검증 범위와 미검증 사항.

## 검증 결과

| 항목 | 결과 |
| --- | --- |
| Frontend Node 단위 테스트 | 24 passed (기존 18 + 신규 6) |
| Frontend lint / Vite build | Success |
| Backend API/Parser/Normalizer/Ingestion | 33 passed, warning 1 |
| GitGuardian Security Checks | Success |
| 실제 PostgreSQL·Browser E2E·인증/권한 | 미검증 |

GitHub Actions의 최초 기능 Commit 검사는 성공했다. 문서 변경을 포함한 최종 PR HEAD의 검사 결과도 병합 전에 확인한다.

## 팀원 영역 보호 및 제한

- Backend API·Repository·Schema/DB, Lab 원본, React 공통 UI와 기존 `EventFilter`/ `EventTable` 코드를 수정하지 않았다.
- Sample 선택 시 모든 Preview 결과는 기존 Mock 데이터로 남는다. API 오류 시에는 Sample 결과를 묵시적으로 대체하지 않는다.
- `datetime-local` 입력은 기존 UI가 표시한 UTC 값을 문자열로 처리한다. 실제 브라우저와 사용자 타임존의 시각 입력 해석은 별도 E2E 테스트가 필요하다.
- API 데이터의 인증·접근 제어·저장 여부·실제 반환 품질은 별도 Backend 및 통합 검증 범위다.
- 통합 환경 검증과 실제 Incident/Attack Path 동작이 아직 완료되지 않아 전체·Frontend 퍼센트는 현재 추정치(전체 55%, Frontend 40%)를 유지한다.

## 다음 작업

사전에 승인한 격리된 PostgreSQL 테스트 DB에서 최소 Event Dataset을 제공한 후, 실제 FastAPI를 시작하고 브라우저에서 Sample→Local API 전환, Apply/Reset, 다음/이전 페이지, 빈 결과와 오류를 확인한다. 이어서 Detection/Incident 조회 경로를 실데이터 기반으로 통합하되 기존 Mock과 명확히 구분한다.

---

## 필터 상태·페이지 이동 재현 및 경계 검증 (2026-11-16 보강)

### 기존 UI를 유지한 연결 구조

`DashboardContent.jsx`는 기존 `EventFilter`의 Apply/Reset으로 생성한 Query 문자열을 `EventsApiPreview`의 `query` Prop으로 전달한다. `EventsApiPreview`는 사용자가 `Load local API`를 선택한 뒤에만 요청을 실행한다. Previous/Next는 `eventsPagination.js`의 `withEventsOffset(query, offset)`를 호출해 기존 `source_type`·`from`·`to`·`src_ip`·`limit`을 그대로 보존하며 `offset`만 변경한다.

```text
EventFilter Apply / Reset
     ↓ buildEventsQuery(filters)
     ↓ source_type, from, to, src_ip, limit=20, offset=0
DashboardContent.query
     ↓ (API 모드일 때만)
EventsApiPreview.fetchEventsPage(query)
     ↓ PostgreSQL에 기록된 Event 목록
Next / Previous → withEventsOffset(기존 query, 다음 offset)
```

### 함수 사용 예시와 예상 Query

```javascript
import { buildEventsQuery } from './src/utils/buildEventsQuery.js';
import { withEventsOffset } from './src/utils/eventsPagination.js';

const first = buildEventsQuery({ source_type: 'nginx' });
const second = withEventsOffset(first, 20);
// first:  source_type=nginx&limit=20&offset=0
// second: source_type=nginx&limit=20&offset=20
```

이 예시는 현재 함수들의 반환 규칙을 설명하는 **정적 예시**이며 당시 E2E 실행 출력으로 기록한 것이 아니다.

### 재현 명령 및 검증 기준

```bash
cd ~/Projects/2026-fall-semester-capstone/frontend
npm ci
node --test src/utils/eventsPagination.test.js
node --test src/utils/eventsApi.test.js
npm run lint
npm run build
```

| 상황 | 기대 동작 |
| --- | --- |
| Apply 새로운 필터 | 기존 페이지 번호가 아니라 `offset=0`에서 시작 |
| Reset | 기존 필터 제거 + 첫 페이지 |
| 첫 페이지 | Previous 비활성화 |
| 마지막 페이지 / 0건 | Next 비활성화 |
| 필터 변경 중 이전 API 응답 도착 | `AbortController` 및 Query별 상태로 이전 결과의 오표시 차단 |
| API 오류 | Error 표시 후 Retry, Mock 데이터로 묵시적 대체 금지 |

실제 브라우저에서 이 동작을 검증한 것은 [후속 PR #53](team-browser-e2e-postgres-api.md)이며, 이 작업 당시 PR #50의 Unit/Contract 검사와 구분한다. 사용자 로컬 타임존의 `datetime-local` 입력에 대한 해석 정책과 실제 인증/인가 검증은 별도 범위다.
