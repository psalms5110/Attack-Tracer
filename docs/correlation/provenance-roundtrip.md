# Phase 7 — Backend Incident / Reason Provenance 재조회 정합성 검사

## 배경
Backend `PostgresIncidentRepository.get_by_id()`는 Reason 연결 Event ID를 정렬해 반환한다. Detection의 기존 `Reason Provenance Record`는 생성 시점의 Event ID 순서를 포함한 Backend Reason SHA-256을 보존한다. 순서만 달라도 기존 검증 함수를 그대로 호출하면 해시가 일치하지 않는다.

## 신규 검증 함수
`detection_engine/provenance_roundtrip.py`의 `verify_loaded_incident_provenance(incident, record)`는 별도로 조회한 Backend Incident와 Recon-Web sidecar의 정합성을 검사한다.

1. Incident ID와 스키마 버전 확인
2. Incident 및 Reason 내 중복 ID / 누락 참조 검사
3. 동일 Reason ID를 정확히 하나만 선택
4. 조회된 Reason Event ID와 sidecar Event ID의 **정확한 집합 일치** 확인
5. sidecar의 Event/Detection ID가 Incident 멤버에 포함되는지 확인
6. 순서만 생성 당시 배열로 복원해 **기존 SHA-256 및 Reason 메타데이터 검증 함수** 재사용

단순 정렬을 허용하는 것은 DB의 연관 관계 조회 표현 차이 때문이며, 새 Event를 삽입하거나 참조가 누락된 경우 허용하지 않는다.

## 범위 및 유의 사항
- 외부의 신뢰할 수 있는 저장 채널에서 각각 읽어 온 두 객체를 대조하는 **읽기 전용 순수 함수**다.
- sidecar를 DB에 저장하거나 가져오는 API가 **아니다**. Backend Schema, Repository 및 Migration은 변경하지 않았다.
- SHA-256 검증은 구조적 일관성과 우발적 변경 탐지일 뿐 서명·출처 인증·원본 무결성 인증이 아니다. 공격자가 객체와 해시를 함께 변경할 수 있다는 점을 유의한다.
- 현재 코드는 Recon-Web Reason 하나의 Provenance만 지원하며, HTTP 동일 요청 Reason의 상세 Provenance는 별도 정책 수립이 필요하다.
- 실제 PostgreSQL 저장·재조회 트랜잭션, 접근 제어, 백업·복구 및 Scenario B 실측 검증은 **미검증**이다.

## 테스트
`python3 -m unittest discover -s detection-correlation/tests -p 'test_provenance_roundtrip.py' -v`

DB 조회 시 정렬, 이벤트/탐지 참조 누락, 이유 설명 변조, 중복 Reason, 해시 변조, 입력 불변성 등을 합성 데이터로 검사한다.

Backend 담당자와 협의할 후속 항목: Provenance 저장 테이블·키 `(incident_id, reason_id)`, 권한·접근 감사, DB 마이그레이션 및 Reason 저장과의 원자성, 기존 Incident 승격 및 중복 처리 정책.
