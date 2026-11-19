# Frontend Wireframes / Component Structure

## 1. 목적

MVP 화면의 레이아웃, 컴포넌트 구성, 사용하는 Mock Data를 정리한다.
지침서 Phase 3(Wireframe 및 Mock Data)의 산출물이다. 화면 목록과 흐름은 [screen-flow.md](screen-flow.md), 표시 규칙은 [ui-naming.md](ui-naming.md)를 따른다.

> 아래 그림은 배치를 설명하기 위한 텍스트 Wireframe이다. 실제 스타일과 다를 수 있다.

## 2. 공통 Layout

```text
┌──────────────────────────────────────────────────────────────┐
│ Header: Project Name          Data Mode: Mock Data (Sample)  │
├────────────┬─────────────────────────────────────────────────┤
│ Dashboard  │ Page Title  [Sample Data]                       │
│ Incidents  │ ─────────────────────────────────────────────── │
│ Detections │                                                 │
│ Events     │   Page Content                                  │
│            │   (Table / Detail / Tabs)                       │
│            │                                                 │
└────────────┴─────────────────────────────────────────────────┘
```

- 메뉴 순서는 분석 흐름 기준으로 `Dashboard → Incidents → Detections → Events`
- Mock 사용 중에는 Header와 제목 옆에 Sample 표시 (ui-naming.md 10장)

## 3. Event List

```text
Events  [Sample Data]
┌──────────────────────────────────────────────────────────────┐
│ Source Type [▼ All]  From (UTC) [    ]  To (UTC) [    ]      │
│ Source IP [          ]                     [Apply] [Reset]   │
└──────────────────────────────────────────────────────────────┘
┌──────────────────┬────────┬──────────┬──────────────┬────────────────────────┐
│ Timestamp (UTC)  │ Source │ Category │ Action       │ Source → Destination   │ HTTP
├──────────────────┼────────┼──────────┼──────────────┼────────────────────────┤
│ 2026-10-14 12:48 │ Nginx  │ Web      │ Http Request │ IP 192.0.2.10 → Unknown│ GET / 200
└──────────────────┴────────┴──────────┴──────────────┴────────────────────────┘
Showing 1–20 of 1                                   [< Prev] [Next >]
```

- 행 클릭 → Event Detail
- HTTP Status Code에는 색을 입히지 않는다

## 4. Event Detail + Evidence Panel

```text
← Events / evt_base001_nginx_001
┌─ Event ──────────────────────────┐ ┌─ Evidence ────────────────────────┐
│ Timestamp   2026-10-14 12:48 UTC │ │ [View Evidence]                    │
│ Source Type Nginx                │ │                                    │
│ Category    Web                  │ │ Source Type  Nginx                 │
│ Action      Http Request         │ │ Raw Ref      BASE-001 / ...#L1     │
│ Source      IP 192.0.2.10        │ │ Redacted     Yes                   │
│ Destination Unknown              │ │ ┌ Raw View ──────────────────────┐ │
│ Host/User/Process  Unknown       │ │ │ (masked raw event)             │ │
│ HTTP  GET  /  200                │ │ └────────────────────────────────┘ │
└──────────────────────────────────┘ └────────────────────────────────────┘
```

- 현재 구현은 Evidence를 상세에 바로 표시한다. Evidence API 연동(Phase 9~10) 시 버튼 조회 방식(`Evidence not loaded`)을 다시 검토한다
- 구조화 View와 Raw View를 분리한다
- 화면에 출력하는 Raw 값은 모두 `maskSensitive()`를 거친다

## 5. Detection List / Detail

```text
Detections  [Sample Data]
┌──────────────────┬────────────────────┬──────────┬─────────┬──────────────┐
│ Detected (UTC)   │ Type               │ Severity │ Rule    │ Events       │
├──────────────────┼────────────────────┼──────────┼─────────┼──────────────┤
│ 2026-10-14 15:00 │ Web Attack Attempt │ [Medium] │ DET-002 │ 1            │
└──────────────────┴────────────────────┴──────────┴─────────┴──────────────┘
```

```text
← Detections / det_synthetic_001
┌─ Detection ──────────────────────────────────────────────────┐
│ Web Attack Attempt   [Medium]   Confidence: Not scored        │
│ Rule        DET-002 (v0.1.0)                                  │
│ Assessment  Attack Attempt                                    │
│ Detected    2026-10-14 15:00 UTC                              │
├─ Reason ─────────────────────────────────────────────────────┤
│ (서버 reason 문장 그대로)                                     │
├─ Matched Fields ─────────────────────────────────────────────┤
│ http.url_path   /vulnerabilities/sqli/?id=1%27   (masked)     │
├─ Related Events ─────────────────────────────────────────────┤
│ evt_synthetic_web_001  →                                      │
└──────────────────────────────────────────────────────────────┘
```

## 6. Incident List

```text
Incidents  [Sample Data]
┌───────────────────────────────┬───────────┬──────────────────┬──────────┬──────────────┬────────────┐
│ Title                         │ Status    │ Start – End(UTC) │ Severity │ Confidence   │ Detections │
├───────────────────────────────┼───────────┼──────────────────┼──────────┼──────────────┼────────────┤
│ 가상 Web Attack Attempt 검토… │ Candidate │ 15:00 – 15:00    │ Unknown  │ Not scored   │ 1          │
└───────────────────────────────┴───────────┴──────────────────┴──────────┴──────────────┴────────────┘
```

## 7. Incident Detail

