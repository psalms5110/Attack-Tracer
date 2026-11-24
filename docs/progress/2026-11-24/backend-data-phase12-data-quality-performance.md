# Backend/Data Phase 12 - 데이터 품질 및 성능 검증

작성일: 2026-11-24
상태: Backend/Data 독립 검증 완료

## 1. General Information

| Field | Value |
|---|---|
| Date | 2026-11-24 |
| Author | Backend / Data |
| Work Area | Backend / Data |
| Task | Phase 12 - Data Quality & Performance |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | N/A |

## 2. Objective

프로젝트 규모의 테스트 데이터에서 Backend 데이터 처리의 안정성과 성능을 확인한다.

주요 검증 항목은 다음과 같다.

- Parser 성공 및 실패 건수와 오류율
- Common Event Schema 위반 여부
- Event ID 중복 여부
- Ingestion 및 Detection/Correlation 처리 성능
- PostgreSQL Event 저장 성공 및 실패 건수
- Backend 전체 테스트 회귀 여부

## 3. Work Performed

### 3.1 BASE-001 데이터 품질 검증

입력 데이터:

- `lab/samples/nginx/baseline-001.log`
- `lab/samples/suricata/baseline-001.jsonl`

검증 결과:

| 항목 | Nginx | Suricata | 합계 |
|---|---:|---:|---:|
| 입력 레코드 | 9 | 9 | 18 |
| 파싱 성공 | 9 | 9 | 18 |
| 파싱 실패 | 0 | 0 | 0 |
| Schema 위반 | 0 | 0 | 0 |
| 중복 Event ID | 0 | 0 | 0 |

통합 Event ID 중복 검사 결과:

- 전체 Event: 18건
- 고유 Event ID: 18건
- Source 간 중복 ID: 0건

### 3.2 Ingestion 성능 측정

측정 조건:

- 반복 횟수: 200회
- 반복당 처리 Event: 18건
- 총 처리 Event: 3,600건
- 측정 범위: 파일 읽기, Parser, Normalizer
- PostgreSQL 저장 및 Detection/Correlation 제외

측정 결과:

| 항목 | 결과 |
|---|---:|
| 총 측정 시간 | 2.884158초 |
| 평균 반복 시간 | 14.421ms |
| 중앙값 | 11.621ms |
| P95 | 27.726ms |
| 평균 처리량 | 1,248.20 events/sec |

### 3.3 Ingestion → Incident 처리 성능 측정

측정 입력:

- BASE-001 Nginx 및 Suricata 정상 샘플
- 합성 Nginx SQLi 형태 레코드 1건
- 합성 Suricata HTTP 레코드 1건

주의: SQLi 형태의 두 레코드는 실제 공격 로그가 아니라 테스트 목적으로 생성한 합성 데이터다.

측정 조건:

- 반복 횟수: 200회
- 반복당 Event: 20건
- Detection: 2건
- Correlation Candidate: 1건
- 선택된 Incident: 1건
- 측정 범위: 파일 읽기, Ingestion, Detection, Correlation, Incident 재구성
- PostgreSQL 및 FastAPI/Frontend 제외

측정 결과:

| 항목 | 결과 |
|---|---:|
| 총 처리 Event | 4,000건 |
| 평균 처리 시간 | 16.676ms |
| 중앙값 | 13.238ms |
| P95 | 29.652ms |
| 평균 처리량 | 1,199.30 events/sec |

### 3.4 PostgreSQL 쓰기 성능 측정

측정 환경:

- Database: `capstone_test_db`
- 실행 방식: `PostgresEventRepository.save()` 순차 실행
- Batch: 10회
- Batch당 Event: 18건
- 총 쓰기 건수: 180건

측정 결과:

| 항목 | 결과 |
|---|---:|
| 쓰기 성공 | 180건 |
| 쓰기 실패 | 0건 |
| 총 쓰기 시간 | 0.293173초 |
| 평균 Batch 시간 | 29.317ms |
| P95 Batch 시간 | 35.942ms |
| 평균 쓰기 처리량 | 613.97 events/sec |

측정용 데이터는 실행 후 정리했다.

측정 결과는 순차적인 단건 저장 방식 기준이며, Bulk Insert 및 동시 쓰기 성능을 의미하지 않는다.

### 3.5 Backend 전체 회귀 테스트

실행 명령:

```powershell
python -m pytest backend/tests/ -q -rs
```

결과:

- Passed: 131
- Skipped: 11
- Failed: 0
- Warnings: 1
- Subtests passed: 28
- 실행 시간: 3.39초

Skipped 11건은 GitHub Actions 전용 임시 PostgreSQL 서비스가 필요한 테스트다.

경고 1건은 Starlette TestClient와 httpx 관련 Deprecation Warning이다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
|---|---|---|
| Nginx Parser | BASE-001 9건 처리 | Passed |
| Suricata Parser | BASE-001 9건 처리 | Passed |
| Parser 오류율 | 실패 0 / 입력 18건 | 0.00% |
| Common Event Schema | 18건 Schema 검증 | 위반 0건 |
| Event ID 중복 | 통합 ID 검사 | 중복 0건 |
| Ingestion 성능 | 200회 반복 측정 | 1,248.20 events/sec |
| Ingestion→Incident 성능 | 200회 반복 측정 | 1,199.30 events/sec |
| PostgreSQL 쓰기 | 180건 순차 저장 | 성공 180 / 실패 0 |
| Backend 회귀 테스트 | 전체 테스트 실행 | 131 passed / 11 skipped |

## 5. Deliverables

- BASE-001 데이터 품질 측정 결과
- Ingestion 성능 측정 결과
- Ingestion→Incident 성능 측정 결과
- PostgreSQL 쓰기 성능 측정 결과
- Backend 전체 회귀 테스트 결과

## 6. Issues & Limitations

- 측정 데이터는 BASE-001과 테스트용 합성 SQLi 레코드로 구성했다.
- 실제 Scenario B 원본 로그 전체를 대상으로 한 성능 측정은 수행하지 않았다.
- PostgreSQL 성능은 순차적인 `repository.save()` 기준이며 Bulk Insert 및 동시성 측정은 수행하지 않았다.
- Ingestion 및 Incident 처리 성능은 PostgreSQL, FastAPI, Frontend를 포함하지 않는다.
- 테스트 환경의 측정값이므로 실제 운영 환경의 성능을 보장하지 않는다.
- Backend 테스트 중 GitHub Actions 전용 PostgreSQL 테스트 11건은 로컬에서 실행하지 않았다.
- Starlette/httpx Deprecation Warning 1건이 확인됐다.

## 7. Next Steps & Dependencies

- Phase 12 측정 결과를 기준으로 Backend/Data 독립 검증을 마무리한다.
- 실제 Scenario B 원본 로그 및 WEB-001 원본 증거를 이용한 추가 검증은 원본 데이터 확보 이후 수행한다.
- Frontend 실데이터 연동 및 전체 시스템 통합 검증은 Phase 10~11의 외부 의존 작업 완료 이후 진행한다.