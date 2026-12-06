# Frontend UI Naming / Display Conventions

## 1. 목적

화면에 쓰는 용어와 값의 표시 규칙을 한곳에 정해 두어, 화면마다 같은 정보가 다르게 보이지 않도록 한다.
이 문서는 지침서 5장(정보 구조)과 7장(공통 UI)의 "Label / Naming 기준" 산출물이다.

## 2. 기본 원칙

1. **서버가 준 값은 그대로 보여준다.** `title`, `reason` 등 서버가 보낸 문장은 번역하거나 고치지 않는다. (예: 한글 `reason`은 한글 그대로 표시)
2. **없는 값을 만들지 않는다.** `null`이나 누락은 임의의 숫자·문구로 채우지 않고 아래 4장의 결측 표기를 쓴다.
3. **화면이 계산해서 보충하지 않는다.** 평균 Confidence, 증감률 등 API 계약에 없는 값은 화면에서 만들지 않는다.
4. **공격 성공을 단정하지 않는다.** 탐지 결과는 `Attempt`(시도)로 표현하고, 성공 여부는 근거가 있을 때만 서버 값 그대로 표시한다.
5. **색만으로 구분하지 않는다.** 의미 구분은 색 + 글자(+ 선 모양)를 함께 쓴다.

## 3. 화면 문구 언어

| 구분 | 규칙 |
|---|---|
| 화면 고정 문구 (메뉴, 제목, 버튼, 안내) | 영어 |
| 서버가 보낸 값 (`title`, `reason`, `label` 등) | 그대로 표시 (번역 안 함) |
| 코드 주석, 문서 | 한글 사용 가능 |

## 4. 값 표시 규칙

### 4.1 결측·미산정

| 상황 | 표기 | 비고 |
|---|---|---|
| Confidence가 `null` | `Not scored` | 이탤릭, 회색 |
| Severity가 `null` 또는 알 수 없는 값 | `Unknown` 배지 | 회색 |
| 일반 필드가 `null` (IP, Host, User 등) | `Unknown` | 이탤릭, 회색 |
| 시간이 `null` 또는 형식 오류 | `Unknown time` | |
| 해당 없는 필드 (예: 웹 이벤트가 아닌 Event의 HTTP) | `—` | `null`(`Unknown`)과 구분 |
| 목록이 비어 있음 | `No <항목> found.` | Empty State |

> API 계약상 **필드 누락과 `null`은 다르다.** 화면은 둘 다 깨지지 않게 처리하되, 값이 없다고 해서 있는 것처럼 보이게 하지 않는다.

### 4.2 Timestamp

| 항목 | 규칙 |
|---|---|
| 서버 형식 | UTC ISO 8601 (`2026-10-14T15:00:01Z`) |
| 화면 형식 | `YYYY-MM-DD HH:mm UTC` (예: `2026-10-14 15:00 UTC`) |
| 시간대 | **UTC로 통일** (KST 변환은 팀 합의 전까지 하지 않음) |
| 상대 시간 (`15m ago`) | 사용하지 않음 |
| 필터 입력 | From / To도 UTC 기준 |

### 4.3 Severity

공통 계약의 5단계를 모두 표시한다. 높은 순서대로:

| 서버 값 | 화면 표기 | 비고 |
|---|---|---|
| `critical` | Critical | 장미색(rose) + 가장 강한 글로우, 행 배경 강조 |
| `high` | High | 빨강 + 글로우 |
| `medium` | Medium | 노랑(amber) |
| `low` | Low | 하늘색 |
| `informational` | Informational | 청회색(slate). Unknown과 다른 스타일 유지 |
| `null` / 그 외 | Unknown | 회색 |

