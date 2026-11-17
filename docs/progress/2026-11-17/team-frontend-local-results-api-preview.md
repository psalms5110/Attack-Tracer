# Development Log — 2026-11-17 Local Detection / Incident / Timeline Frontend Preview

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-17 (KST) |
| Author | L_kkkxn |
| Work Area | Shared — Frontend / Visualization · Backend API Integration |
| Task | WEB-001 검증 결과의 프론트엔드 연계를 위한 선택적 Detection·Incident·Timeline API Preview 및 합성 브라우저 E2E |
| Status | In Progress (합성 Chromium E2E 성공; 실측 WEB-001 Kali 브라우저 화면 검증 대기) |
| Related Issue | N/A |
| Related PR / Commit | 본 작업 PR에서 기록 |
| Prerequisite | [2026-11-17 WEB-001 Detection–Incident PostgreSQL/API 실측 검증](detection-correlation-web001-result-api-integration.md) |

## 2. Objective & Background

2026-11-17 Kali 환경에서 WEB-001의 정제 Common Event 6건으로 DET-002 Detection 2건·Correlation 후보 1건·Incident Candidate 1건을 재구성했다. PostgreSQL Result Repository 저장·조회와 FastAPI Detection/Incident/Timeline 조회가 모두 일치했으며 `WEB001_API_INTEGRATION_VERIFIED` 출력이 확인됐다.

그러나 당시 프론트엔드는 Recent Events에만 선택적 로컬 API 경로가 있었고, Dashboard의 Recent Detections·Recent Incidents·요약 카드·Relationships·Evidence는 Mock을 사용하고 있었다. 실제 WEB-001 데이터가 화면까지 도착하는지는 별도 검증하지 않은 상태였다.

이번 단계에서는 기존 프론트엔드 담당자의 Mock Dashboard, EventFilter, Events API Preview 및 Sidebar를 보존하면서, 실측 데이터를 안전하게 확인할 수 있는 독립된 **옵트인(Opt-in) 로컬 Results Preview**를 추가한다. 인증 없는 개발 API를 외부에 공개하지 않고, 샘플과 실측 데이터를 혼합해 표시하지 않는 것을 원칙으로 한다.

## 3. Work Performed

### 3.1 현재 UI와 Backend 계약 확인

`frontend/src/components/DashboardContent.jsx`는 `mocks/detections.js`와 `mocks/incidents.js`를 기본 화면에 출력한다. `EventsApiPreview`만 버튼 클릭 후 `GET /api/v1/events`에 접근하는 구조였으므로 기존 영역 전체를 실측 화면으로 전환하지 않았다.

Backend에는 이미 아래 읽기 전용 경로가 구현되어 있다.

- `GET /api/v1/detections?limit=20&offset=0`
- `GET /api/v1/incidents?limit=20&offset=0`
- `GET /api/v1/incidents/{incident_id}/timeline`

로컬 Vite 개발 서버는 기존 `vite.config.js`의 Same-origin `/api` 프록시로 `127.0.0.1:8000` FastAPI에 연결된다. 새 API 라우터, DB 스키마, 저장소 코드를 만들거나 수정할 필요가 없었다.

### 3.2 최소 변경 UI 및 API Adapter

- [`LocalResultsApiPreview.jsx`](../../../frontend/src/components/LocalResultsApiPreview.jsx): 기존 Dashboard에 독립적인 Local API Preview를 배치한다. 초기에는 연결되지 않으며 사용자가 `Load local results`를 직접 클릭해야 실제 API 조회를 시작한다.
- [`resultsApi.js`](../../../frontend/src/utils/resultsApi.js): GET과 Same-origin 요청으로만 데이터를 가져온다. 응답 계약을 확인한 뒤 화면에 필요한 필드만 전달한다.
- [`DashboardContent.jsx`](../../../frontend/src/components/DashboardContent.jsx): 기존 Mock 패널과 Event 필터를 그대로 유지하면서 Preview 한 곳을 추가했다.
- [`frontend/README.md`](../../../frontend/README.md): 실제 Kali WEB-001 확인 방법과 민감정보·실험 범위 제약을 기록했다.

