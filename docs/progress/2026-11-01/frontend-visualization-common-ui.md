# Development Log — 2026-11-01

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-01 |
| Author | nagyeong-lee |
| Work Area | Frontend / Visualization |
| Task | Phase 4 — 공통 UI 구조 구현 (Layout, 공통 Component, UI Naming 기준) |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [PR #16](https://github.com/psalms5110/2026-fall-semester-capstone/pull/16) |

## 2. Objective

- 분석 화면에서 반복 사용하는 공통 Layout과 Component 구현 (지침서 7장)
- API Contract v0.1 예제 구조를 그대로 사용하는 Mock Data로 공통 Component 동작 확인
- 화면 용어와 값 표시 규칙을 `docs/frontend/ui-naming.md`로 정리

## 3. Work Performed

- Tailwind CSS v4 설정: `@tailwindcss/vite` 플러그인 사용, `postcss.config.js` / `tailwind.config.js` 제거, `index.html`의 Tailwind v3 CDN 스크립트 제거
- 공통 Layout 구현: Sidebar (Dashboard / Incidents / Detections / Events), Header, 배경 글로우와 glass 스타일
- 공통 Component 구현
  - 표시: `SeverityBadge`, `Confidence`, `Timestamp`, `EntityLabel`, `EvidenceKindBadge`
  - 목록 / 상세: `EventTable`, `EvidencePanel`, `RelationshipList`
  - 조회 조건: `EventFilter` (계약의 `source_type`, `from`, `to`, `src_ip`만 지원)
  - 상태 화면: `LoadingState`, `ErrorState`, `EmptyState`
- 표시 규칙 반영
  - `null` 값은 임의로 채우지 않고 `Not scored` / `Unknown` / `Unknown time`으로 표시
  - Timestamp는 UTC로 통일 (`YYYY-MM-DD HH:mm UTC`)
  - Severity는 대소문자 구분 없이 처리 (계약 값은 소문자)
  - Observed / Inferred는 색, 글자, 실선 / 점선으로 함께 구분
  - Evidence의 Raw 값은 Password / Token / Cookie 등을 마스킹해서 표시
- Mock Data 추가 (`docs/specs/examples` 구조 그대로): Incident, Detection, Event 목록, Event(EventView), Evidence, Attack Path
- Dashboard에서 Events / Detections / Incidents 개수는 계약 응답과 Mock 배열에서 가져온 값만 사용하고, 계약에 없는 값 (평균 Confidence, 증감률 등)은 제거
- `docs/frontend/ui-naming.md` 작성

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Tailwind v4 스타일 적용 | `npm run dev` 화면에서 Layout, 카드, 배지 스타일 확인 | Passed |
| 공통 Component 표시 | Dashboard의 Incident / Detection / Event / Evidence / Relationship / Filter 샘플 영역 확인 | Passed |
| null / 빈 값 처리 | Severity `null` → `Unknown`, Confidence `null` → `Not scored`, Host / User `null` → `Unknown` 표시 확인 | Passed |
| Loading / Error / Empty 상태 | 임시 확인 화면에서 3종 표시 확인 후 임시 파일 삭제 | Passed |
| Production build | `frontend`에서 `npm run build` 실행: 41 modules transformed, built in 157ms, 오류 없음 | Passed |

## 5. Deliverables

- 생성/수정한 파일:
  - `frontend/vite.config.js`, `frontend/index.html`, `frontend/src/index.css`, `frontend/package.json`, `frontend/package-lock.json`
  - `frontend/src/components/`: `Layout`, `Sidebar`, `Header`, `DashboardContent`, `SeverityBadge`, `Confidence`, `Timestamp`, `EntityLabel`, `EvidenceKindBadge`, `EventTable`, `EventFilter`, `EvidencePanel`, `RelationshipList`, `LoadingState`, `ErrorState`, `EmptyState`
  - `frontend/src/utils/`: `severity.js`, `formatTime.js`, `formatLabel.js`, `maskSensitive.js`, `buildEventsQuery.js`
  - `frontend/src/mocks/`: `incidents.js`, `detections.js`, `events.js`, `evidence.js`, `attackPath.js`, `syntheticWebEvent.js`
  - `docs/frontend/ui-naming.md`
- PR / Commit: [PR #16](https://github.com/psalms5110/2026-fall-semester-capstone/pull/16) (`feat/frontend-common-ui`)

## 6. Issues & Limitations

- Issue: `index.html`의 Tailwind v3 CDN 스크립트와 v4 플러그인이 함께 로드되어 스타일이 어긋남
- Resolution: CDN 스크립트를 제거하고 v4 플러그인과 `index.css`만 사용
- Resolution: 삭제 PR로 제거한 뒤 터미널로 다시 올림 (커밋 기록은 이력으로 남음)
- Limitation: 모든 화면이 Mock Data 기반이며 Backend API 연동 전
- Limitation: `docs/specs/examples`에 Evidence 응답 예제가 없어, `api-contract.md`의 응답 항목 설명만 보고 Evidence Mock을 구성함
- Limitation: `EventFilter`는 조회 요청 쿼리만 만들고, 실제 필터링은 API 연동 후 동작함
- Limitation: Sidebar 메뉴 전환 (라우팅)은 아직 구현하지 않음

## 7. Next Steps & Dependencies

- 다음 작업: Phase 5 — Event / Detection 목록 및 상세 화면, 메뉴 전환을 위한 라우팅 추가
- 다른 담당 영역에 필요한 전달 사항 (Backend / Detection 확인 필요)
  - Incident 목록에 Source Entity / Target Host를 표시할 필드가 있는지 (v0.1 Incident 예제에 없음)
  - `evidence_kind` 허용 값이 `observed`, `inferred` 둘뿐인지
  - Confidence 형식 (숫자 / 등급)과 Severity 허용 값
  - `entity_type`, `source_type` 허용 값 목록
  - Evidence 응답 예제와 `redacted` 필드의 의미
- 선행 조건 또는 차단 요인: 위 확인 사항 중 Incident의 Source / Target 필드와 Confidence 형식은 Phase 6 화면 구성에 영향

## 8. References

- `docs/roles/frontend-visualization-guide.md` (Phase 4, 7장)
- `docs/specs/api-contract.md`
- `docs/specs/examples/` (events-list-response, synthetic-detection, synthetic-incident, synthetic-web-event, synthetic-attack-path)
- `docs/frontend/ui-naming.md`

---

작성 후 [`docs/progress/README.md`](../README.md)의 Index에도 반영한다.