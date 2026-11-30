# Development Log — 2026-11-28

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-28 (KST) |
| Author | nagyeong-lee |
| Work Area | Frontend / Visualization |
| Task | Frontend / Dashboard 기능 개선 요청서 1차 반영: 데이터 모드 통합, Local API 연동(Dashboard·목록·상세), Timeline·Attack Path 그래프 |
| Status | In Progress (1차 구현 완료, 기준 브랜치·PR 대상 확인 대기) |
| Related Issue | N/A (Frontend_Dashboard_Improvement_Request.md, 2026-11-25 기준) |
| Related PR / Commit | 작업 브랜치 `feat/frontend-local-data` (PR #106 head 기준), PR 미생성 |

## 2. Objective

- 요청서 7장 개발 순서 1~3을 반영한다.
  1. Sample / Local API 데이터 모드 통일, Dashboard 실데이터, 목록·상세 연동
  2. Incident → Detection / Event → Evidence Metadata 연결
  3. Timeline 및 Attack Path 그래프
- 지침서 기준으로는 Phase 7(Timeline), 8(Attack Path), 9(Evidence), 10(Backend API 연동)에 해당한다.
- 완료 조건: 기존 디자인·Sample 화면 유지, Local 오류 시 Mock 대체 없음, 기존 단위 테스트와 E2E가 의존하는 화면 구조 유지, 로컬 test / lint / build 통과.

## 3. Work Performed

### 3.1 기준 브랜치 확인

- `main`에는 Local 화면(`LocalIncidentDetail`, `LocalAttackPathPanel`, `LocalEventDetail`)이 없고, 통합 후보 PR #105 → #106에만 존재함을 확인했다. (`git diff --stat main pr-105 -- frontend`: 21 files)
- #107은 #106 위의 평가 지표 전용 PR(UI/API 변경 없음)이므로, Frontend 작업 기준은 **#106 head**로 정했다. 요청서 마지막 문단의 "main과 통합 후보 비교 후 Frontend 작업 브랜치 기준 통합"에 따름.

### 3.2 데이터 모드 (요청서 5.1)

- `utils/dataMode.js`: URL `?source=local` → `local`, 그 외 `sample`. `withMode()`로 링크에 모드 유지, 상세에서 모드 전환 시 목록으로 이동.
- `Header`: `Sample` / `Local API` 전환 버튼과 모드 표시를 모든 경로에 적용. `Sidebar` 메뉴, `PageHeader` 배지, 목록·상세·탭 링크가 모드를 유지.
- 기본값은 Sample. Local은 명시적 선택 시에만 요청하며 실패 시 Mock으로 대체하지 않는다.

### 3.3 Local API 연동 (요청서 1.1, 1.5, 2.1, 2.2, 3.1, 3.2, 4.1, 4.3)

- `resultsApi.js`: `fetchDetectionsPage`, `fetchIncidentsPage`(limit 1~100 / offset, 응답의 paging 일치 검증), `fetchLocalDetectionDetail`(ID 일치 검증), `fetchCollectionTotal`(limit=1 `total`). 기존 안전 projection 유지: `title`, `reason`, `matched_fields`, Reason `description` 미전달. `detection_type`, `rule_version`은 코드 형식(`^[a-z0-9_]+$`, `x.y.z`)만 허용.
- `hooks/useLocalRequest.js`: 요청 취소, 이전 ID·페이지·재시도 응답 무시, 오류 본문 미노출.
- Local Dashboard: 카드 3개(API `total`, 오류 시 `Unavailable` + Retry, Incident는 `Incident Records`), Recent Incidents / Detections 각 5건(서버 정렬 유지, Local 상세 링크).
- Local 목록: Incident / Detection 표 + `Pager`(Previous / Next).
- Local 상세: Detection 상세 신규(관련 Event **전체** 링크, 근거 필드는 계약 전 미표시 안내). Incident 상세의 Detection / Event 참조와 Reason별 `event_ids`를 Local 상세 링크로 변경. Event 상세는 기존 Evidence Metadata 조회 유지.
- Events 페이지: Local 모드에서 API 조회로 시작, 디버그 요청 문자열은 접이식으로 변경.
- Sample Dashboard의 기존 `LocalResultsApiPreview`는 E2E 회귀 테스트를 위해 Sample 모드에 유지하고, Local 모드에서는 중복 표시하지 않는다.

### 3.4 Timeline / Attack Path (요청서 2.3, 2.4)

- `AttackTimeline`(두 모드 공용): 세로 Timeline, **서버 반환 순서와 정밀도 유지**(클라이언트 재정렬 없음), 같은 시각 표시, 항목 → 같은 모드 Event 상세. Local은 `label` 대신 `<Category> event` 표시.
- `AttackPathGraph`(두 모드 공용, SVG): API가 준 Node / Edge만 저장 방향대로 표시. Observed 실선, Inferred 점선, 알 수 없는 값은 회색 점선(Observed처럼 그리지 않음). 라벨 없는 Node는 `Host 1`, `Activity 2` 같은 타입별 별칭. Edge 선택 → Evidence Kind, Reason ID, 관련 Event 링크. Node 선택 → 연결된 Edge와 참조 Event.
- `LocalAttackPathPanel`: 기존 검증(`fetchLocalAttackPath`)과 관계 목록을 유지하고 그래프를 추가.
- 기존 버그 수정: `RelationshipList`가 알 수 없는 `evidence_kind`를 초록 실선(Observed)으로 그리던 문제, `EvidenceKindBadge`의 상속 키(`constructor` 등) 처리.

### 3.5 Dashboard 차트 (요청서 1.2, 1.6)

- Log Source 분포: Suricata(Network) / Nginx(Web) / auditd(Host)별 Events API `total`을 가로 막대로 표시. 비율은 같은 조회의 전체 `total` 기준이며, 전체 0건이면 N/A, 합계가 맞지 않으면 생략. 막대 선택 시 `/events?source_type=…`로 이동해 필터가 채워진 상태로 조회. Sample 모드는 Sample 목록 기준으로 따로 계산.
- Attack Path 미리보기: Local Dashboard에서 최근 Incident를 선택했을 때만 상세·Attack Path를 조회해 그래프로 표시. Incident 없음 / 저장된 Path 없음 / API 오류를 구분하고 `View Incident`, `View Attack Path`로 이동.
- 요청서 1.3 Rule 차트, 1.4 Severity 차트는 전체 집계 API가 없어 구현하지 않았다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 단위 테스트 | `npm test` (데이터 모드 4, Local 페이지 API 7, Timeline·Attack Path 11, Log Source 5 테스트 추가, 기존 테스트 포함) | Passed (94 / 94, 로컬 확인 필요) |
| Lint | `npm run lint` | Passed (0 errors, 기존 경고 3건) |
| Build | `npm run build` | Passed |
| Sample 화면 | 브라우저: Dashboard, Incident 상세 Timeline·Attack Path 탭, Node / Edge 선택, Event 링크 | Passed |
| 모드 전환 | 브라우저: Header `Local API` / `Sample` 전환, Sidebar 이동 시 `?source=local` 유지 | Passed |
| Local 오류 상태 | 브라우저: Backend 미실행 시 카드 `Unavailable`, 목록 Error State, Mock 대체 없음 | Passed |
| Local 실데이터 화면 | Backend + 합성 Scenario B DB로 Dashboard·목록·상세·그래프 확인 | Not Tested |
| E2E (Chromium) | GitHub Actions 일회용 DB 환경 | Not Tested (로컬 실행 불가, 기존 E2E가 의존하는 화면 문구·구조는 유지) |

## 5. Deliverables

- 코드: `frontend/src/utils/{dataMode,routes,resultsApi,timeline,attackPath,evidenceKind,logSource}.js`, `frontend/src/components/{LogSourceChart,LocalPathPreview}.jsx`, `frontend/src/hooks/{useDataMode,useLocalRequest}.js`, `frontend/src/components/{Header,Sidebar,PageHeader,Pager,LocalDashboard,DashboardContent,LocalIncidentList,LocalDetectionList,LocalDetectionDetail,LocalIncidentDetail,LocalEventDetail,LocalAttackPathPanel,AttackTimeline,AttackPathGraph,EvidenceKindBadge,RelationshipList,EventsApiPreview}.jsx`, `frontend/src/pages/*`, `frontend/src/mocks/{sampleData.js,mockTimeline.json}`
- 테스트: `frontend/src/utils/{dataMode,localPagesApi,incidentViews,logSource}.test.js`
- 문서: `docs/frontend/ui-naming.md`(12.1 데이터 모드, 6장·6.1·11장), `docs/frontend/screen-flow.md`, `docs/frontend/wireframes.md`
- 커밋: 데이터 모드 / Dashboard·목록·상세 / Timeline·Attack Path / 문서 / Dashboard 차트, PR 미생성

## 6. Issues & Limitations

- Issue: 요청서는 #105 기준이나 이후 #106(통합 최종 후보)이 생성됨. → #106 head 기준으로 작업, PR 대상(#106 브랜치 또는 #106 머지 후 main)은 팀장 확인 대기.
- Limitation: Local 실데이터 화면과 Chromium E2E는 로컬에서 검증하지 못했다. GitHub Actions도 spending limit 문제로 미실행 상태일 수 있다.
- Limitation: 안전한 표시 계약 전까지 Local에서 Incident 제목, Reason 설명, Detection 근거(`reason`, `matched_fields`), Event 상세 필드(네트워크·HTTP·Host), Timeline·Node 라벨, Edge relation을 표시하지 않는다.
- Limitation: Rule / Severity / Status별 집계·필터 API가 없어 해당 차트·필터는 구현하지 않았다.
- Limitation: Attack Path 그래프의 다수 노드 배치는 Sample(노드 2개)로만 확인했다. 합성 Scenario B(노드 9, Edge 11)로 재확인 필요.
- Limitation: 기존 lint 경고 3건(`EventsApiPreview`, `LocalResultsApiPreview`의 set-state-in-effect)은 이번 범위에서 수정하지 않음.

## 7. Next Steps & Dependencies

- 다음 작업: Local 실데이터로 화면 확인(Phase 11), 표시 계약 합의 후 숨긴 필드 표시, Rule / Severity 차트(집계 API 협의 후)
- 다른 담당 영역 전달 사항:
  - 팀장: 작업 기준(#106)과 PR 대상(A: #106 브랜치 / B: #106 머지 후 main) 확인 요청
  - Backend / Detection: 표시 허용 범위 협의 (Incident `title`, Reason `description`, Detection `reason`·`matched_fields`, Event 상세 필드, Timeline `label`, Node `label`, Edge `relation`)
  - Backend: Rule / Severity / Status별 집계 API와 Detection·Incident 목록 필터 계약 협의
- 차단 요인: PR 대상 브랜치 확인, GitHub Actions Billing

## 8. References

- Frontend / Dashboard 기능 개선 요청서 (2026-11-25, `main` `b35dc85` / PR #105 `a5e13a1` 기준)
- [Frontend / Visualization Guide](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/roles/frontend-visualization-guide.md) Phase 7~10
- [API Contract v0.1.0](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/specs/api-contract.md)
- [UI Naming](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/frontend/ui-naming.md), [Screen Flow](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/frontend/screen-flow.md), [Wireframes](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/frontend/wireframes.md)
