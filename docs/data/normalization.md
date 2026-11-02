
# Common Event Normalization

## 1. 목적

Nginx Access Log와 Suricata EVE JSON을 Common Event Schema v0.1.0 형식으로 정규화한다.

정규화 과정은 로그에서 관측된 사실을 공통 구조로 변환하는 작업이다. 공격 여부, 공격 성공 여부, 탐지 Severity 등의 보안적 판단은 수행하지 않는다.

공식 필드 및 데이터 정책은 다음 문서를 기준으로 한다.

- `docs/specs/common-event-schema.md`
- `docs/specs/schemas/common-event.schema.json`

## 2. 처리 흐름

```text
Raw Log
  ↓
Parser
  ↓
Parsed Data
  ↓
Normalizer
  ↓
Common Event v0.1.0
  ↓
JSON Schema Validation
  ↓
Repository
```

Parser는 원본 로그를 소스별 구조로 해석한다.

Normalizer는 Parser 결과를 Common Event 필드에 매핑하고, timestamp 변환 및 민감정보 정제를 수행한다.

## 3. 로그별 필드 매핑

### 3.1 Nginx Access Log

| Common Event 필드 | 원본 필드 |
|---|---|
| `timestamp` | Nginx timestamp |
| `event_category` | `web` |
| `event_action` | HTTP 요청 여부에 따라 `http_request` 또는 `access_log` |
| `src_ip` | `remote_addr` |
| `user` | `remote_user` |
| `http.method` | `request_method` |
| `http.url_path` | `request_uri` |
| `http.status_code` | `status_code` |
| `dst_ip` | 관측되지 않으므로 `null` |
| `src_port`, `dst_port` | 관측되지 않으므로 `null` |

Nginx Access Log만으로 확인할 수 없는 목적지 IP나 포트는 추측하지 않는다.

### 3.2 Suricata EVE JSON

| Common Event 필드 | 원본 필드 |
|---|---|
| `timestamp` | `timestamp` |
| `src_ip` | `src_ip` |
| `src_port` | `src_port` |
| `dst_ip` | `dest_ip` |
| `dst_port` | `dest_port` |
| `http.method` | `http.http_method` |
| `http.url_path` | `http.url` |
| `http.status_code` | `http.status` |
| `source_fields` | 소스 고유 필드 |

Suricata의 `flow_id`는 Event ID와 구분한다. 여러 Event에서 재사용될 수 있으므로 `event_id`로 사용하지 않는다.

## 4. Timestamp 처리

모든 Event의 timestamp는 UTC ISO 8601 형식으로 저장한다.

예시:

```text
2026-10-14T12:48:02Z
```

Suricata 로그의 마이크로초 정밀도는 가능한 한 유지한다.

## 5. 민감정보 정제

정규화 과정에서 다음과 같은 민감정보를 검토하고 정제한다.

- 비밀번호
- 세션 ID
- Cookie
- Authorization 정보
- Access Token 및 API Key
- URL Query Parameter에 포함된 인증정보

`raw_event`는 원본과 동일한 구조를 보장하지 않는 정제된 데이터다.

## 6. 검증

Common Event JSON Schema는 다음 경로를 사용한다.

`docs/specs/schemas/common-event.schema.json`

검증은 Python `jsonschema`의 Draft 2020-12 Validator를 이용한다.

테스트 파일:

- `backend/tests/test_normalizers.py`
- `backend/tests/test_sample_normalization_contract.py`

실제 BASE-001 샘플 검증 결과:

| 로그 종류 | 수집 건수 | 오류 |
|---|---:|---:|
| Nginx | 9 | 0 |
| Suricata | 9 | 0 |
| 합계 | 18 | 0 |

전체 Backend 테스트: 57개 통과.

## 7. 설계상 주의사항

1. 관측되지 않은 값은 `null`로 처리한다.
2. Event에 공격 여부나 Detection Severity를 부여하지 않는다.
3. Nginx와 Suricata의 Event는 별도 기록으로 유지한다.
4. Suricata `flow_id`와 Common Event `event_id`를 혼동하지 않는다.
5. Raw Evidence는 `raw_ref`를 통해 추적 가능해야 한다.
6. 스키마 변경 시 공식 명세, JSON Schema, 예제 및 테스트를 함께 검토한다.

## 8. 향후 확장

- auditd 실제 샘플 확보 후 필드 매핑 추가
- Raw Evidence의 장기 보존 및 추적 방식 개선
- 추가 로그 소스에 대한 Parser 및 Normalizer 확장
