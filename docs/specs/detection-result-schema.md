# Detection Result Schema v0.1.0

## 1. 의미와 책임

Detection은 정규화된 Event를 근거로 규칙이 보안적 의미를 부여한 **판정 결과**다. `Event ≠ Detection`이며 HTTP 200이나 취약점 페이지 접속만으로 침해 성공으로 판정하지 않는다.

Detection / Correlation 모듈이 탐지 결과를 생성하고, Backend / Data가 영속 저장·조회 및 API 계약 구현을 담당한다. 두 모듈의 인계 방식(내부 함수/파일/API)은 구현 시 선택하되 아래 데이터 구조는 공유한다.

## 2. 필수 필드

| 필드 | 타입 | 의미 |
|---|---|---|
| `schema_version` | string | `0.1.0` |
| `detection_id` | string | Detection 결과 고유 식별자 |
| `rule_id`, `rule_version` | string | `DET-002`, `0.1.0` 등 규칙 및 해당 버전 |
| `detected_at` | UTC timestamp | 판정이 생성된 시각. `event.timestamp`와 구분 |
| `detection_type` | string | 예: `web_attack_attempt` |
| `severity` | enum | `informational`, `low`, `medium`, `high`, `critical`; Event의 Severity와 혼용하지 않음 |
| `confidence` | number(0~1) \| null | 판정 근거의 신뢰 수준. 미산정이면 `null`; 공격 성공 확률이 아님 |
| `reason` | string | 어떤 증거 때문에 규칙이 발동했는지 사람이 설명 가능한 문장 |
| `event_ids` | nonempty string[] | 판정을 뒷받침하는 Event 참조; 실제 저장된 Event만 연결 |
| `matched_fields` | object | 조건에 사용한 필드/표현(보안상 안전하게 정제) |
| `assessment` | enum | `suspicious_activity`, `attack_attempt`, `confirmed_activity`; 확증 없는 성공 판정 금지 |

## 3. 규칙 해석 원칙

- `DET-002`는 *Web Attack Attempt* 탐지 규칙 영역이다. SQLi/Command Injection 요청을 의심한 사실과 서버 침해 성공은 별개다.
- `confidence`는 근거의 일관성 및 추론 신뢰도를 위한 보조값이다. 보정·산식·검증이 없으면 **`null`을 유지**한다.
- `severity`와 `confidence`를 숫자 변환하거나 동일 의미로 표시하지 않는다.
- `matched_fields`에 Cookie, Password, 민감한 POST body를 그대로 복사하지 않는다.
- 다수의 Event가 같은 Detection을 뒷받침할 수 있으며, 모든 Event를 강제로 Detection에 포함시키지 않는다.

## 4. 개발/검증용 샘플

[synthetic-detection.json](examples/synthetic-detection.json)은 별도 [가상 Event](examples/synthetic-web-event.json)를 참조한다. 실제 공격 관측/DET-002 동작 성과가 아니다.

검증: [`schemas/detection-result.schema.json`](schemas/detection-result.schema.json). 이 구조 검증은 탐지 정확도를 보장하지 않는다.
