# Backend / Data — Parser, Normalizer & Repository

> 2026-12-07 최종 기능 통합: #194 및 #183의 정확한 head CI 각 5종 성공, main `439b98b`에 통합 완료. PostgreSQL/FastAPI의 합성 검증과 동시 저장·조회 결과는 [통합 검증](../docs/evaluation/v07-integrated-validation.md), 실행 기준은 [사용자 가이드](../docs/integration-guide.md)를 따른다. 실제 Run 인수·운영 인증·공용 DB 적용은 미검증이다. 아래 날짜별 기록 및 구현표는 작성 당시의 상태를 보존한다.


> 2026-11-28 최신 통합 후보 #159: CI 3종/6 jobs 성공. [설치 및 실행 재현 가이드](../docs/history/reproduction-guide.md)가 최신 코드 기준, 환경, DB 없는 검증 및 격리 CI/현장 실행의 구분을 안내한다. 아래 날짜가 명시된 설명은 기존 시점의 역사적 기록이며 현재 기능 상태는 최신 가이드와 [종합 검증](../docs/evaluation/scenario-b-consolidated-validation-20261128.md)을 우선한다. main 미병합, 실제 Lab 및 운영 승인 별도.

본 디렉터리는 `Nginx Access Log`와 `Suricata EVE JSON`을 정규화하고, Common Event와 이후 분석 결과를 PostgreSQL에 저장·조회하는 구현 영역이다.

> 기존 구현표 기준: 2026-11-15. 최신 검증(2026-11-25)은 아래 별도 요약 및 [Project Status](../docs/history/project-status-2026-11-25.md)를 따른다. 운영 배포와 합성 CI는 별개다.

## 이전 통합 검증 (2026-11-25)

