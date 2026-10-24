# Incident & Correlation Model v0.1.0

## 1. 개념

Incident는 Event/Detection을 시간·개체·행위·근거로 연관 지어 만든 **분석 단위**다. 단순 동일 IP, 단순 시간 근접, 시나리오 순서 일치만으로 인과관계를 확정하지 않는다. 원본에서 직접 관측한 관계(`observed`)와 Correlation으로 추론한 연결(`inferred`)을 UI와 저장 모델에서 구별한다.

## 2. 데이터 계약

| 필드 | 타입 | 의미 |
|---|---|---|
| `schema_version` | string | `0.1.0` |
| `incident_id` | string | 고유 Incident 식별자 |
| `title` | string | 과장되지 않은 요약 |
| `status` | enum | `candidate`, `under_review`, `closed`; `candidate`는 사고 확정이 아님 |
| `start_time`, `end_time` | UTC timestamp | 포함 Event의 관측 시각 범위 (시작 ≤ 종료) |
| `severity` | enum \| null | Incident 수준 정책에 따라 산정. 미산정은 `null` |
| `confidence` | number(0~1) \| null | Correlation 근거 수준, 미산정이면 `null` |
| `event_ids` | nonempty string[] | 포함된 Event ID. 원본 참조 가능한 실제 이벤트만 연결 |
| `detection_ids` | string[] | 해당 Incident의 탐지 결과 ID. 빈 배열 허용 |
| `correlation_reasons` | array | `reason_id`, `description`, `event_ids`(연결 근거 Event 목록) |

시나리오의 단계는 Incident 데이터로 표현하며, Network Recon → Web Attack Attempt → Host → Outbound의 4단계를 하드코딩해서 자동 생성하지 않는다. 단계 누락/미관측도 정당한 데이터 상태다.

## 3. Timeline / Attack Path

- **Timeline**은 Incident에 포함된 Event를 시각 기준으로 정렬한 목록이며, 각 항목은 `event_id`와 `observed_at`을 반드시 보유한다. 동일 시각은 원본 정밀도·기록 순서로 처리하며 임의 순서를 공격 인과관계로 해석하지 않는다.
- **Attack Path Node**: `node_id`, `entity_type`, `label`(정제된 표시값).
- **Attack Path Edge**: `edge_id`, `from_node`, `to_node`, `relation`, `evidence_kind` (`observed|inferred`), `event_ids`, `reason_id|null`.
- `inferred` Edge에는 설명 가능한 `reason_id`를 연결한다. `observed` Edge도 가능한 한 원본 Event와 이어져야 한다.
- `confidence`가 미산정이라면 수치 대신 `미산정`으로 표현한다.

## 4. Evidence Traceability

```text
Incident → Detection / Event → raw_ref → 정제된 Raw Evidence
Attack Path Edge → Reason + 관련 Event → raw_ref
```

Evidence를 찾을 수 없거나 외부 제공이 안전하지 않은 경우 명시적으로 접근 실패/마스킹 상태를 표시한다. 실제로 관측되지 않은 관계를 꾸며내지 않는다.

## 5. 예시 및 검증

- [가상 Incident](examples/synthetic-incident.json)
- [가상 Timeline API](examples/synthetic-timeline.json)
- [가상 Attack Path API](examples/synthetic-attack-path.json)
- 구조 검증: [`schemas/incident.schema.json`](schemas/incident.schema.json)

위 예시는 Scenario B의 완료 결과가 아니다. 시계 정합성, 참조 무결성, 잘못된 Correlation에 대한 부정 테스트는 구현 단계에서 수행한다.
