# Development Log — 2026-11-20

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-20|
| Author | nagyeong-lee |
| Work Area | Frontend / Visualization |
| Task | Phase 4 리뷰 피드백 반영 (문서·Severity·마스킹) + Phase 5 Event/Detection 화면 + Phase 6 Incident 화면 |
| Status | Completed (Phase 6까지) |
| Related Issue | N/A (팀장 리뷰 피드백) |
| Related PR / Commit | #69, #70, #71, Phase 5 PR, Phase 6 PR |

## 2. Objective

- Phase 4 리뷰에서 받은 피드백 3건을 반영한다.
  1. 비어 있던 `screen-flow.md`, `wireframes.md` 작성
  2. Severity 5단계(`informational`, `critical` 포함) 표시 확인
  3. Evidence 화면 출력값의 민감정보 마스킹 일관성 확보 (`matched_fields` 포함)
- 지침서 Phase 5(Event / Detection 조회 화면)와 Phase 6(Incident 목록·상세)을 구현한다.
- 완료 조건: 지침서 8.5, 9.5 완료 확인 항목 충족, 로컬 test / lint / build 통과.

## 3. Work Performed

### 3.1 리뷰 피드백 반영

- **#69 문서**: `docs/frontend/screen-flow.md`(사용자 흐름, 화면 목록·경로, 화면별 필드 우선순위, 이동 규칙, 합의 필요 항목), `docs/frontend/wireframes.md`(화면별 텍스트 Wireframe, 컴포넌트 구조, Mock 파일 대응, 필수 상태 케이스) 작성.
- **#70 Severity**: 5단계 스타일은 이미 반영되어 있었음을 확인. 추가로
  - `getSeverityLabel()`: 배지 글자도 스타일과 같은 allowlist로 판단 (목록에 없는 값 → `Unknown`)
  - `SEVERITY_LEVELS`: 단계 목록 단일 출처
  - `SeverityBadge`: `Severity: <값>` 툴팁 / aria-label
  - `ui-naming.md` 4.3 표를 5단계로 갱신
- **#71 마스킹**: `matched_fields`는 이미 마스킹되어 있었으나 `process`, `host`, `user`, `raw_ref.source_id`, `event_id` 등 일부 출력값에 마스킹이 빠져 있었음.
  - `utils/evidenceView.js`: Event / Detection 전체를 렌더링 전에 한 번에 마스킹하고, 화면은 마스킹된 값만 사용
  - `EvidencePanel.jsx`: 출력 경로를 `show()` 하나로 통일

### 3.2 Phase 5 — Event / Detection 화면

- `react-router-dom` 도입. `Sidebar`를 `NavLink`로 변경 (URL 기준 메뉴 강조)
- 페이지: `EventListPage`, `EventDetailPage`, `DetectionListPage`, `DetectionDetailPage`
- 공통: `PageHeader`, `utils/routes.js`(ID 인코딩 경로), `utils/lookup.js`(ID 참조 조회), `mocks/sampleData.js`
- `EventTable` 행 클릭 → Event 상세. Dashboard에 있던 Event 표·필터·Evidence 샘플을 각 페이지로 이동

### 3.3 Phase 6 — Incident 화면

- 페이지: `IncidentListPage`, `IncidentDetailPage` (Overview / Timeline / Attack Path 탭, `?tab=` URL 유지)
- `StatusBadge`: `candidate`를 확정 사고처럼 보이지 않게 표시
- `resolveRefs()`: 참조 ID 순서 유지, 샘플에 없는 대상은 `Not available in sample data`로 표시
- `screen-flow.md`, `wireframes.md`를 Phase 5~6 구현 기준으로 갱신

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 단위 테스트 | `npm test` (Severity 3, evidenceView 7, routes/lookup 6 테스트 추가) | Passed |
| Lint | `npm run lint` | Passed (0 errors, 기존 경고 3건) |
| Build | `npm run build` | Passed |
| 화면 이동 | 브라우저: Detections → Detection 상세 → 관련 Event 상세 / Incidents → Incident 상세 → 관련 Detection | Passed |
| Not found | 브라우저: 존재하지 않는 ID 경로 → `Resource not found` | Passed |
| 마스킹 누락 방지 | 모든 필드에 가짜 민감값을 넣고 출력값에 원문이 없는지 확인하는 테스트 | Passed |
| GitHub Actions CI | PR 체크 | Not Tested (spending limit으로 job 미실행, 코드와 무관) |
| Correlation Reason이 있는 Incident 표시 | 샘플 `correlation_reasons`가 빈 배열 | Not Tested |

## 5. Deliverables

- 문서: `docs/frontend/screen-flow.md`, `docs/frontend/wireframes.md`, `docs/frontend/ui-naming.md`(4.3 갱신)
- 코드: `frontend/src/pages/*`, `frontend/src/components/{PageHeader,StatusBadge,Sidebar,EventTable,EvidencePanel,SeverityBadge,DashboardContent}.jsx`, `frontend/src/utils/{routes,lookup,evidenceView,severity}.js`, `frontend/src/mocks/sampleData.js`, `frontend/src/App.jsx`
- 테스트: `frontend/src/utils/{routes,evidenceView,severity}.test.js`
- PR: #69, #70, #71,#72,#73

## 6. Issues & Limitations

- Issue: PR #70 이후 GitHub Actions가 "spending limit" 에러로 실행되지 않음 (private 레포 Actions 무료 실행 시간 소진으로 추정).
  - Resolution: 미해결. 레포 소유자에게 Billing 확인 요청. 그동안 로컬 test / lint / build 결과를 PR에 기록.
- Limitation: 상세 화면은 API 연동(Phase 10) 전까지 샘플 데이터에서만 ID를 조회한다. Local API로 불러온 Event는 상세가 `Resource not found`일 수 있다.
- Limitation: `EvidencePanel`은 Event의 `raw_event`, `raw_ref`, `source_fields`를 읽지만, API 계약상 EventView에는 이 필드가 없고 Evidence API(`redacted_raw_event`)로 받아야 한다. Phase 9~10에서 맞춘다.
- Limitation: 기존 lint 경고 3건(`EventsApiPreview`, `LocalResultsApiPreview`의 set-state-in-effect)은 이번 범위에서 수정하지 않음.

## 7. Next Steps & Dependencies

- 다음 작업: Phase 7 Attack Timeline (Incident 상세 Timeline 탭), Phase 8 Attack Path
- 다른 담당 영역 전달 사항:
  - Backend: `react-router-dom` 의존성 추가 → 팀원 `npm install` 필요. Evidence API 응답과 EvidencePanel 입력 구조 정합 필요
  - Detection / Correlation: `correlation_reasons`가 있는 Incident 샘플(Scenario B) 요청
  - Backend / Detection: `detection-result-schema.md` 공유 요청 (Severity 값 목록 근거)
- 차단 요인: GitHub Actions Billing (레포 소유자 확인 필요)

## 8. References

- [Frontend / Visualization Guide](../../roles/frontend-visualization-guide.md) Phase 1~6
- [API Contract v0.1.0](../../specs/api-contract.md)
- [Incident Model v0.1.0](../../specs/incident-model.md)
- [UI Naming](../../frontend/ui-naming.md), [Screen Flow](../../frontend/screen-flow.md), [Wireframes](../../frontend/wireframes.md)