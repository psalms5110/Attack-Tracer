# Common Event Schema v0.1.0

## 1. 목적과 경계

Nginx Access Log, Suricata EVE JSON, auditd 로그를 서로 비교·검색할 수 있는 공통 Event로 정규화한다. **관측(Event)**과 **보안적 판단(Detection)**을 분리한다. Event에 공격 성공 또는 탐지 Severity를 자동 부여하지 않는다.

초기 구현은 Nginx / Suricata HTTP 이벤트부터 시작하고, auditd 필드 매핑은 Lab의 실제 샘플 확보 후 확장한다. 구체적인 실험 결과/진행률은 `docs/progress/`에 기록한다.

## 2. 데이터 계약

| 필드 | JSON 타입 | 필수 | 정의 / 정책 |
|---|---|---|---|
| `schema_version` | string | O | `0.1.0`. 데이터 계약 버전 |
| `event_id` | string | O | Event 기록을 식별하는 고유 ID. Ingestion이 생성하며 재처리 시 중복 방지 정책 필요. Suricata `flow_id`와 구별 |
| `timestamp` | string | O | 관측된 이벤트 시각, UTC ISO 8601 `Z`; 원본 타임존을 올바르게 변환 |
| `source_type` | enum | O | `nginx`, `suricata`, `auditd` (확장 시 계약 수정) |
| `event_category` | enum | O | `web`, `network`, `host`, `authentication` |
| `event_action` | string | O | 예: `http_request`, `network_flow`, `process_exec` — Parser/Normalizer의 관측 수준 동작 |
| `host`, `user`, `process` | string \| null | O | 실제 로그 또는 검증된 수집 출처에서 확인한 경우만 기입 |
| `src_ip`, `dst_ip` | string \| null | O | 실제로 확인한 IP. 없으면 `null`; 빈 문자열 금지 |
| `src_port`, `dst_port` | integer \| null | O | TCP/UDP 포트 0~65535, 미관측 시 `null` |
| `http` | object \| null | O | HTTP 기록일 때 `{method,url_path,status_code}`. 없으면 `null` |
| `source_fields` | object | O | `flow_id`, `proto`, auditd 세부 필드 등 소스 고유 정보 |
| `raw_ref` | object | O | `{source_id, record_locator}`. 원본 레코드를 찾을 수 있는 참조. 아래 주의점 참조 |
| `raw_event` | string \| object \| null | O | *정제된* 원본 또는 `null`; 원본과 동일한 구조를 보장하지 않음. API에서 무조건 반환하지 않음 |

### HTTP 하위 필드

- `http.method`: `string` 또는 `null`, 예: `GET`, `POST`.
- `http.url_path`: `string` 또는 `null`, 경로 및 관측된 query 문자열. Query에 자격 증명·토큰이 들어 있으면 안전하게 정제한다.
- `http.status_code`: `integer(100~599)` 또는 `null`.
- **POST body는 Nginx Access Log에 일반적으로 없다.** 보지 못한 입력을 만들어 내면 안 된다.

### Raw Evidence 참조

`raw_ref.source_id`는 수집 환경 또는 데이터셋 식별자, `raw_ref.record_locator`는 파일·레코드 등 추적 가능한 식별자다. 예제는 `lab/samples/...#L1`을 사용한다. 운영 수집 시에는 로테이션과 수정에도 추적 가능하도록 파일 ID/오프셋/해시·수집 시각을 함께 설계해야 한다. **Git의 상대경로만으로 영구 증거 보존을 보장하지 않는다.**

## 3. 생성·검증 규칙

1. `event_id`는 HTTP 요청 1개 또는 해당 소스의 논리 이벤트 1개에 대응한다. Suricata `flow_id`는 여러 HTTP 이벤트에서 재사용될 수 있다.
2. `timestamp`는 해당 로그 레코드의 시각이며, Suricata의 마이크로초 정밀도는 유지 가능하다. 로그 종류 간 시계 차이는 매칭 규칙에서 다룬다.
3. `user`, `process`, 목적지 IP 등 누락 필드는 `null`. 예를 들어 Nginx 로그만으로 서버의 dst IP가 관측되었다고 단정하지 않는다.
4. `event_action=http_request` 및 `event_category=web`의 경우 `http`는 `null`이 아니어야 한다.
5. Event의 정상/공격 Ground Truth는 별도 `lab/scenarios/`에서 유지한다. URI에 `/vulnerabilities/`가 포함된다는 사실만으로 공격을 판정하지 않는다.
6. `raw_event`는 정제본만 공유한다. 세션·Cookie·비밀번호·토큰·내부 비밀정보는 저장·제공 전에 검토한다.
7. 샘플의 Nginx와 Suricata는 별도 **Event**다. 두 로그가 같은 사용자 동작을 가리킬 수 있지만 1:1 일치는 시간·HTTP 메서드·경로·출발지 등 복합 증거로 판별한다.

## 4. Lab BASE-001에 적용하는 예시

- [Nginx 첫 번째 정상 요청](examples/base001-nginx-event.json)
- [Suricata 첫 번째 정상 HTTP Event](examples/base001-suricata-event.json)
- 가상 공격 데이터(테스트 전용): [synthetic-web-event.json](examples/synthetic-web-event.json)
- 구조 검증: [JSON Schema](schemas/common-event.schema.json)

실제 파서가 동일한 Event를 생성한다는 뜻은 아니다. 예시는 현재 샘플과 계약의 양립 가능성을 보여주는 기대 출력 초안이다.

## 5. 변경 영향

Backend Parser/Normalizer, Detection 입력, PostgreSQL 컬럼/JSONB, Frontend API 타입이 모두 영향을 받는다. 변경 시 예제·Schema·검증기를 같이 수정한다.