- 단계 목록과 스타일은 `utils/severity.js` **한 곳에서만** 정의한다. (`SEVERITY_LEVELS`, `getSeverityStyle/Bar/Row`) 화면 컴포넌트에 단계 목록을 따로 적지 않는다.
- 배지 글자는 `getSeverityLabel()`로 만든다. 목록에 있는 값만 첫 글자를 대문자로 바꿔 표시하고, 목록에 없는 값은 원래 글자가 아니라 `Unknown`으로 표시한다. (색과 글자가 같은 기준을 따름)
- 서버 값은 대소문자·앞뒤 공백과 관계없이 처리한다. (`" HIGH "` → High)
- 값이 없거나 알 수 없을 때 `critical`처럼 보이면 안 된다. (fallback은 항상 중립 회색)
- Severity는 사건·탐지의 **심각도**이고, Confidence는 분석 관계의 **신뢰 수준**이다. 한 줄에 같이 나올 때는 라벨(`Confidence`)을 붙여 구분한다. Severity 배지에는 `Severity: <값>` 툴팁을 단다.
- Confidence는 **공격 성공 확률처럼 보이게 표현하지 않는다.**

### 4.4 라벨 변환 (snake_case → 화면 표기)

서버 코드 값은 `_`를 공백으로, 각 단어 첫 글자를 대문자로 바꿔 표시한다.

| 서버 값 | 화면 표기 |
|---|---|
| `web_attack_attempt` | Web Attack Attempt |
| `http_request` | Http Request |
| `attack_attempt` (assessment) | Attack Attempt |
| `nginx` | Nginx |

값이 없으면 변환하지 않고 `Unknown`으로 표시한다.

## 5. Entity 표기

IP, Host, User 등은 **타입 태그 + 값**으로 항상 같은 모양으로 표시한다.

| 타입 | 태그 | 값 예시 | 비고 |
|---|---|---|---|
| ip | `IP` | `192.0.2.30` | 포트가 있으면 `192.0.2.30:443` |
| host | `HOST` | `web-server-01` | |
| user | `USER` | `www-data` | |
| process | `PROC` | `/bin/sh` | |
| service | `SVC` | `DVWA HTTP` | Attack Path Node |
| 그 외 타입 | 타입명 대문자 (최대 6자) | | 임의로 다른 타입으로 바꾸지 않음 |

- 값이 없으면 `Unknown` (예: `IP Unknown`).
- Source / Destination은 항상 `Source`, `Destination` 이름을 쓴다.
- 문서·샘플의 IP는 예시용 대역(`192.0.2.0/24`, `203.0.113.0/24`)만 쓴다.

## 6. Observed / Inferred

계약 필드: `evidence_kind`

| 값 | 화면 표기 | 표현 | 의미 |
|---|---|---|---|
| `observed` | Observed | 초록, **실선** 테두리 / 실선 연결 | 실제 로그에 있는 관계 |
| `inferred` | Inferred | 보라, **점선** 테두리 / 점선 연결 | Correlation으로 재구성한 관계 |
| 그 외 / 없음 | Unknown | 회색, **점(dotted)선** 연결 | 구분 정보 없음. **Observed처럼 그리지 않는다** |

- 화면에서 `evidence_kind` 값을 **임의로 바꾸지 않는다.**
- `inferred`인데 `reason_id`가 `null`이면 "Inferred relationship without a linked correlation reason. Treat as unconfirmed." 경고를 표시한다.
- 그래프의 연결선이 **인과관계를 확정하는 것처럼** 보이지 않게 한다. Attack Path 화면에 "Reconstructed attack path. Lines show analysed relationships, not confirmed cause and effect." 안내를 표시한다.
- `evidence_kind` 판정은 `utils/evidenceKind.js` 한 곳에서만 한다.
- Attack Path는 API가 준 Node / Edge만 그린다. 없는 Node를 가리키는 Edge는 그리지 않고 경고로 표시한다.
- Node 이름은 승인된 라벨이 없으면 `Host 1`, `Activity 2`처럼 **타입별 표시용 별칭**을 쓴다. ID를 파싱해 IP·Host 이름을 만들지 않는다. Local 모드는 `label`, `relation`을 표시하지 않는다.
- Node를 선택하면 연결된 Edge와 그 Edge들이 참조하는 Event를 보여준다. (Node에는 자체 Event 목록이 없음)
- `reason_id`가 Incident의 `correlation_reasons`에 없으면 "Reason <id> is not included in this incident's correlation reasons." 경고를 표시한다.

