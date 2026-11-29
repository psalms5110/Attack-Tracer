# Reason Provenance 저장 계약 제안 v0.1 (Backend 검토 필요)

## 1. 현행 구현 확인
- `backend/app/repositories/postgres.py`: `correlation_reasons.reason_id`는 Primary Key이며 `incident_id`는 `incidents` 참조 FK다. `correlation_reason_events`는 `(reason_id, event_id)` 복합 PK를 사용한다.
- `backend/app/repositories/result_repository.py`: Incident 저장 트랜잭션에는 기존 Reason 3개 필드(`reason_id`, `description`, `event_ids`)만 전달된다. Provenance는 영속화되지 않는다.
- `detection_engine/reason_provenance.py`: Recon-Web의 `inferred` 상세 근거를 Sidecar Record로 보유한다. SHA-256은 우발적 변경 확인용이며 증거 인증용 서명이 아니다.
- `detection_engine/provenance_roundtrip.py`: 조회 시 정렬된 Reason Event ID와 기존 Sidecar의 의미상 일치 여부를 검증한다.
- 이번 제안은 공식 Incident v0.1.0 JSON Schema의 필드를 변경하지 않는다.

## 2. 제안 저장 단위 (승인 전, 미구현)
새 테이블 `correlation_reason_provenance`를 *제안*한다. 기존 Reason의 Primary Key가 전역 고유하므로 `reason_id`를 PK 및 `correlation_reasons.reason_id`를 참조하는 FK로 두고, `incident_id`는 추적과 조회 편의를 위한 별도 컬럼으로 제안한다. 저장 시 `correlation_reasons.incident_id`와 일치하도록 Repository 트랜잭션에서 강제 검증해야 하며, DB 차원 일관성 제약 방안은 Backend 담당자와 결정한다.

| 컬럼 후보 | 타입 제안 | 의미 |
| --- | --- | --- |
| `reason_id` | TEXT PK/FK | 기존 Reason 참조 |
| `incident_id` | TEXT FK | Incident 참조 및 조회 범위 |
| `schema_version`, `reason_version` | TEXT NOT NULL | 현행 0.1.0 |
| `relation_type`, `evidence_kind` | TEXT NOT NULL | 추론 관계 구분 |
| `event_ids`, `detection_ids` | JSONB NOT NULL | 생성 순서를 유지하는 참조 목록 |
| `matching_criteria` | JSONB NOT NULL | 허용된 근거 비교 필드 |
| `limitations` | JSONB NOT NULL | 고정된 한계 진술 |
| `backend_reason_sha256`, `record_sha256` | CHAR(64) NOT NULL | 기존 해시 비교용 |

Backend가 테이블 명칭, 컬럼/타입, FK/UNIQUE, 기록 보존 정책을 승인하기 전에는 확정 사양이 아니다. 특히 현재 모델이 전역 Reason ID를 가정하므로 여러 Incident 간 Reason 공유를 허용할지는 선행 합의가 필요하다.

## 3. Detection 인계 코드
`prepare_provenance_storage_handoff(incident, sidecar)`는 다음만 수행한다.

1. 정확히 승인된 Sidecar 키만 허용하고 Raw Log / 임의 필드 거부
2. Incident ID, Reason ID, Event/Detection 참조 집합 일치 여부 확인
3. Reason 원본 순서를 사용하여 기존 해시 및 상세 조건 재검증
4. JSON 호환 구조의 깊은 복사본을 반환

DB 쓰기, 조회, 파일 저장, 실제 Lab 증거 인증은 수행하지 않는다. 현 버전은 Recon-Web 한 종류만 지원하며 HTTP Reason 상세 저장은 별도 설계가 필요하다.

## 4. Backend 구현 시 수용 기준
- 기존 PostgreSQL 마이그레이션 수단 선정 후 비파괴 확장, 백업 및 롤백 절차 검증. `metadata.create_all()`을 마이그레이션으로 간주하지 않는다.
- Incident / Reason / Reason-Event / Provenance를 동일 트랜잭션에서 저장한다. 오류 발생 시 전체 롤백.
- FK 충돌·동일 Reason 재저장·해시 상이한 재저장·다중 Incident 참조에 대한 정책을 명확히 정의한다. 재시도 시 중복이 무조건 성공하거나 조용히 덮어써지면 안 된다.
- 기존 Incident 조회 API는 후방 호환성을 유지하고, 상세 Provenance의 접근 권한·마스킹·감사 로그·조회 실패 동작을 설계한다.
- DB에 보관된 값과 기존 Reason을 조회해 `verify_loaded_incident_provenance()`로 검증하는 PostgreSQL 통합 테스트 수행.
- 실제 Run Manifest 및 원본 로그/익명화 식별자 매핑 검증은 별도 Lab 검증 범위로 유지한다.

## 5. 구현 상태
이번 PR에서는 Detection 인계용 순수 함수와 8개 합성 테스트만 구현한다. DB 테이블·마이그레이션·API는 **미구현**이다. 이 문서는 Backend 팀의 검토 및 구현 수용 기준을 제시하는 검토안이다.

## 후속 별도 설계 (2026-11-25)

기존 Recon-Web 단일 Reason 제안은 그대로 보존한다. #103은 전체 Scenario B의 canonical/storage Reason ID 대응 및 단계별 provenance를 Incident 단위로 저장하는 별도 Draft다. [상세 저장 계약](../data/scenario-b-provenance-persistence.md](). 기존 단일 Reason 테이블 제안을 승인하거나 적용한 것이 아니다.