API 응답에서는 Detection ID·Rule ID·판정·심각도·Event ID 목록, Incident ID·상태·Event/Detection ID 목록·Reason 개수, Timeline의 Event ID·시간·카테고리만 제한적으로 선택한다. 자유 입력 Detection 사유·`matched_fields`, Incident 제목·Reason 설명, Timeline 자유 입력 라벨, 원본 `raw_ref`·`raw_event` 등을 화면 상태에 전달하지 않는다.

결과에 포함된 `event_ids`와 `detection_ids`는 식별자 참조이며, 실제 공격 성공이나 인과관계를 증명하지 않는다. Timeline 조회 시 선택한 Incident와 반환된 Incident ID가 동일하고 Timeline Event ID 집합이 Incident의 Event 참조와 일치해야 한다. 불일치는 오류 화면으로 처리하며 임의 샘플로 대체하지 않는다.

기본 동작:

```text
기존 Mock Dashboard                   (자동 API 호출 없음)
  └─ Local Detection / Incident API Preview
       ├─ [Load local results] → Detection / Incident 첫 20건 GET
       ├─ [View timeline] → 선택 Incident의 Event 참조 GET
       ├─ [Try again] → 연결 실패 시 명시적 재시도
       └─ [Hide local results] → 로컬 데이터 표시 중지
```

### 3.3 합성 회귀 및 CI Browser E2E 추가

- [`resultsApi.test.js`](../../../frontend/src/utils/resultsApi.test.js): JSON 응답 검증, 표시 허용 필드, 참조 불일치, 0건 응답, HTTP 503 및 JSON 형식 오류, Same-origin·요청 취소 신호를 검사한다.
- [`seed_ci_browser_events.py`](../../../backend/tests/seed_ci_browser_events.py): GitHub Actions의 기존 일회용 PostgreSQL에 가공 Event 25건과 별도 가공 Detection 2건·Incident 후보 1건을 추가한다. 운영 DB 또는 개인 Lab DB에서 이 Seed를 실행할 수 없도록 기존 환경 검사·빈 DB 요구를 유지한다.
- [`ci-results-browser.mjs`](../../../frontend/e2e/ci-results-browser.mjs): 실제 Chromium에서 옵트인, Detection·Incident 렌더링, Timeline 두 Event 참조, HTTP 503/재시도, 0건·Mock 비혼합을 확인한다.
- [`ephemeral-postgres-api.yml`](../../../.github/workflows/ephemeral-postgres-api.yml): 기존 Event Chromium E2E는 유지하고 Result Preview E2E 단계를 추가한다.

프론트엔드의 정식 Incidents/Detections 라우팅, 권한 관리, Evidence·Attack Path 상세 화면은 이번 기능에서 변경하지 않는다. 테스트에 필요한 Chromium/Playwright는 CI 전용 의존성을 사용하며 제품 `package.json`에 추가하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 기존 Backend·DB 기능 | 이전 [PostgreSQL/API 실측 검증](detection-correlation-web001-result-api-integration.md) | Passed: WEB-001 Detection 2/2, Incident 1/1, Reason 1/1, Timeline 2/2 |
| Frontend Node 계약/Projection 테스트 | GitHub Actions Frontend tests | Passed |
| Frontend Lint / Build | GitHub Actions Frontend tests, lint and build | Passed |
| Backend API 회귀 | GitHub Actions Backend API and ingestion regression tests | Passed |
| PostgreSQL↔FastAPI 일회용 CI | GitHub Actions Disposable PostgreSQL, Repository and FastAPI | Passed |
| 신규 Chromium Detection·Incident·Timeline E2E | [GitHub Actions Chromium CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/44061952210/job/133966105539) | Passed — 가공 Detection 2건·Incident 후보 1건·Timeline 2개 Event, 503/재시도·0건·Mock 비혼합 확인 |
| 실제 WEB-001 React 브라우저 화면 | Kali `127.0.0.1:5173`에서 로컬 실측 데이터 조회 | Not Tested — 사용자 환경에서 별도 확인 필요 |
| Browser 인증/접근 통제, 전체 Scenario B/Attack Path | 본 기능 범위 외 | Not Tested |

