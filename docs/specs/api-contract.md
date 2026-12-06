# FastAPI ↔ Frontend API Contract v0.1.0

## 1. 범위

초기 MVP는 **읽기 전용 조회 API**로 제한한다. 요청·응답 모델은 [Common Event](common-event-schema.md), [Detection Result](detection-result-schema.md), [Incident Model](incident-model.md)을 참조하고 **같은 필드를 다른 이름으로 재정의하지 않는다**. 실제 라우터/DB 연동은 Backend 구현 단계의 작업이며, 아래는 *구현 전 계약 초안*이다.

- URL Prefix: `/api/v1`
- Content-Type: `application/json; charset=utf-8`
- 타임스탬프: UTC ISO 8601 `Z`
- 식별자: 불투명 문자열. 화면은 문자열 파싱으로 의미를 유추하지 않는다.
- 결측·미산정: `null`; 빈 목록: `[]`; 필드 누락과 `null`은 다르다.

## 2. 엔드포인트

| Method | Endpoint | 응답 |
|---|---|---|
| GET | `/api/v1/events` | Event 목록(요약 포함) |
| GET | `/api/v1/events/{event_id}` | Event 상세(민감 Raw 제외) |
| GET | `/api/v1/detections` | Detection 목록 |
| GET | `/api/v1/detections/{detection_id}` | Detection 상세 |
| GET | `/api/v1/incidents` | Incident 목록 |
| GET | `/api/v1/incidents/{incident_id}` | Incident 상세 |
| GET | `/api/v1/incidents/{incident_id}/timeline` | `{incident_id, items:[{event_id,observed_at,label,event_category}]}` |
| GET | `/api/v1/incidents/{incident_id}/attack-path` | `{incident_id,nodes:[...],edges:[...]}` |
| GET | `/api/v1/events/{event_id}/evidence` | `{event_id,source_type,raw_ref,redacted_raw_event,redacted}` (임시 Bearer Gate) |
| GET | `/api/v1/events/{event_id}/evidence/metadata` | `{event_id,source_type,has_raw_reference,has_redacted_record,redacted}` |

### 목록 조회 정책

모든 목록 조회는 `limit`(기본 20, 최대 100), `offset`(기본 0, 허용 범위 0~2,147,483,647)을 사용한다. 범위를 벗어난 offset은 목록 Repository 조회 전에 422로 거부한다. v0.7 지원 후보에서는 Event/Detection/Incident 목록의 알려진 단일 값 필터와 limit/offset을 중복 전달한 경우(같은 값 반복 및 percent-decoding 후 동일 이름 포함)에도 Repository 조회 전에 422를 반환한다. 알 수 없는 query key의 기존 처리 및 정상 단일 값 요청은 유지한다. 이 상한은 정수 전달 범위의 방어 기준이며 대규모 OFFSET 조회의 비용 제한을 보장하지 않는다. Event 검색에서 `source_type`, `from`, `to`, `src_ip`는 선택 필터이며 범위/포맷은 Backend에서 검증한다. 목록 응답은 다음 형태로 통일한다.

```json
{
  "items": [],
  "total": 0,
  "limit": 20,
  "offset": 0
}
```

- `total`은 필터링된 전체 건수이며 pagination 이후의 `items.length`와 다를 수 있다.
- 정렬 기본값: `timestamp DESC, event_id ASC` (Event), `detected_at DESC, detection_id ASC` (Detection), `start_time DESC, incident_id ASC` (Incident). 중복 타임스탬프 정렬 결정성을 확보한다.
- 조회 성공 `200`, 대상 없음 `404`, 잘못된 검색 조건 `422`, 인증 거부 `401/403`.

