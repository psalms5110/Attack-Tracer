# Frontend Screen Flow / Screen Map

## 1. 목적

사용자가 분석 결과를 어떤 순서로 확인하는지(User Flow)와, MVP에서 만드는 화면의 목록·목적·필요 데이터를 정리한다.
지침서 Phase 1(사용자 흐름과 화면 범위 정의)의 산출물이며, 표시 규칙은 [ui-naming.md](ui-naming.md), 레이아웃은 [wireframes.md](wireframes.md)를 따른다.

## 2. 기본 사용자 흐름

```text
Dashboard
    │
    ▼
Incident List ──────────────┐
    │                       │
    ▼                       │
Incident Detail             │
    │                       │
    ├─ Overview (Summary · Correlation Reasons · Related Detections/Events)
    ├─ Timeline             │
    ├─ Attack Path          │
    │                       │
    ▼                       ▼
Detection Detail ──→ Event Detail ──→ Evidence Panel
```

- 분석의 중심은 **Incident**다. 사용자는 Incident에서 출발해 Timeline / Attack Path / Detection을 거쳐 최종적으로 **Evidence**까지 내려간다.
- Event / Detection 목록은 Incident로 묶이기 전의 원본 분석 단위를 따로 확인하기 위한 보조 진입점이다.
- 모든 이동은 **ID 링크**로 한다. (`event_id`, `detection_id`, `incident_id`) 화면이 ID 문자열을 파싱해 의미를 추측하지 않는다.

## 3. MVP 화면 목록

| 화면 | 경로 | 목적 | 사용하는 API | Phase |
|---|---|---|---|---|
| Dashboard | `/` | 요약 지표, 각 목록으로 이동 | 각 목록 API의 `total` | 4~6 |
| Event List | `/events` | 정규화된 Event 조회·필터 | `GET /api/v1/events` | 5 |
| Event Detail | `/events/:eventId` | 단일 Event 관측 정보 + Evidence | `GET /events/{id}`, `GET /events/{id}/evidence` | 5, 9 |
| Detection List | `/detections` | Rule 기반 탐지 결과 조회 | `GET /api/v1/detections` | 5 |
| Detection Detail | `/detections/:detectionId` | 탐지 근거(Rule, Reason, Matched Fields) + 관련 Event | `GET /detections/{id}` | 5 |
| Incident List | `/incidents` | Incident 후보 목록 | `GET /api/v1/incidents` | 6 |
| Incident Detail | `/incidents/:incidentId` | Summary, Correlation Reasons, 관련 Detection/Event | `GET /incidents/{id}` | 6 |
| ├ Timeline 탭 | `/incidents/:incidentId?tab=timeline` | 포함 Event의 시간순 표시 | `GET /incidents/{id}/timeline` | 7 |
| └ Attack Path 탭 | `/incidents/:incidentId?tab=path` | Entity 관계 그래프 (Observed / Inferred) | `GET /incidents/{id}/attack-path` | 8 |
| Evidence Panel | Event Detail 내부 패널 | 정제된 원본 근거 확인 | `GET /events/{id}/evidence` | 9 |

> **현재 구현 상태 (2026-11-28):** `react-router-dom`으로 위 경로가 구현되어 있다.
> - **데이터 모드:** 모든 경로는 Sample(기본)과 Local API(`?source=local`) 두 모드로 동작한다. Header에서 전환하며, 메뉴·목록·상세·탭 링크가 모드를 유지한다. 상세에서 모드를 바꾸면 해당 목록으로 이동한다.
> - **Local:** Dashboard 카드(`total`)·Recent 5건·Log Source 분포(클릭 시 `/events?source_type=…` 필터)·Attack Path 미리보기(Incident 선택 시에만 요청), Incident/Detection/Event 목록(페이지)·상세, Incident Timeline·Attack Path(그래프 + 목록), Event Evidence Metadata를 실제 API로 조회한다. 오류 시 Mock으로 대체하지 않는다.
> - **Sample:** 기존 Mock 화면 유지. Timeline·Attack Path 탭도 Mock으로 표시한다.
> - Incident 상세 탭은 `?tab=timeline`, `?tab=path`로 URL에 유지된다. 예: `/incidents/:id?tab=path&source=local`
> - **2026-12-01:** Dashboard 요약 카드 3개를 **Analysis Pipeline**(Events → Detections → Incidents)으로 표시한다. 각 단계는 해당 목록으로 이동한다. Local의 Incident Records 상태별 수는 기존 Incidents 목록 API의 상태 필터 `total`(`limit=1`)로 조회한다. 메뉴는 왼쪽 **아이콘 레일**이며 마우스를 올리거나 Tab으로 들어가면 펼쳐진다.

