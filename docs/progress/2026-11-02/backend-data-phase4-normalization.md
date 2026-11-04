# Development Log — 2026-11-02

## 1. General Information

| Field | Value |
|---|---|
| Date | 2026-11-02 |
| Author | `[실제 GitHub ID 입력 필요]` |
| Work Area | Backend / Data |
| Task | Phase 4 — Common Event Normalization |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [Commit 0c2b3d9](https://github.com/psalms5110/2026-fall-semester-capstone/commit/0c2b3d9) |

## 2. Objective

Nginx Access Log와 Suricata EVE JSON을 공통 데이터 구조인 Common Event Schema v0.1.0으로 정규화하고, PostgreSQL 저장소와 연동할 수 있는 Backend 데이터 처리 기반을 구현한다.

로그 소스별 필드 차이를 공통 Event 구조로 통합하되, 실제 로그에서 관측되지 않은 정보는 임의로 생성하지 않는다. 또한 관측 데이터인 Event와 보안적 판단 결과인 Detection을 분리하고, Raw Evidence 추적 및 민감정보 정제를 적용하는 것을 목표로 한다.

완료 기준은 실제 로그의 정규화, 공식 JSON Schema 검증, 저장소 관련 테스트 및 개발 문서 작성이다.

## 3. Work Performed

### 3.1 Common Event Normalization

- Nginx와 Suricata Parser의 출력 데이터를 Common Event Schema v0.1.0 구조로 변환하는 Normalizer를 구현 및 개선하였다.
- 필수 필드와 데이터 타입을 공식 JSON Schema에 맞게 처리하였다.
- 로그의 원본 타임존을 UTC ISO 8601 형식으로 변환하였다.
- Suricata timestamp의 마이크로초 정밀도를 유지하도록 처리하였다.
- 관측되지 않은 IP, Port, Host, User, Process 등의 값은 null로 처리하였다.
- HTTP method, URL path, status code를 공통 HTTP 하위 객체로 매핑하였다.

### 3.2 Sensitive Data Sanitization

- `backend/app/normalizers/sanitization.py`에 민감정보 정제 기능을 구현하였다.
- URL Query Parameter 및 원본 데이터에 포함될 수 있는 비밀번호, Token, Cookie, Authorization 등의 민감정보를 정제하도록 처리하였다.
- `raw_event`는 원본과 동일한 구조를 보장하지 않는 정제 데이터로 관리하였다.
- 원본 로그의 민감정보가 그대로 저장되거나 제공되지 않도록 정제 로직을 적용하였다.

### 3.3 PostgreSQL Repository

- SQLAlchemy와 psycopg를 활용하여 PostgreSQL 연결 및 Repository 구현을 진행하였다.
- `backend/app/database.py`에 데이터베이스 연결 설정을 구현하였다.
- `backend/app/repositories/postgres.py`에 Event 저장 및 조회 기능을 구현하였다.
- In-memory Repository와 PostgreSQL Repository를 구분하여 데이터 저장소 구현을 분리하였다.
- 별도 테스트 데이터베이스를 이용해 PostgreSQL 관련 기능을 검증하였다.
- 필요한 Python 패키지를 `backend/requirements.txt`에 명시하였다.

### 3.4 Sample Ingestion and Schema Validation

- 기존 Ingestion Pipeline을 활용하여 BASE-001 Nginx 및 Suricata 샘플을 처리하였다.
- Nginx 샘플 9건과 Suricata 샘플 9건을 Common Event로 변환하였다.
- 실제 샘플을 대상으로 공식 Common Event JSON Schema 검증 테스트를 추가하였다.
- Event ID 중복 여부, Raw Evidence 참조 필드, HTTP 객체 조건 등을 확인하였다.
- Nginx 로그만으로 확인할 수 없는 목적지 IP는 null로 유지하였다.

### 3.5 Documentation

- `docs/data/normalization.md`를 작성하여 정규화 흐름, 로그별 필드 매핑, Timestamp 처리, 민감정보 정제, 검증 결과 및 설계상 주의사항을 기록하였다.

### 3.6 Git Management

- 기능 브랜치 `feat/backend-event-repository`에서 작업 결과를 정리하였다.
- Python 실행 중 생성된 `__pycache__` 파일은 커밋 대상에서 제외하였다.
- 소스 코드, 테스트 및 기술 문서 9개 파일을 커밋하였다.
- Commit: `0c2b3d9`
- Commit Message: `feat(backend): complete phase 4 normalization`
- 원격 저장소의 동일 브랜치로 Push를 완료하였다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
|---|---|---|
| Nginx Sample Ingestion | BASE-001 Nginx 샘플 파일 처리 | Passed — 9건 수집, 오류 0건 |
| Suricata Sample Ingestion | BASE-001 Suricata 샘플 파일 처리 | Passed — 9건 수집, 오류 0건 |
| Common Event Schema | `test_sample_normalization_contract.py` | Passed — 실제 샘플 18건 검증 |
| Normalizer Tests | `test_normalizers.py` | Passed |
| PostgreSQL Repository | `test_postgres_repository.py` 및 별도 테스트 DB | Passed — PostgreSQL 관련 테스트 6개 |
| Full Backend Test Suite | `python -m unittest discover -s tests -v` | Passed — 전체 57개 테스트 |
| Git Commit | Commit `0c2b3d9` | Passed |
| Git Push | `feat/backend-event-repository` 원격 브랜치 확인 | Passed |
| Working Tree | `git status` | Clean |

## 5. Deliverables

### 생성 및 수정 파일

- `backend/app/database.py`
- `backend/app/normalizers/common_event.py`
- `backend/app/normalizers/sanitization.py`
- `backend/app/repositories/postgres.py`
- `backend/requirements.txt`
- `backend/tests/test_normalizers.py`
- `backend/tests/test_postgres_repository.py`
- `backend/tests/test_sample_normalization_contract.py`
- `docs/data/normalization.md`

### 주요 검증 데이터

- `lab/samples/nginx/baseline-001.log`
- `lab/samples/suricata/baseline-001.jsonl`
- `docs/specs/schemas/common-event.schema.json`

### Git 결과

- Branch: `feat/backend-event-repository`
- Commit: `0c2b3d9`
- Commit Message: `feat(backend): complete phase 4 normalization`
- Remote Push: Completed

## 6. Issues & Limitations

- Issue: 기존 Python 실행 과정에서 `__pycache__` 파일이 변경되어 Git 변경 목록에 포함되었다.
- Resolution: 기존 추적 캐시 파일의 변경을 되돌리고 새로 생성된 캐시 파일을 제거하여 소스 코드 및 문서만 커밋하였다.
- Issue: 기존 테스트만으로는 실제 샘플 로그가 공식 Common Event JSON Schema를 만족하는지 직접 확인하기 어려웠다.
- Resolution: 실제 BASE-001 샘플을 처리하고 각 Event를 JSON Schema로 검증하는 테스트를 추가하였다.
- Limitation: auditd 필드 매핑은 실제 Lab 샘플 확보 후 확장해야 한다.
- Limitation: Detection 및 Incident 처리와 FastAPI 조회 API의 전체 연동은 이번 Phase의 검증 범위에 포함하지 않았다.
- Limitation: Raw Evidence의 장기 보존 및 운영 환경에서의 추적 체계는 별도 설계가 필요하다.
- Limitation: 기능 브랜치에 Push한 상태이며 main 브랜치 병합 여부는 별도 Pull Request 및 리뷰를 통해 진행해야 한다.

## 7. Next Steps & Dependencies

- 다음 작업: 팀 개발 계획에 따라 다음 Backend/Data 단계의 데이터 처리 및 API 연동 작업 진행.
- 다른 담당 영역에 필요한 전달 사항: Common Event Schema v0.1.0의 필드와 의미를 기준으로 Detection 및 Frontend 데이터 연계를 진행해야 한다.
- 선행 조건: Detection Result Schema, Incident Model, API Contract 등 기존 `docs/specs/` 계약을 확인한 후 연동한다.
- 추가 확장: auditd 실제 샘플 확보 후 Parser 및 Normalizer 필드 매핑을 검토한다.
- Pull Request: 팀 코드 리뷰 및 main 브랜치 병합 절차 진행.

## 8. References

- [Common Event Schema v0.1.0](../../specs/common-event-schema.md)
- [Common Event JSON Schema](../../specs/schemas/common-event.schema.json)
- [API Contract v0.1.0](../../specs/api-contract.md)
- [Normalization Implementation](../../data/normalization.md)
- [BASE-001 Nginx Sample](../../../lab/samples/nginx/baseline-001.log)
- [BASE-001 Suricata Sample](../../../lab/samples/suricata/baseline-001.jsonl)
- [Backend Phase 4 Commit](https://github.com/psalms5110/2026-fall-semester-capstone/commit/0c2b3d9)