- main의 [Backend Phase 12 기록](../docs/progress/2026-11-24/backend-data-phase12-data-quality-performance.md): BASE-001 18건 정상 처리, 별도 성능 측정 및 회귀 결과.
- [#94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94): 합성 전체 Incident/Attack Path 저장, 부분 사건 공존 및 rollback, UTC Timeline 정렬 검증. [#95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95)에서 실제 일회용 DB/API/Chromium 확인. 둘 다 Draft.
- [#96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96): RAW auditd 실행 기록 Parser/Normalizer/파일 ingestion 독립 CI 통과. 기존 CLI에는 미연동, 실제 RAW 확인 필요.
- 기존 Reason Binding/Provenance 영속화와 결합 트랜잭션은 미확정. [#82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) Raw Evidence 보호 제안과 상당 부분 일치하는 Backend 구현이 main dfa5688에 반영되었다. Local UI 통합 및 전체 CI는 별도이며 운영 공개하지 않는다.

## 1. 기존 구현 범위 (2026-11-15 기준)

| 단계 | 실제 코드 | 현재 상태 |
| --- | --- | --- |
| Nginx Parser | `app/parsers/nginx.py` | 구현됨, 관련 단위 테스트 존재 |
| Suricata Parser | `app/parsers/suricata.py` | 구현됨, EVE JSON 입력 |
| Common Event Normalization | `app/normalizers/` | v0.1.0 정규화·정제 구현 |
| File Ingestion | `app/ingestion/cli.py` | JSONL Event/Error 출력 CLI 구현 |
| Event Repository | `app/repositories/in_memory.py`, `postgres.py` | 메모리·PostgreSQL 구현 |
| Detection/Incident Repository | `app/repositories/result_repository.py` | 저장·조회 및 참조 검증 구현 |
| Attack Path Repository | `app/repositories/attack_path_repository.py` | 저장·조회 구현 |
| FastAPI 조회 Router | `app/api/routes.py`, `app/api/schemas.py`, `app/main.py` | Read-only API 구현·Mock Repository 기반 계약 테스트 존재, 실제 운영 DB 연계 미검증 |
| Detection / Correlation 실행 | `../detection-correlation/` | 독립 모듈; DB/API 자동 연동은 별도 작업 |

PostgreSQL 통합 테스트 수행에 대한 팀원 기록은 [2026-11-04 Backend 개발 로그](../docs/progress/2026-11-04/backend-data-phase6-postgres-repository.md)에 있다. 이 README를 작성하면서 운영 DB나 팀원 개발 환경의 테스트를 다시 실행한 것은 아니다.

## 2. 환경 및 의존성

- Python 3 사용. `backend/requirements.txt` 기준 SQLAlchemy 2.x와 Psycopg 3.x를 요구한다.
- 설치 전 프로젝트별 가상환경을 이용한다. 개발 환경에서 사용하는 Python 버전은 팀이 확인해 기록한다.

```bash
cd /path/to/2026-fall-semester-capstone
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r backend/requirements.txt
```

## 3. BASE-001 정제 샘플을 처리하는 방법

다음은 저장소에 공개된 BASE-001 파일을 읽고 **새로운 임시 폴더**에 Common Event 및 오류 보고서를 출력하는 예시다. 원본 파일은 수정하지 않는다.

```bash
cd /path/to/2026-fall-semester-capstone
umask 077
OUT_DIR=$(mktemp -d)

PYTHONPATH=backend python3 -m app.ingestion.cli \
  --nginx lab/samples/nginx/baseline-001.log \
  --suricata lab/samples/suricata/baseline-001.jsonl \
  --nginx-source-id baseline-001-nginx \
  --suricata-source-id baseline-001-suricata \
  --output-dir "$OUT_DIR"

wc -l "$OUT_DIR"/*.jsonl
```

출력 파일은 `events-nginx.jsonl`, `events-suricata.jsonl`, `errors-nginx.jsonl`, `errors-suricata.jsonl`이다. BASE-001 데이터는 원래 Nginx 9건·Suricata HTTP 9건의 대응 관측을 기록했다. 실제 처리 건수와 오류 유무는 실행 시 CLI 출력으로 다시 확인해야 한다.

- `--nginx-source-id` 및 `--suricata-source-id`는 같은 원본 소스의 재수집에서 안정적으로 유지해 Event ID 생성 정책과 일관성을 맞춘다.
- CLI는 **출력 파일이 이미 존재하는 디렉터리에는 덮어쓰지 않는다.** 다른 데이터 실험에는 새 출력 디렉터리를 사용한다.
- `http.url_path`는 분석용 URI이며 필요한 경우 쿼리를 포함한다. 로그 정제·외부 공유 시 비밀값 유출 여부를 별도 확인한다.

## 4. 테스트

```bash
cd /path/to/2026-fall-semester-capstone
python3 -m pip install -r backend/requirements.txt pytest jsonschema
PYTHONPATH=backend python3 -m pytest -q backend/tests/test_api.py backend/tests/test_parsers.py backend/tests/test_normalizers.py backend/tests/test_ingestion_pipeline.py
```

위 명령은 실제 PostgreSQL 서버에 연결하지 않는 API/Parser/Normalizer/Ingestion 회귀 테스트다. GitHub PR의 [Frontend/Backend Quality Checks](../.github/workflows/team-quality-tests.yml)가 이 테스트를 자동 실행한다. DB 통합 테스트는 별도 준비된 격리 테스트 DB에서만 실행해야 한다.

테스트 구현은 `backend/tests/`에 있다. PostgreSQL에 실제 접속하는 일부 통합 테스트는 기본적으로 건너뛰도록 구성되어 있다. 해당 테스트 실행에는 별도 준비된 **격리 테스트 데이터베이스**, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `RUN_POSTGRES_TESTS=1` 등이 필요하다. 임의로 운영 DB에 연결하거나 실제 데이터를 삭제하는 방식으로 확인하지 않는다.

`metadata.create_all()`은 기존 테이블을 자동 마이그레이션하지 않는다. 기존 DB 변경은 별도의 Migration/운영 전략이 필요하다.

## 5. 데이터 계약 및 협업

- [Common Event Schema](../docs/specs/common-event-schema.md): 정규화 후 필드와 `raw_ref` 의미
- [Normalization Mapping](../docs/data/normalization.md): 소스별 필드 변환 기준
- [Database Schema](../docs/data/database-schema.md): 테이블·제약·연결 관계
- [Detection Result](../docs/specs/detection-result-schema.md) / [Incident Model](../docs/specs/incident-model.md): 결과 저장 계약
- [API Contract](../docs/specs/api-contract.md): 구현된 읽기 전용 API의 검토 중 계약 초안
- [Detection Module](../detection-correlation/README.md): 탐지 및 초기 관계 후보 생성

### 인계 시 확인할 사항

1. Common Event v0.1.0의 필드·시간대·Event ID가 Detection Rule의 입력 가정과 맞는가?
2. 동일 HTTP 요청의 Nginx/Suricata 기록을 단순 Event ID로 동일시하지 않았는가?
3. Detector가 출력한 `event_ids`를 DB에서 실제 Event로 역추적할 수 있는가?
4. Correlation MVP 내부의 `reason_id`와 Incident Repository의 `correlation_reasons` 계약을 어떻게 매핑할 것인가?
5. Evidence API를 만들 때 `raw_event`·세션·Cookie 등 비공개 정보를 직접 제공하지 않도록 설계했는가?

작업 완료 기준은 코드 존재가 아니라 **테스트 방법·입력 데이터·관측 출력·미검증 영역**을 함께 기록하는 것이다. 관련 진행 기록은 [Development Progress](../docs/progress/README.md)에서 확인한다.

## 추가 설계·검증 문서 (미병합 코드, 2026-11-25)

| 대상 | 문서 | 검증 범위 |
| --- | --- | --- |
| RAW auditd | [입력·정규화 계약](../docs/data/auditd-execution-ingestion.md) | #96 독립 합성 CI; 기존 ingestion CLI에 자동 연결되지 않음 |
| Attack Path 무결성 | [Reason–Event 참조 검증](../docs/technical/2026-11-24/attack-path-reason-event-integrity.md) | #85 같은 Incident 소속 및 Reason Event 부분집합 검사 |
| Full Scenario B | [저장 인계](../docs/correlation/scenario-b-storage-handoff.md), [PG/API 검증](../docs/technical/2026-11-24/scenario-b-postgres-api-roundtrip.md) | #93/#94 합성 ID 충돌 방지·rollback·조회 |
| 초기 Nginx Parser | [초기 Vertical Slice 기록](../docs/history/nginx-parser-first-vertical-slice.md) | #14의 역사적 제안, 현행 실행법 아님 |

### Evidence 접근 통제 — [PR #82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82)

- `GET /api/v1/events/{id}/evidence/metadata`: Event ID, Source Type, 원본 참조 존재·정제 레코드 존재·마스킹 여부만 서버에서 반환한다.
- 기존 전체 Evidence는 서버에 설정된 32자 이상의 `EVIDENCE_READ_TOKEN`을 요구하며, 미설정은 503, 미인증·불일치는 401, 성공 시 `Cache-Control: no-store`. 토큰은 문서·Git·로그·Frontend에 넣지 않는다.
- Backend 임시 Gate와 metadata 응답은 main dfa5688 구현 기준이다. 소민씨의 로컬 검증은 126 passed / 28 skipped이며 전체 통합 CI는 별도다. Frontend의 metadata-only 조회는 [PR #99](https://github.com/psalms5110/2026-fall-semester-capstone/pull/99) 통합 검증 대상이다. 정적 토큰은 사용자별 인증/인가, 감사, HTTPS를 대신하지 않는다. 격리 개발 환경 외에 노출하지 않는다.

[Evidence API 계약](../docs/specs/api-contract.md#evidence-api-접근-경계--main-구현) 및 [릴리스 계획](../docs/history/release-readiness.md) 참조.

## 선택적 auditd CLI 통합 (Draft #100, 2026-11-25)

[PR #100](https://github.com/psalms5110/2026-fall-semester-capstone/pull/100)은 #99의 성공한 통합 head를 기준으로 기존 필수 Nginx/Suricata 옵션을 유지하면서 `--auditd`, `--auditd-source-id`, `--auditd-host` 옵션을 추가한다. 모두 함께 지정하고 세 Source ID는 서로 달라야 한다. 기존 4개 JSONL에 auditd Event 및 Error 2개를 추가한다. 입력 오류(파일 누락 등)나 기존 출력 경로 충돌 시 보고서 발행을 거부한다. 레코드 수준 오류와 지원 범위 외 기록은 별도 집계하며 정상 판정으로 간주하지 않는다. 기존 staging 및 no-overwrite 정책 유지. 실제 Lab RAW와 DB 저장·전체 Correlation 실행은 별도다. [입력 계약](../docs/data/auditd-execution-ingestion.md). 신규 CI 미확인, main 코드 미병합.

## Scenario B 원자적 저장 (Draft #102)

#101 head a427a4e의 [Detection CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044293), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45594044393) 모두 성공. [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102) (`83585d9`)에 검토된 전체 후보의 Event·Detection·Incident·Reason·Attack Path 일괄 저장을 단일 트랜잭션으로 구현했다. 새 CI 조회: [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888): in_progress; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191642): success. 기존 ID 충돌은 전체 rollback, 자동 재사용/덮어쓰기 없음. 기능 미병합 및 실제 Lab/DB 미실행. [저장 계약](../docs/data/scenario-b-atomic-persistence.md). 기존 Repository 공개 save 호출은 유지하며 내부 connection 공유 방식만 추가한다. 실제 운영 DB 쓰기 명령이나 API는 아직 제공하지 않는다. PostgreSQL 9개 테이블에 대한 원자성 및 늦은 PK 충돌 rollback을 disposable CI에서 검증할 예정이다.


### 2026-11-25 — 원자적 저장 회귀 수정

#102 최초 head `83585d9`의 Detection 단위 테스트 427개는 통과했으나 Repository 회귀에서 기존 잘못된 Incident 입력을 DB 연결 전에 거부하는 동작이 깨졌다 ([실패 기록](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191888)). 최초 PG/API job은 성공했으며 새 원자적 저장·rollback 테스트를 포함했다 ([실행](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596191651)). 수정 head `6f65f95`에서는 입력 준비/검증과 connection-bound INSERT를 분리하여 공개 save의 사전 검증을 복구하고 2개 회귀 테스트를 추가했다. 변경 범위 8개 파일 (+382/-128). 수정 head CI: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580): pending; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600): in_progress. 기능 미병합.

## Scenario B Provenance 영속화 (Draft #103)

#102 수정 head 6f65f95의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459542), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459600), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45596459580) 모두 성공. [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103) (`75bab02`)에는 전체 Scenario B의 canonical/storage Reason binding을 10번째 테이블에 저장하는 기능을 추가했다. 새 CI 조회: [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304): success; [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308): in_progress; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886): in_progress. 기존 DB 마이그레이션 미적용·실제 Lab 미검증·기능 미병합. [저장 계약](../docs/data/scenario-b-provenance-persistence.md). 초기 스키마에 Incident/Attack Path와 1:1인 private JSONB binding 테이블을 추가하고 기존 DB용 SQL 확장안을 제공한다. 기존 API/Incident 계약은 변경하지 않는다. 운영 적용은 백업과 Backend 승인·권한 설계 후에만 가능하다.

## Scenario B 검증 기반 재사용 (Draft #104)

#103 수정 head 75bab02의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889886), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889304), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45598889308) 모두 성공. [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104) (`8d8fb7a`)에 기존 Event/Detection의 opt-in 검증 기반 재사용을 추가했다. 기존 데이터의 모든 저장 필드와 Detection membership이 일치할 때만 재사용하고 불일치 시 전체 rollback한다. 신규 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702): success; [Detection Correlation Unit and Contract Tests](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760): success. 실제 DB/실측 및 기능 병합은 미수행. 기존 insert-only 함수는 유지한다. 재사용 모드에서는 Event/Detection 행과 Detection membership을 동일 PostgreSQL 트랜잭션에서 잠그고 비교한다. 기존 Incident/Reason/Path/Binding은 수정하지 않는다. [재사용 계약](../docs/data/scenario-b-verified-record-reuse.md).

## 기존 DB Provenance 마이그레이션 검증 (Draft #105)

#104 head 8d8fb7a의 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211760), [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211702), [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45600211715) 모두 성공. [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105) (`a5e13a1`)에서 기존 9개 테이블에 seed를 저장한 뒤 실제 001 SQL migration을 적용하는 CI fixture를 추가했다. 모든 기존 행 및 9개 API 응답의 전후 동일성, 신규 제약 조건·반복 적용 거부, 기존 저장/재사용 회귀를 검사한다. Chromium은 새 DB 생성 경로 유지. 새 CI 조회: [Ephemeral PostgreSQL to FastAPI Integration](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601722006): in_progress; [Frontend and Backend API Quality Checks](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45601721796): success. 실제 팀 DB 적용 및 기능 병합은 미수행. [상세 검증 계약](../docs/data/scenario-b-migration-validation.md). SQL 적용은 disposable CI에서만 수행하도록 제한한다. 실제 팀 DB 배포는 별도 승인과 백업·복원·권한 검토가 필요하다.
