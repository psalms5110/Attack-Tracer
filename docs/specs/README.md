# Project data contracts — v0.1.0 (review draft)

이 디렉터리는 「침해사고 로그 분석 및 공격 추적 플랫폼」의 모듈 간 **공식 계약 후보**를 단일 위치에서 관리한다. 역할별 가이드는 *업무 수행 방향*, 이곳은 *필드·타입·상호 참조 및 API 응답*을 정의한다. 계약은 팀 리뷰와 PR 승인 전까지 **확정이 아닌 v0.1 초안**이다.

| 계약 | 원칙적 소유/협의 | 기계 검증 |
|---|---|---|
| [Common Event Schema](common-event-schema.md) | Backend / Data ↔ Lab, Detection | [`schemas/common-event.schema.json`](schemas/common-event.schema.json) |
| [Detection Result Schema](detection-result-schema.md) | Detection / Correlation ↔ Backend | [`schemas/detection-result.schema.json`](schemas/detection-result.schema.json) |
| [Incident Model](incident-model.md) | Detection / Correlation ↔ Backend, Frontend | [`schemas/incident.schema.json`](schemas/incident.schema.json) |
| [API Contract](api-contract.md) | Backend / Data ↔ Frontend | URL, 필터, 응답 사례 |

## 준수 기준

1. 필드 이름, JSON 타입, `null` 처리, 식별자 및 참조 관계는 이 계약을 우선한다. 구현 코드는 이를 따라야 하며, 변경이 필요하면 먼저 PR로 계약 변경을 제안한다.
2. 로그에 없는 값을 추정하여 사실처럼 채우지 않는다. 부재·미관측·미산정은 `null`로 처리한다. 공통 필드에 없는 출처별 정보는 `source_fields`에 보존한다.
3. 기준 시간은 UTC ISO 8601 `Z` 표기이며, 소스의 원본 문자열은 `raw_event`/원본 참조로 보존한다.
4. `Event`, `Detection`, `Incident`는 서로 다른 개체다. 네트워크 `flow_id`는 `event_id`가 아니다.
5. 데이터셋 예시는 검증된 정제 샘플에서 만들었고, `SYNTHETIC-001` 예시는 **구현용 가상 데이터**이지 관측/검증 성과가 아니다.
6. API는 내부 Event와 구별된 **공개용 EventView**를 반환한다([`schemas/event-view.schema.json`](schemas/event-view.schema.json)). 인증·접근 범위·공개 여부를 검토하기 전 취약 실습 서비스나 근거 로그 API를 공개 인터넷에 노출하지 않는다.

## 예시·검증

- `examples/base001-nginx-event.json`, `examples/base001-suricata-event.json`: 저장소의 **익명화된 BASE-001** 레코드 기반 Event 예시
- `examples/synthetic-web-event.json`, `synthetic-detection.json`, `synthetic-incident.json`: **가상의 탐지 및 연관분석 구조** 예시
- `examples/synthetic-timeline.json`, `synthetic-attack-path.json`: 가상 Incident를 위한 API 응답 예시
- `examples/events-list-response.json`: List API 응답 예시
- `scripts/validate_contracts.py`: 구조와 참조 무결성의 일부를 검증. 실제 네트워크·DB·탐지 기능의 테스트는 아니다.

```bash
python -m pip install jsonschema  # 프로젝트 개발용 환경에서만 설치
python docs/specs/scripts/validate_contracts.py
```

## 확정 전 합의할 사항

- [ ] Lab: 원본 로그에서 실제 생성 가능한 필드 및 증거 참조 경로 검토
- [ ] Backend: 파서/정규화 데이터형, event_id 중복 방지·원본 보관 정책 검토
- [ ] Detection: rule_id, Severity/Confidence 의미, Event/Detection 연결 검토
- [ ] Frontend: 목록/상세/Timeline/Graph 응답 필드 및 결측값 표시 검토
- [ ] 전체: GitHub PR 승인, 변경 버전과 하위 호환성 결정

공통 계약 변경은 새로운 버전·변경 내역을 남긴다. 필드 제거/의미 변경 시 구현·예시·테스트를 같은 PR에서 갱신한다.