### 오류 응답

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Resource not found"
  }
}
```

미구현 Endpoint를 빈 성공 결과로 위장하지 않고 구현·테스트 단계에서 상태를 구분한다.

## 3. 내부 Event와 API EventView 분리

[Common Event](common-event-schema.md)는 수집·정규화·근거 추적용 **내부 모델**이다. API의 Event 목록 및 상세 조회는 별도 [`EventView` 구조](schemas/event-view.schema.json)로 반환한다. EventView는 공통 관측 필드 및 HTTP 요약만 포함하고 내부의 `raw_ref`, `raw_event`, `source_fields`는 제외한다. 원본 증거 위치·내용을 확인하려면 권한이 통제된 Evidence Endpoint를 거쳐야 한다. 따라서 내부 JSON Schema를 API 응답에 그대로 적용하지 않는다.

## 4. 응답과 참조 정합성

- Event 상세에서 `raw_event`는 기본적으로 제외한다. 정제된 Evidence는 별도 Endpoint에서 최소 정보만 노출한다.
- Detection의 `event_ids`, Incident의 `event_ids`/`detection_ids`, Timeline `event_id`, Graph Edge `event_ids`는 식별자가 일치해야 한다.
- API 응답에서 관측 사실/추론 관계를 구분하는 `evidence_kind`를 유지한다. Frontend는 이를 임의로 바꾸지 않는다.
- 인증, 사용자 권한, 로깅/보관 정책은 별도 보안 설계에서 확정한다. **계약 초안이 완성됐다는 이유로 API를 공용 인터넷에 공개하면 안 된다.**

## 5. 예시 응답

- [Event List](examples/events-list-response.json): 정제된 BASE-001 샘플 기반
- [Incident Timeline](examples/synthetic-timeline.json): 가상의 Incident 예시
- [Attack Path](examples/synthetic-attack-path.json): 가상 Entity 관계 예시
- Detection/Incident 상세는 `examples/synthetic-detection.json`, `examples/synthetic-incident.json` 형태를 기준으로 구현한다.

## 6. 구현 계약과 문서의 동기화

1. Backend는 Pydantic 응답 모델로 자료형/결측값/ID 연결을 검증한다.
2. FastAPI `/openapi.json`이 실제 Endpoint의 **구현 기준 명세**가 된다. 본 문서와 차이가 발생하면 불일치를 PR에서 해결한다.
3. Frontend는 OpenAPI 기반 타입 생성 또는 수동 타입 정의를 선택하되, 동일한 필드와 null 정책을 따른다.
4. MVP 통합 테스트: 샘플 Event 조회 → Detection/Event 참조 → Incident 상세 → Timeline/Path → 정제 Evidence 확인.
5. API path/타입/의미의 호환되지 않는 변경은 버전/변경 내역/영향 모듈을 함께 갱신한다.

## Evidence API 접근 경계 — main 구현

[PR #82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) (head `2b39703`, 합성 CI 성공)의 기존 계약 변경 제안을 참고한다. Backend의 임시 접근 게이트 및 metadata API는 main `dfa5688`에 반영됐다. [담당자 구현·로컬 검증 기록](../progress/2026-11-25/backend-data-evidence-access-boundary.md). Frontend Local Event 통합은 [PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) 검증 대상이며 운영 인가는 미완료다.

| Method | Path | 응답 |
| --- | --- | --- |
| GET | `/api/v1/events/{event_id}/evidence/metadata` | `{event_id,source_type,has_raw_reference,has_redacted_record,redacted}` |
| GET | `/api/v1/events/{event_id}/evidence` | 기존 Evidence 계약; 임시 Bearer Gate 필요 |

- metadata 응답에는 `raw_ref`, `redacted_raw_event`를 포함하지 않는다.
- 원본 참조 및 정제 본문을 반환하는 기존 Evidence 경로는 승인된 폐쇄형 서버의 `EVIDENCE_READ_TOKEN`(32~512자, ASCII bearer-token 문자만 허용; 아래 보안 보강 제안 참고)과 Authorization Bearer 일치가 필요하다. 미설정/설정 오류는 503, 누락/불일치는 401. 두 Evidence 성공 응답은 `Cache-Control: no-store`. 전체 Evidence는 인증 전 Repository 조회를 차단하며 401에 `WWW-Authenticate: Bearer`를 반환한다.
- 토큰을 URL/Git/문서의 실제 값/브라우저 JavaScript/로그에 넣지 않는다.
- 임시 Gate는 사용자 인증·RBAC·객체별 인가·감사·HTTPS가 아니며 일반 조회 API와 metadata의 사용자별 접근 통제도 미완료다. 외부 공개 금지, 호환성 및 팀 승인 필요.
- #94의 UTC Timeline 정렬 수정 및 Reason 참조 저장 검증은 별도 Draft다. [통합·릴리스 검토](../history/release-readiness.md).

### 2026-11-27 — API boundary hardening (검토 후보)

기존 공유 토큰의 임시 개발 게이트는 유지한다. 설정 및 요청 토큰은 32~512자의 ASCII `A-Za-z0-9._~+/-`와 선택적 끝 padding `=` 최대 2개만 허용한다. 단일 Authorization 헤더와 기존 `Bearer ` 접두어를 요구하며, 잘못된 설정은 503, 누락/중복/문법 불일치/값 불일치는 401 (Bearer challenge)이다. 두 토큰을 ASCII 검증 후 바이트 단위 compare_digest로 비교한다. Evidence ID가 요청과 불일치하면 일반화한 500 오류이며 증거를 반환하지 않는다. `/api/v1`의 정상 및 처리된 오류 응답에는 `Cache-Control: no-store` 적용. v0.7 후속 후보에서는 응답 시작 전 발생한 예상하지 못한 `/api/v1` 서버 오류 및 응답 모델 검증 실패에도 고정 JSON 500 (`HTTP_ERROR`, `Internal server error`)과 `Cache-Control: no-store`를 반환한다. 명시적 HTTP 오류 계약은 유지한다. 내부 예외는 서버 진단용으로 재전파되므로 서버 로그의 민감정보 통제, 응답 시작 후 장애 및 reverse proxy 캐시 정책은 별도 확인한다. 잘못된 UTC 변환 범위는 422. JSON 응답 Schema 및 정상 조회 계약 유지. 공유 토큰 길이는 엔트로피 보장이 아니며 전체 조회 API는 아직 인증되지 않음. 외부 공개 금지; 사용자 인증/RBAC/접근 감사/TLS/프록시 정책은 팀 설계 승인 후 구현. [보안 검토 기록](../technical/2026-11-27/scenario-b-api-boundary-hardening.md).


## 2026-11-30 — Detection 통계 API (통합 검토 후보)

`GET /api/v1/statistics/detections`는 전체 저장된 Detection 레코드의 건수와 Rule/Severity별 분포를 읽기 전용으로 반환한다. 목록 pagination, Event/Incident 관계 수, 고유 공격 수, 실시간 트래픽 또는 공격 성공 건수가 아니다. 추가 필터 및 시간 구간은 이번 범위에서 지원하지 않는다.

```json
{
  "total": 3,
  "by_rule": [
    {"rule_id": "DET-001", "count": 1},
    {"rule_id": "DET-002", "count": 2},
    {"rule_id": "DET-003", "count": 0},
    {"rule_id": "DET-004", "count": 0},
    {"rule_id": "other", "count": 0}
  ],
  "by_severity": [
    {"severity": "informational", "count": 0},
    {"severity": "low", "count": 1},
    {"severity": "medium", "count": 2},
    {"severity": "high", "count": 0},
    {"severity": "critical", "count": 0},
    {"severity": "unknown", "count": 0}
  ]
}
```

예시는 합성이다. 각 분포는 같은 SQL statement로 집계한 전체 `total`과 합계가 일치한다. 정해진 순서·모든 항목을 항상 반환하고 0건은 빈 배열이 아니라 0값이다. 등록된 DET-001~004 외 Rule은 `other`, 알려진 5단계 외 값은 `unknown`에 합산하며 원래 값은 반환하지 않는다. 비율은 total이 양수일 때만 계산한다. API 오류는 0건 또는 Sample으로 바꾸지 않는다. Rule ID가 늘어나면 명시적으로 버킷 계약을 변경한다. 응답에는 원문, ID별 기록, 설명, IP, 자격증명 등이 없다. 일반 조회 API와 동일하게 폐쇄형 개발 환경에서만 사용하며 운영 인증/인가를 대체하지 않는다. Event/Incident 통계와 목록 필터 추가는 별도 협의 대상이다.

## 2026-11-30 — Local 화면 표시 정책 (팀 검토 제안)

기존 안전 projection은 우선 유지한다. 새로운 자유 텍스트 노출은 API에 존재한다는 이유만으로 허용하지 않는다. Backend의 필드별 allowlist, 정제/가명처리, 신뢰 경계 및 실제 비밀값 비노출 회귀가 마련된 뒤 Frontend 표시를 확장한다.

| 항목 | 현재 후보의 표시 정책 | 확장 조건 |
| --- | --- | --- |
| Incident / Reason | ID, 상태, 시각, 심각도, confidence, 참조 ID | 제목·설명은 통제된 템플릿 또는 검토된 정제 필드 |
| Detection | ID, 규칙, 코드형 type/version, severity, assessment, confidence, Event 참조 | reason 및 matched_fields는 허용된 구조·필드만 |
| Event | 기존 Local 요약 및 metadata | HTTP method/status, 정제된 path; 주소·host/user/process는 승인된 가명/마스킹 |
| Timeline / Attack Path | UTC, category, 참조 ID, 저장 방향, observed/inferred, 그래프 별칭 | label/relation은 검증된 코드 또는 안전 템플릿 |
| Evidence | metadata-only; 명시적 조회 | raw_ref/원문은 별도 승인된 권한 정책 없이는 UI 미표시 |

토큰·쿠키·비밀번호·세션·원본 경로 및 자격증명은 화면뿐 아니라 새 응답에도 포함하지 않는다. 기존 응답의 모든 필드가 이 정책을 만족하는지 아직 별도 감사가 필요하다. 현재 API는 운영 RBAC가 없으므로 공개하지 않는다.

### Detection 분포 차트 구현 후보

Local Dashboard는 하나의 aggregate 응답에서 두 차트를 생성한다. Frontend는 고정 키·버킷 순서, nonnegative safe integer, 각 분포 합계와 total의 일치를 검사한다. Sample 모드는 기존 mock Detection 레코드만 별도 계산한다. 신규 필터 링크는 추가하지 않는다. #172 API exact-head CI 성공; 차트의 신규 검증은 별도다.


## 2026-11-30 — Detection / Incident 목록 필터 (검토 후보)

기존 목록 응답과 정렬은 유지한다. 선택 조건은 DB에서 AND로 결합하며 `total`과 페이지 조회에 동일 조건을 적용한다. 필터를 생략하면 기존 전체 조회다. READ COMMITTED의 두 statement 사이에 동시 변경이 발생할 수 있으므로 완전한 snapshot 일관성을 보장하지 않는다.

| Endpoint | 선택 필터 | 값 |
| --- | --- | --- |
| GET /api/v1/detections | rule_id | DET-001~004, other (등록 외 ID의 집합) |
| GET /api/v1/detections | severity | informational, low, medium, high, critical |
| GET /api/v1/incidents | severity | 위 5단계, unknown (SQL NULL) |
| GET /api/v1/incidents | status | candidate, under_review, closed |

정확한 값만 허용하며 잘못된 알려진 필터 값은 422. Detection의 unknown은 기존 스키마에 유효한 값이 아니므로 통계상 방어용 버킷으로 유지하며 링크를 제공하지 않는다. 예: `/api/v1/detections?rule_id=DET-002&severity=medium&limit=20&offset=0`. Local UI는 URL 필터를 유지하고 변경/초기화 시 첫 페이지로 돌아간다. 중복 또는 잘못된 UI 필터는 전체 조회로 대체하지 않는다. Sample 차트는 별도 데이터로 유지하고 이번 필터 링크는 Local에만 적용한다. 이전 #173의 필터 링크 미구현 설명은 해당 시점 기록이다. 신규 후보의 CI는 별도다.


## 2026-11-30 — Controlled analysis display (검토 후보)

`GET /api/v1/detections/{id}/display`는 detection_id, basis_code(recon/web/host/outbound/null), unique_dst_port_count, observed_span_seconds, time_window_seconds만 반환한다. 수치는 DET-001 v0.1.0의 범위 및 Event 참조 수에 맞는 경우에만 제공한다. 나머지 규칙은 고정 indicator/type/version/assessment 및 해당 근거 조건을 확인한다. `GET /api/v1/incidents/{id}/display`는 incident_id, title_code, reasons[{reason_id,reason_code}]만 반환한다. 알려진 저장 제목과 이유 템플릿의 정확한 일치만 코드로 변환한다. 미분류는 null이며 임의 문자열을 반환하지 않는다. 이 분류는 저장된 결과의 표시를 위한 것이며 독립 검증, detector 재실행, 원본 provenance 검증이 아니다. ID는 기존 참조 계약과 동일하게 취급한다. Frontend는 코드 허용 목록·응답 필드·ID·Reason 집합을 검증하고 자체 고정 문장으로 표시한다. 기존 API/DB 계약은 변경하지 않으며 기존 API 응답 전체의 비밀값 비노출은 보장하지 않는다. 폐쇄형 환경 전용; Event 세부 및 원본 Evidence는 기존 제한을 유지한다.


## 2026-11-30 — Controlled Event, Timeline and Attack Path display (검토 후보)

`GET /api/v1/events/{id}/display`는 event_id, timestamp, source_type, event_category, action_code, http_method, http_status만 반환한다. source/category/action의 허용 조합만 고정 코드로 표현하고 미분류는 null이다. HTTP 표준 메서드 9종과 100~599 정수 상태 코드는 HTTP 관측일 때만 표시한다. URL, IP, Port, host/user/process, raw_ref, source_fields 및 원문은 이 응답에 없다. 기존 EventView 및 목록 API는 호환성을 위해 유지하며 기존 전체 API의 비밀값 비노출을 보증하지 않는다. Local Event 상세는 새 응답만 사용하고 Evidence Metadata는 기존 명시적 조회를 유지한다. Timeline과 Attack Path는 기존 응답의 action/relation을 Frontend에서 category 또는 evidence_kind와 함께 고정 문구로 변환한다. 알 수 없는 값은 기존 일반 설명으로 남기며, 노드 ID/별칭, 시간 순서, 방향, Reason 및 Event 참조는 변경하지 않는다. 기존 Timeline/Path HTTP 응답에 원래 label/relation이 포함된다는 한계는 남는다. 관측과 추론은 공격 성공 또는 독립 Witness 검증을 의미하지 않는다.