GitHub Actions Chromium 실행 로그에서 `RESULTS BROWSER E2E PASSED: synthetic PostgreSQL + FastAPI + Vite + Chromium`을 확인했다. 기존 Event 브라우저 E2E도 동일 실행에서 성공했다. 프론트엔드 단위·린트·빌드, 백엔드 회귀, 격리 PostgreSQL API 및 GitGuardian 검사도 성공했다.

CI의 가공 Event는 실제 WEB-001의 실측 증거가 아니다. Backend 실측 API 참조 검증과 합성 브라우저 E2E를 하나의 실제 E2E 성공으로 합산하지 않는다.

## 5. Deliverables

- [옵트인 Local API 패널](../../../frontend/src/components/LocalResultsApiPreview.jsx)
- [읽기 전용 응답 검증/필드 제한 Adapter](../../../frontend/src/utils/resultsApi.js)
- [Adapter 단위 테스트](../../../frontend/src/utils/resultsApi.test.js)
- [합성 Chromium E2E](../../../frontend/e2e/ci-results-browser.mjs)
- [CI용 합성 PostgreSQL Fixture](../../../backend/tests/seed_ci_browser_events.py)
- [CI Workflow](../../../.github/workflows/ephemeral-postgres-api.yml)
- [Frontend 실행/검증 안내](../../../frontend/README.md)

## 6. Issues & Limitations

- 기존 Dashboard에서 Incidents/Detections가 Mock이라는 사실을 유지한다. 새 Preview만 실제 로컬 API로 전환하며 통계 카드 수치에 실측 건수를 혼합하지 않는다.
- 오류 시 Mock 자료를 대신 제시하지 않고 오류 및 재시도 상태를 표시한다. API 응답 전체 원문을 콘솔이나 UI에 출력하지 않도록 설계했다.
- API 응답의 민감 필드 일부를 렌더링 전에 제거하지만 이 방식이 완전한 비밀정보 분류·마스킹 정책을 대신할 수는 없다. Backend 접근 통제·정제·감사 로그는 별도 정책이 필요하다.
- Results Preview는 최대 첫 20건만 노출하는 임시 검증 UI이며, 실무용 탐색·필터·상세·페이징 기능은 미완성이다.
- WEB-001의 Incident는 단일 HTTP 요청에 대한 두 센서의 복수 관측을 묶은 `candidate`이며, Attack Path·침해 성공·전체 Scenario B의 인과관계로 해석하지 않는다.
- 실제 Kali DB는 휘발성 `tmpfs`로 구성되어 있어 컨테이너 중지/재생성으로 데이터가 사라질 수 있다. 기존 CyberTrend 프로젝트 컨테이너·볼륨은 변경하지 않는다.

## 7. Next Steps & Dependencies

1. PR의 기존/신규 CI 통과 및 머지 상태를 확인한다.
2. 사용자가 Kali 저장소에서 소스 동기화 후 FastAPI·Vite를 루프백으로 구동한다. Dashboard의 `Load local results`로 실제 WEB-001 Detection 2건과 Incident 후보 1건을 확인하고 `View timeline`에서 두 Event 참조를 확인한다.
3. 수동 검증 출력·화면 상태를 남길 때 원본 로그·Cookie·인증 정보·비공개 Bridge·실제 IP 등 민감 데이터는 공개 저장소에 첨부하지 않는다.
4. Frontend 담당자의 정식 Incident/Detection 화면 구현과 별개로 Preview 결과를 인계한다. 정식 라우팅, 상세·권한·페이징·Evidence Drill-down은 담당 영역 계획과 합의하여 후속 구현한다.

## 8. References

- [Frontend README](../../../frontend/README.md)
- [FastAPI ↔ Frontend API Contract](../../specs/api-contract.md)
- [WEB-001 Result API 실측 검증](detection-correlation-web001-result-api-integration.md)
- [2026-11-15 Event Browser E2E](../2026-11-15/team-browser-e2e-postgres-api.md)
- [Progress Index](../README.md)