### 6.1 Timeline

| 상황 | 표기 |
|---|---|
| 정렬 | **서버가 반환한 순서와 정밀도 그대로** (클라이언트에서 다시 정렬하지 않음). 같은 시각이면 `Same time as previous` 표시 |
| 순서 안내 | "Order alone does not show cause and effect." |
| `observed_at` 형식 오류 | `Unknown time` (위치는 서버 순서 유지) |
| `label` | Local 모드에서는 표시하지 않음 (안전한 표시 계약 전). 대신 `<Category> event` 표시. Sample은 마스킹 후 표시 |
| Incident `event_ids`에 없는 항목 | 숨기지 않고 경고 표시 |
| 다른 Incident의 Timeline | 표시하지 않고 Error State |

Scenario B 단계를 고정으로 그리지 않는다. 응답에 있는 항목만 그린다.

## 7. 용어집

| 용어 | 뜻 | 화면 용도 |
|---|---|---|
| Event | 정규화된 개별 관측 기록 | Events 메뉴, Event 표 |
| Detection | 규칙(Rule)으로 보안상 의미 있다고 판단한 결과 | Detections 메뉴 |
| Incident | 관련 Detection / Event를 Correlation으로 묶은 분석 단위 | Incidents 메뉴 |
| Evidence | 판단을 뒷받침하는 실제 Event / Raw Data | Evidence Panel |
| Correlation Reason | Event·Detection을 연결한 근거 | Incident 상세 Overview 탭 |
| Attack Path | 재구성된 Entity 관계 그래프 (**Reconstructed**임을 유지) | Incident 상세 Attack Path 탭 |
| Timeline | Incident에 포함된 Event의 시간순 표시 | Incident 상세 Timeline 탭 |

- `Incident`의 `status: candidate`는 **확정이 아니라 후보**이므로 `Candidate`로 그대로 표시하고, 확정된 사고처럼 보이는 문구를 쓰지 않는다.

## 8. 메뉴 이름

| 메뉴 | 화면 | 비고 |
|---|---|---|
| Dashboard | 요약 지표 | 지침서 4.3: 요약 수준 |
| Incidents | Incident 목록 → 상세 | Overview / Timeline / Attack Path 탭 |
| Detections | Detection 목록 / 상세 | |
| Events | Event 목록 / 상세 | |

- Event와 Detection은 **같은 목록으로 합치지 않는다.** (지침서 8.4)
- 메뉴는 왼쪽 **아이콘 레일**로 표시한다. 마우스를 올리거나 키보드로 들어가면 펼쳐져 이름과 설명이 보인다. 아이콘은 글자를 **대신하지 않고 보조**한다 (링크 이름은 항상 메뉴 이름).

| 메뉴 | 아이콘 (`@phosphor-icons/react`, duotone) |
|---|---|
| Dashboard | `Gauge` |
| Incidents | `Siren` |
| Detections | `ShieldWarning` |
| Events | `Scroll` |

- 아이콘 색은 글자색을 따른다 (평소 회색, 선택된 메뉴 흰색). 같은 아이콘을 Dashboard Pipeline 단계에도 쓴다.
- `Live`, `Real-time`, `Compromised`, `Server Hacked` 같은 표현은 쓰지 않는다. (실시간 모니터링 도구가 아니며, 공격 성공을 단정하지 않음)

## 9. 상태 화면

| 상태 | 표기 | 비고 |
|---|---|---|
| Loading | `Loading <항목>...` + 스피너 | |
| Error | 실패 메시지 + `Try again` 버튼 | 서버 오류 메시지가 있으면 `error.message` 사용 |
| Empty | `No <항목> found.` | 선택적으로 안내 문구 |

## 10. 데이터 출처 표시

