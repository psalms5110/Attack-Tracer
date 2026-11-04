# Development Log — 2026-11-04

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-04 |
| Author | psalms5110 |
| Work Area | Backend / Data |
| Task | Phase 6 — PostgreSQL Result 및 Attack Path Repository 구현 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | N/A |

## 2. Objective

프로젝트에서 정의한 Common Event Schema, Detection Result, Incident Model 등의 데이터 계약을 바탕으로 PostgreSQL에 Detection, Incident 및 Attack Path 데이터를 저장하고 조회할 수 있는 Repository를 구현한다.

데이터 간 참조 관계와 입력값 검증을 적용하고, 실제 PostgreSQL 환경에서 저장 및 조회 기능을 검증하는 것을 목표로 한다.

## 3. Work Performed

- PostgreSQL Repository에 Detection 및 Incident 관련 테이블 추가
- Detection과 Event 간 연결 테이블 구성
- Incident와 Event, Detection 간 연결 테이블 구성
- Correlation Reason 및 관련 Event 연결 테이블 구성
- Incident별 Attack Path 저장 테이블 구성
- Attack Path의 Node와 Edge 데이터를 JSONB 형식으로 저장하도록 구현
- Result Repository에서 Detection 및 Incident 데이터의 입력값과 참조 관계 검증
- Attack Path Repository에서 Node, Edge의 필수 필드, 중복 ID, 연결 대상 및 Event 참조 관계 검증
- PostgreSQL 통합 테스트에서 테스트 데이터가 기존 데이터 조회 결과에 영향을 주지 않도록 테스트용 IP 필터 적용
- 데이터베이스 구조 문서 작성

주요 설정 및 검증 명령:
- PostgreSQL 환경에서 통합 테스트 수행
- RUN_POSTGRES_TESTS=1 환경변수를 사용
- Python unittest를 이용해 테스트 실행
- 데이터베이스 접속 정보는 환경변수로 관리

관련 코드 및 문서:
- `backend/app/repositories/postgres.py`
- `backend/app/repositories/result_repository.py`
- `backend/app/repositories/attack_path_repository.py`
- `backend/tests/`
- `docs/data/database-schema.md`
- `docs/specs/`

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| PostgreSQL Schema | `test_postgres_schema.py` | Passed |
| Result Repository | `test_result_repository.py` | Passed |
| Incident Repository | `test_incident_repository.py` | Passed |
| Attack Path Repository | `test_attack_path_repository.py` | Passed |
| PostgreSQL Integration | PostgreSQL 연결 환경에서 통합 테스트 실행 | Passed |
| 전체 테스트 | `python -m unittest discover -s tests -v` | Passed |

## 5. Deliverables

- 생성/수정한 파일:
  - `backend/app/repositories/postgres.py`
  - `backend/app/repositories/result_repository.py`
  - `backend/app/repositories/attack_path_repository.py`
  - `backend/tests/test_postgres_repository.py`
  - `backend/tests/test_postgres_schema.py`
  - `backend/tests/test_result_repository.py`
  - `backend/tests/test_incident_repository.py`
  - `backend/tests/test_attack_path_repository.py`
  - `backend/tests/test_result_repository_integration.py`
  - `docs/data/database-schema.md`
  - `.gitignore`
- 테스트 결과: PostgreSQL 환경 및 전체 테스트 성공
- PR / Commit: N/A

## 6. Issues & Limitations

- Issue:
  - PostgreSQL 통합 테스트에서 기존 데이터가 조회 결과에 포함되어 예상 건수와 실제 결과가 달라지는 문제 발생
- Resolution:
  - 테스트 데이터에 고유한 테스트용 IP를 지정하고 조회 조건에 적용하여 테스트 데이터 범위를 분리
  - 기존 데이터베이스 데이터를 삭제하지 않고 테스트 수행
- Limitation:
  - `metadata.create_all()`은 기존 테이블의 스키마 변경을 Migration처럼 적용하지 않으므로 별도 Migration 적용 여부 검토 필요
  - 프론트엔드 연동 및 전체 Detection/Correlation 흐름의 통합 검증은 이번 작업 범위에 포함하지 않음

## 7. Next Steps & Dependencies

- 다음 작업:
  - Detection/Correlation 담당 영역과 Repository 데이터 구조 및 연결 방식 검토
  - FastAPI 조회 API와 Repository 연동
  - 프론트엔드 조회 흐름과 API 계약 일치 여부 검증
- 다른 담당 영역에 필요한 전달 사항:
  - Detection 및 Incident 저장 구조와 Attack Path 조회 구조 공유
  - 데이터 계약 및 API 계약을 기준으로 연동
- 선행 조건 또는 차단 요인: 없음

## 8. References

- `docs/specs/`
- `docs/data/database-schema.md`
- `backend/README.md`
- `backend/app/repositories/`
- `backend/tests/`

---