## 4. 화면별 데이터 요구사항

필드 이름은 API 계약과 동일하게 쓴다. 계약에 없는 필드는 화면에서 만들지 않는다.

### 4.1 Event List / Detail

| 우선순위 | 필드 | 비고 |
|---|---|---|
| 1 | `timestamp` | UTC 표시 |
| 1 | `source_type`, `event_category`, `event_action` | 라벨 변환 규칙 적용 |
| 1 | `src_ip`:`src_port` → `dst_ip`:`dst_port` | Source / Destination |
| 2 | `http.method`, `http.url_path`, `http.status_code` | `http`가 `null`이면 `—` |
| 2 | `host`, `user`, `process` | `null`이면 `Unknown` |
| 3 | `event_id`, `schema_version` | 상세에서만 |

- 필터: `source_type`, `from`, `to`, `src_ip`, `limit`, `offset` (ui-naming.md 12장)
- EventView에는 `raw_ref`, `raw_event`, `source_fields`가 없다. 원본 근거는 Evidence API로만 본다.

### 4.2 Detection List / Detail

| 우선순위 | 필드 | 비고 |
|---|---|---|
| 1 | `detected_at` | UTC 표시 |
| 1 | `detection_type`, `severity` | Severity 배지 |
| 1 | `rule_id`, `rule_version` | 어떤 Rule로 생성됐는지 반드시 표시 |
| 1 | `reason` | 서버 문장 그대로 표시 |
| 2 | `assessment`, `confidence` | `confidence`가 `null`이면 `Not scored` |
| 2 | `event_ids` | Event Detail 링크 |
| 2 | `matched_fields` | **마스킹 적용 후** 표시 |

### 4.3 Incident List / Detail

| 우선순위 | 필드 | 비고 |
|---|---|---|
| 1 | `title`, `status` | `candidate` → `Candidate` (확정 표현 금지) |
| 1 | `start_time`, `end_time` | UTC 표시 |
| 1 | `severity`, `confidence` | Severity와 Confidence를 라벨로 구분 |
| 2 | `detection_ids` 개수, `event_ids` 개수 | 목록에서는 개수만 |
| 2 | `correlation_reasons[]` | `reason_id`, `description`, `event_ids` |
| 3 | `incident_id` | |

- 지침서의 `Source Entity`, `Target Host`는 현재 Incident 계약에 없다. **계약에 추가되기 전까지 표시하지 않는다.** (화면에서 Event를 뒤져 추론하지 않음)

### 4.4 Timeline / Attack Path / Evidence

| 화면 | 필드 |
|---|---|
| Timeline | `items[]`: `event_id`, `observed_at`, `label`, `event_category` |
| Attack Path | `nodes[]`: `node_id`, `entity_type`, `label` / `edges[]`: `edge_id`, `from_node`, `to_node`, `relation`, `evidence_kind`, `event_ids`, `reason_id` |
| Evidence | `event_id`, `source_type`, `raw_ref`, `redacted_raw_event`, `redacted` |

## 5. 화면 간 이동 규칙

| 출발 | 클릭 대상 | 도착 |
|---|---|---|
| Incident List | 행 | Incident Detail |
| Dashboard | Pipeline 단계 / Recent 항목 | 각 목록 / 상세 |
| Dashboard | Log Source / Rule / Severity 항목 | 해당 필터가 적용된 Events / Detections 목록 |
| Sidebar (아이콘 레일) | 메뉴 아이콘 (마우스 올림·Tab 시 이름 표시) | 각 목록 (현재 모드 유지) |
| Incident Detail | Detection 항목 | Detection Detail |
| Incident Detail | Event 항목 / Correlation Reason의 Event | Event Detail |
| Timeline | 항목 | Event Detail |
| Attack Path | Edge | Edge 상세(Reason, `event_ids`) → Event Detail |
| Detection Detail | Related Event | Event Detail |
| Event Detail (Local) | `Load evidence metadata` | Evidence Metadata |
| Header | `Sample` / `Local API` | 같은 화면(상세는 목록)의 다른 모드 |