| 상황 | 표기 |
|---|---|
| Mock 데이터 사용 중 | 헤더 `Data Mode: Mock Data (Sample)` + 화면 제목 옆 `Sample Data` 배지 |
| API 연동 후 | Mock 표시를 제거하고 연결 상태 표시로 교체 |

Mock 데이터는 화면 동작 검증용이며, 실제 수집·탐지·침해 성공의 증거로 보이지 않게 한다. (지침서 6.3)

## 11. Evidence 표시 규칙

| 상황 | 표기 |
|---|---|
| `raw_ref` 없음 | `Not provided` |
| Evidence 미조회 | `Evidence not loaded` |
| `redacted_raw_event`가 `null` | `Raw event is not included in this evidence record.` |
| Local Evidence | `Load evidence metadata` 버튼을 눌렀을 때만 `/evidence/metadata` 조회. `Raw reference exists` / `Sanitized record available` / `Server redaction applied`를 Yes/No로 표시 |
| Local 전체 Evidence | 자동 조회하지 않음. 권한·정제 계약 확정 전까지 UI 없음 |
| Raw 값 표시 | Password / Token / Cookie 등은 `[REDACTED]`로 마스킹해서 표시 |
| HTTP Status Code | **색을 입히지 않음** (200이 초록이면 공격이 성공한 것처럼 보일 수 있음) |

화면의 마스킹은 표시용 보조 장치이며, Backend의 정제를 대신하지 않는다.

Metadata가 있다는 것은 원본 로그의 진위 인증이나 열람 가능 여부를 뜻하지 않는다. 토큰을 Frontend 번들, URL, 브라우저 저장소에 넣지 않는다.

## 12. Event 필터 (계약 기준)

필터는 **Event 목록에만** 있다. 화면은 값을 재검증하지 않고 쿼리만 만들어 보낸다.

| 입력 | 쿼리 | 비고 |
|---|---|---|
| Source Type | `source_type` | 드롭다운 값은 `common-event-schema.md`와 맞춰야 함 |
| From (UTC) | `from` | UTC ISO 8601 |
| To (UTC) | `to` | UTC ISO 8601 |
| Source IP | `src_ip` | |
| 페이지 | `limit` (기본 20, 최대 100), `offset` (기본 0) | |

- 빈 값은 쿼리에 넣지 않는다.
- 잘못된 조건은 서버가 `422`로 응답하며, 화면은 Error State로 보여준다.

## 12.1 데이터 모드 (Sample / Local API)

| 항목 | 규칙 |
|---|---|
| 모드 표시 | Header의 `Data Mode` + `Sample` / `Local API` 전환 버튼. 제목 옆 `Sample Data` 또는 `Local API · Read-only` 배지 |
| URL | Local은 `?source=local`. 메뉴·목록·상세·탭 링크가 모두 같은 모드를 유지 (새로고침·뒤로가기 포함) |
| 기본값 | Sample. Local은 명시적으로 선택했을 때만 API 요청 |
| 모드 전환 | 상세 화면에서 전환하면 해당 목록으로 이동 (Sample과 Local은 ID가 다름) |
| 실패 | Local 오류 시 Mock으로 대체하지 않고 Error State + `Try again` |
| 건수 | Dashboard 카드는 목록 API의 `total`. 오류는 `Unavailable` (0으로 표시하지 않음). Incident는 `Incident Records` (공격 건수 아님) |
| Log Source 차트 | 분류(Network / Web / Host)를 먼저, 저장된 `source_type` 값(`suricata` / `nginx` / `auditd`)을 그대로 고정폭 글씨로 함께 표시 (도구 이름 대소문자를 바꾸지 않음). 건수와 비율. 전체 0건이면 비율 `N/A`, 합계가 전체와 다르면 비율 생략. 0건을 센서 장애로 표시하지 않음 |
| Attack Path 미리보기 | Incident를 고르기 전에는 요청하지 않음. `No incidents found.` / `No Attack Path stored for this incident.` / Error State를 구분 |
| 자유 텍스트 | Local에서 `title`, `reason`, `matched_fields`, Reason `description`, Timeline `label`, Node `label`, Edge `relation`은 표시 계약 전까지 표시하지 않음 |