```text
← Incidents / inc_synthetic_001
가상 Web Attack Attempt 검토 후보   [Candidate]  [Unknown]  Confidence: Not scored
2026-10-14 15:00 UTC – 2026-10-14 15:00 UTC

[ Overview ] [ Timeline ] [ Attack Path ]
┌─ Correlation Reasons ────────────────────────────────────────┐
│ No correlation reasons found.                                 │
├─ Detections (1) ─────────────────────────────────────────────┤
│ det_synthetic_001  Web Attack Attempt  [Medium]  →            │
├─ Events (1) ─────────────────────────────────────────────────┤
│ evt_synthetic_web_001  2026-10-14 15:00 UTC  →                │
└──────────────────────────────────────────────────────────────┘
```

### 7.1 Timeline 탭 (Phase 7)

```text
2026-10-14 15:00 UTC  ● Web Attack Attempt (synthetic)   [Web]   →
                      │
2026-10-14 15:04 UTC  ● ...                                       →
```

- `observed_at` 순서, 서버 `label` 그대로 표시
- Scenario B 4단계를 고정으로 그리지 않는다. 받은 항목만 그린다

### 7.2 Attack Path 탭 (Phase 8)

```text
 [IP 192.0.2.30] ───── http_request (Observed, 실선) ─────▶ [SVC DVWA HTTP]
       ┆
       ┆ (Inferred, 점선)
       ▼
   [PROC ...]

 Edge 선택 시: Relation / Evidence Kind / Reason / Events →
```

- `inferred`인데 `reason_id`가 `null`이면 경고 문구 표시 (ui-naming.md 6장)

## 8. Component 구조

### 8.1 현재 구현 (Phase 6 완료 시점)

```text
src/
├─ App.jsx                 BrowserRouter + Layout + Routes (screen-flow.md 3장 경로)
├─ pages/
│  ├─ EventListPage, EventDetailPage
│  ├─ DetectionListPage, DetectionDetailPage
│  └─ IncidentListPage, IncidentDetailPage (Overview / Timeline / Attack Path 탭)
├─ components/
│  ├─ Layout, Header, Sidebar(NavLink)               공통 Layout
│  ├─ PageHeader                                     제목 + Sample Data 배지 + 뒤로가기
│  ├─ DashboardContent                               요약 지표 + Recent 목록
│  ├─ SeverityBadge, StatusBadge, Confidence,
│  │  EvidenceKindBadge                              배지·라벨
│  ├─ Timestamp, EntityLabel                         공통 값 표시
│  ├─ LoadingState, ErrorState, EmptyState           상태 화면
│  ├─ EventFilter, EventTable, EventsApiPreview      Event 목록
│  ├─ EvidencePanel                                  Evidence 표시 (evidenceView로 일괄 마스킹)
│  ├─ RelationshipList                               관계(Edge) 목록
│  └─ LocalResultsApiPreview                         API 연동 미리보기
├─ mocks/                  9장 참고 (sampleData.js: 상세 화면 조회용 묶음)
└─ utils/
   ├─ routes, lookup                                 상세 경로·ID 참조 조회
   ├─ evidenceView, maskSensitive                    Evidence 표시 데이터·마스킹
   ├─ severity, formatLabel, formatTime              표시 변환
   ├─ buildEventsQuery, eventsPagination             필터·페이지 쿼리
   └─ eventsApi, resultsApi                          API Client
   (*.test.js: 각 util 단위 테스트)
```

### 8.2 Phase 7~8에서 추가할 것

- `AttackTimeline` (Incident 상세 Timeline 탭)
- `AttackPathGraph`, `EdgeDetail` (Incident 상세 Attack Path 탭)
- 새 파일이 생기면 이 장을 갱신한다

## 9. Mock Data

`src/mocks/` 파일은 API 계약 예시(`docs/specs/examples/`)와 같은 구조를 유지한다.

| 화면 | Mock 파일 | 기준 계약 예시 |
|---|---|---|
| Event List / Detail | `events.js`, `syntheticWebEvent.js` | `events-list-response.json`, `synthetic-web-event.json` |
| Detection | `detections.js` | `synthetic-detection.json` |
| Incident | `incidents.js` | `synthetic-incident.json` |
| Timeline | `mockTimeline.json` | `synthetic-timeline.json` |
| Attack Path | `attackPath.js`, `mockAttackPath.json` | `synthetic-attack-path.json` |
| Evidence | `evidence.js`, `mockEvidence.json` | api-contract.md Evidence 응답 |

> Attack Path·Evidence는 `.js`와 `.json`이 함께 있다. 하나로 정리할지 Phase 5 중에 확인한다.

### 9.1 반드시 포함할 상태 케이스

| 케이스 | 확인할 표시 |
|---|---|
| `confidence: null` | `Not scored` |
| `severity: null` / 알 수 없는 값 | `Unknown` 배지 |
| Severity 5단계 (`informational`~`critical`) | 각각 고유 배지 |
| `http: null` (웹 외 Event) | `—` |
| `src_ip`, `host` 등 `null` | `Unknown` |
| `correlation_reasons: []` | `No correlation reasons found.` |
| 빈 목록 (`items: []`) | `No <항목> found.` |
| `redacted_raw_event: null` | `Raw event is not included in this evidence record.` |
| `inferred` + `reason_id: null` | 경고 문구 |
| 민감값 포함 `matched_fields` / Raw | `[REDACTED]` |
| API `404` / `422` | Error State |

Mock은 화면 검증용 가상 데이터이며 실제 탐지나 침해 성공의 증거가 아니다.

## 10. 변경 이력

| 날짜 | 변경 | 작성 |
|---|---|---|
| 2026-11-20 | 초안 작성 (Phase 3 산출물) | Frontend |
| 2026-11-20 | 8장 Phase 6 기준 구조로 갱신, 4장 Evidence 표시 방식 반영 | Frontend |