- 링크 대상 ID가 응답에 없으면 링크를 만들지 않는다. 근거가 있는 것처럼 보이게 하지 않는다.
- 대상이 `404`면 Error State(`Resource not found`)를 보여준다.

## 6. 범위 밖 (MVP에서 만들지 않음)

- 실시간 모니터링, 알림
- 통계·차트 위주 Dashboard 확장
- Event와 Detection을 합친 통합 목록
- 사용자 관리·권한 화면 (인증은 별도 보안 설계에서 확정)

## 7. 합의 필요 / 미확정

| 항목 | 상대 | 상태 |
|---|---|---|
| Severity 값 목록 (`informational`, `low`, `medium`, `high`, `critical`) | Detection | 5단계로 반영 예정 |
| Incident의 Source Entity / Target Host 필드 추가 여부 | Backend, Detection | 미정 |
| Evidence API 접근 권한·마스킹 범위 | Backend | 미정 |
| Timeline 동일 시각 정렬 기준 | Backend | 계약: 원본 정밀도·기록 순서 |

## 8. 변경 이력

| 날짜 | 변경 | 작성 |
|---|---|---|
| 2026-11-20 | 초안 작성 (Phase 1 산출물) | Frontend |
| 2026-11-20 | Phase 5~6 구현 반영 (라우팅 구현, 샘플 기반 상세, 탭 URL, Evidence 표시 위치) | Frontend |
| 2026-11-28 | 데이터 모드(Sample/Local) 통합, Local 목록·상세·Timeline·Attack Path·Evidence Metadata 연결 (Dashboard 개선 요청서 반영) | Frontend |
| 2026-12-01 | Phase 12: Dashboard Analysis Pipeline, 아이콘 레일 Sidebar, Dashboard 이동 규칙 보완 | Frontend |

## Local API 상세 화면 및 Evidence 변경안 — Draft

아래는 #76/#79/#80/#82/#95 변경안이다. 기존 main 화면 표 및 Mock 구현 기록과 구별한다.

| 화면 | 경로 / 동작 | API |
| --- | --- | --- |
| Local Incident Detail | `/incidents/:incidentId?source=local` | `GET /api/v1/incidents/{id}` |
| Local Timeline | `&tab=timeline` | `GET /api/v1/incidents/{id}/timeline` |
| Local Attack Path | `&tab=path` | `GET /api/v1/incidents/{id}/attack-path` |
| Local Event Detail | `/events/:eventId?source=local` | `GET /api/v1/events/{id}` |
| Local Evidence Metadata (#82) | 버튼 선택 시만 요청 | `GET /api/v1/events/{id}/evidence/metadata` |

Dashboard 기본 카드와 Sample 상세는 Mock을 유지한다. Local Preview의 View local detail 링크에서 명시적 opt-in으로 전환한다. 오류 시 Sample 대체 없이 404(미저장)/503 및 계약 오류를 구분하고 재시도한다. Attack Path 탭은 저장된 방향 관계 목록에서 Observed/Inferred와 참조 ID를 보여주며 자유 텍스트는 전달하지 않는다. Timeline/Path의 Event·Reason 무결성 및 시간 순서를 검증한다. 일반 Event/Detection 상세의 실제 drill-down은 별도다.

#80의 초기 Local Event/Evidence 표시 제한을 #82의 서버 metadata-only 계약으로 보완한다. #95 브라우저 CI에서는 전체 합성 Incident/Timeline/Path만 검증했으며 #82는 독립 보안 Draft다. 현재 main에서 위 Local 상세 경로를 사용할 수 있다는 의미가 아니다.

| 날짜 | 변경 이력 | 상태 |
| --- | --- | --- |
| 2026-11-23 | Local Incident Overview/Timeline 및 저장 Path 조회 | #76/#79 합성 검증 |
| 2026-11-23 | Local Event 및 Evidence metadata/서버 접근 보호 | #80/#82 합성 검증 |
| 2026-11-25 | Full Scenario B 브라우저 조회 | #95 합성 검증 |

[상세 API 계약](../specs/api-contract.md), [Chromium 개발 기록](../technical/2026-11-25/scenario-b-browser-roundtrip.md).