## 12.2 Dashboard Analysis Pipeline

Dashboard 맨 위 요약은 분석 흐름 `Events → Detections → Incidents`(Local은 `Incident Records`)로 표시한다.

| 항목 | 규칙 |
|---|---|
| 숫자 | Sample은 Mock 개수, Local은 목록 API `total`. 오류는 `Unavailable` + `Try again`, 로딩은 `Loading…` (0으로 표시하지 않음) |
| 단계 사이 문구 | `Rule matching`, `Correlation` (처리 단계 이름일 뿐, 인과관계나 공격 성공을 뜻하지 않음) |
| 칩 | 저장된 데이터로 센 숫자만. Events = 분류별(Network / Web / Host), Detections = Rule별(0건 숨김), Incidents = 상태별(0건 숨김) |
| 칩 출처 (Local) | Events: Log Source 차트의 소스별 `total`, Detections: `statistics/detections`의 `by_rule`, Incident Records: Incidents 목록 API의 상태 필터 `total`(`limit=1`). 하나라도 실패하면 해당 칩 전체를 숨김 (일부 숫자만 보여주지 않음) |
| 비율 막대 | 칩 합계가 단계 숫자와 **같을 때만** 그림 (Log Source 차트와 같은 규칙). 칩 앞 색 점이 막대 색과 짝 |
| 금지 | 증감률·추세선·점수처럼 계약에 없는 값, 장식용 꺾은선(추세로 오해됨) |
| 안내 | Sample: `Sample records only. Incidents are candidates, not confirmed attacks.` / Local: `Stored API snapshot. Incident records are candidates, not confirmed attacks.` |

## 12.3 배경·장식 색

- 배경은 본문과 함께 스크롤되는 그라데이션(위: 짙은 검푸른색 → 남색 → 아래: 청록), 유리 카드 테두리는 하늘색 네온이다.
- 장식에는 **파랑·남색·청록 계열만** 쓴다. 초록(Observed), 보라(Inferred), 노랑·주황(Sample 모드, Severity), 빨강(Severity)은 이미 뜻이 있으므로 장식에 쓰지 않는다.
- 표 등 넓은 콘텐츠의 스크롤바와 기본 입력 요소는 어두운 색(`color-scheme: dark`)을 쓴다.
- 긴 ID는 화면에서만 `…`로 줄이고(CSS), 실제 글자와 툴팁(`title`)에는 전체 ID를 유지한다.
- 다른 상세로 이동하는 ID 링크 칩(예: Correlation Reason의 `↳ <event_id>`)은 하늘색 글자·배경, hover 밑줄, 키보드 포커스 테두리로 일반 태그와 구분한다.

## 13. 변경 이력

| 날짜 | 변경 | 작성 |
|---|---|---|
| 2026-11-01 | 초안 작성 (Phase 4 공통 UI 기준) | Frontend |
| 2026-11-20 | 4.3 Severity를 계약 5단계(`critical`, `informational` 추가)로 갱신, 단계 목록·라벨 단일 출처(`utils/severity.js`) 규칙 추가 | Frontend |
| 2026-11-28 | 6장 Unknown 관계·Attack Path 별칭·Node 선택, 6.1 Timeline(서버 순서), 11장 Local Evidence Metadata, 12.1 데이터 모드 추가 (Dashboard 개선 요청서 반영) | Frontend |
| 2026-12-01 | 8장 아이콘 레일·메뉴 아이콘, 12.1 Log Source 표기, 12.2 Dashboard Analysis Pipeline, 12.3 배경·장식 색 추가 (Phase 12) | Frontend |
| 2026-12-05 | 12.3 링크 칩 표시 규칙 추가 (Phase 13 Reason 링크 재현 결과) | Frontend |
