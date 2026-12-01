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
- **2026-12-01 갱신:** 메뉴는 왼쪽 아이콘 레일이다. 평소에는 아이콘만 보이고, 마우스를 올리거나 Tab으로 들어가면 본문 위로 펼쳐진다 (본문을 밀지 않음).

```text
┌──┬───────────────────────────────────────────────────────────┐
│AT│ Header: Attack Trace Platform   Data Mode   [Sample|Local] │
├──┼───────────────────────────────────────────────────────────┤
│◷ │ Page Title  [Sample Data]                                 │
│⚠ │ ───────────────────────────────────────────────────────── │
│◈ │   Page Content                                            │
│▤ │                                                           │
└──┴───────────────────────────────────────────────────────────┘
 ↑ 마우스 올림 → [◷ Dashboard / ⚠ Incidents / ◈ Detections / ▤ Events] 펼침
```

### 2.1 Dashboard (2026-12-01)

```text
Dashboard  [Sample Data | Local API · Read-only]
┌─ Analysis Pipeline ───────────────────────────────────────────────────────┐
│ [▤ EVENTS     8]  ›  [◈ DETECTIONS   5]  ›  [⚠ INCIDENT RECORDS  1]       │
│  ███████░░░     Rule      ██░████░██░██   Corre-   ██████████              │
│  Network 6      matching  DET-001 1 ...   lation   Candidate 1             │
│  Web 1 Host 1                                                             │
│ Stored API snapshot. Incident records are candidates, not confirmed ...   │
└───────────────────────────────────────────────────────────────────────────┘
┌─ Recent Incidents ──────────────┐ ┌─ Recent Detections ─────────────────┐
└─────────────────────────────────┘ └─────────────────────────────────────┘
┌─ Detection Rule / Severity Distribution ──────────────────────────────────┐
┌─ Log Source Distribution ───────┐ ┌─ Attack Path Preview ───────────────┐
```

- 화면 폭이 좁으면(768px 미만) Pipeline 단계가 위에서 아래로 쌓인다.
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

- Sample: 기존 Evidence Panel (Mock)
- Local: Event 요약 + `Load evidence metadata` 버튼. 누르기 전에는 요청하지 않으며, 전체 Evidence는 표시하지 않는다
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

### 8.1 현재 구현 (2026-11-28, Dashboard 개선 요청서 1차 반영)

```text
src/
├─ App.jsx                 BrowserRouter + Layout + Routes
├─ hooks/
│  ├─ useDataMode          URL(?source=local) → 'sample' | 'local'
│  └─ useLocalRequest      Local API 요청 1건 (취소, 이전 응답 무시, 재시도)
├─ pages/                  각 페이지가 모드에 따라 Sample / Local 화면 선택
│  ├─ EventListPage, EventDetailPage
│  ├─ DetectionListPage, DetectionDetailPage
│  └─ IncidentListPage, IncidentDetailPage (Overview / Timeline / Attack Path 탭)
├─ components/
│  ├─ Layout(스크롤 배경 그라데이션), Header(모드 전환), Sidebar(아이콘 레일, 모드 유지), PageHeader(모드 배지)
│  ├─ DashboardContent (Sample) / LocalDashboard (Pipeline total, Recent 5건)
│  ├─ AnalysisPipeline                                   Dashboard 요약 (Events → Detections → Incidents, 칩·비율 막대)
│  ├─ LogSourceChart (두 모드), LocalPathPreview      Dashboard 소스 분포 차트, Attack Path 미리보기
│  ├─ LocalIncidentList, LocalDetectionList, Pager       Local 목록 + 페이지
│  ├─ LocalIncidentDetail, LocalDetectionDetail, LocalEventDetail   Local 상세
│  ├─ AttackTimeline                                     Timeline (두 모드 공용)
│  ├─ AttackPathGraph                                    SVG 그래프, Node/Edge 선택 (두 모드 공용)
│  ├─ LocalAttackPathPanel                               Local 그래프 + 관계 목록
│  ├─ SeverityBadge, StatusBadge, Confidence, EvidenceKindBadge, Timestamp, EntityLabel
│  ├─ EventFilter, EventTable, EventsApiPreview, EvidencePanel, RelationshipList
│  ├─ LocalResultsApiPreview                             Sample Dashboard의 Local 미리보기 (E2E 유지)
│  └─ LoadingState, ErrorState, EmptyState
├─ mocks/                  Sample 데이터 (sampleData.js: 조회용 묶음과 getter)
└─ utils/
   ├─ dataMode, routes, lookup                           모드·경로·ID 참조
   ├─ resultsApi, eventsApi                              Local API 읽기 + 안전한 projection
   ├─ timeline, attackPath, evidenceKind                 Timeline·Attack Path 표시 데이터
   ├─ logSource                                         Log Source 분포 (비율·불일치 처리)
   ├─ attackPathLayout                                  그래프 좌표 (원 배치, 선 교차를 줄이는 자리 배정, 번호는 ID 순서 유지)
   ├─ incidentStatusCounts                              Local Incident 상태별 total (목록 API 상태 필터)
   ├─ evidenceView, maskSensitive, severity, formatLabel, formatTime
   └─ buildEventsQuery, eventsPagination
```

### 8.2 다음에 추가할 것

- ~~Rule / Severity 차트(요청서 1.3, 1.4)~~: 집계 API와 함께 구현됨 (2026-11-30 통합 후보)
- Incident 상태별 집계 API (현재는 상태 필터 `total`로 대신함): Backend 협의 필요
- 표시 계약 합의 후: Reason 설명, Detection 근거, Event 상세 필드, Node 라벨

## 9. Mock Data

`src/mocks/` 파일은 API 계약 예시(`docs/specs/examples/`)와 같은 구조를 유지한다.

| 화면 | Mock 파일 | 기준 계약 예시 |
|---|---|---|
| Event List / Detail | `events.js`, `syntheticWebEvent.js` | `events-list-response.json`, `synthetic-web-event.json` |
| Detection | `detections.js` | `synthetic-detection.json` |
| Incident | `incidents.js` | `synthetic-incident.json` |
| Timeline | `mockTimeline.json` (Incident ID로 조회) | `synthetic-timeline.json` |
| Attack Path | `attackPath.js` | `synthetic-attack-path.json` |
| Evidence | `evidence.js` | api-contract.md Evidence 응답 |

> `mockAttackPath.json`, `mockEvidence.json`은 비어 있고 사용하지 않는다. 정리 대상.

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
| 2026-11-28 | 8장 데이터 모드·Local 화면 구조, 4장 Evidence 방식, 9장 Mock 대응 갱신 | Frontend |
| 2026-12-01 | 2장 아이콘 레일 Layout, 2.1 Dashboard Pipeline, 8장 Component 구조 갱신 (Phase 12) | Frontend |
