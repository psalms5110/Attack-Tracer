# Backend/Data Phase 11 - 파이프라인 통합 진행 기록

작성일: 2026-11-24
상태: Backend 독립 검증 완료 / Phase 11 전체 진행 중

## 1. BASE-001 로그 수집 및 정규화 검증

- 입력 파일:
  - `lab/samples/nginx/baseline-001.log`
  - `lab/samples/suricata/baseline-001.jsonl`
- Source ID: `BASE001-NGINX`, `BASE001-SURICATA`
- Nginx 파싱 및 정규화: 성공 9건, 실패 0건
- Suricata 파싱 및 정규화: 성공 9건, 실패 0건
- 정규화된 전체 Event: 18건
- Event ID 중복: 0건
- UTC timestamp 및 raw_ref 추적성 검증 실패: 0건
- raw_ref가 원본 파일 경로 및 줄 번호를 가리키는 것을 확인함.

## 2. PostgreSQL Event 저장 및 재조회 검증

- 대상 데이터베이스: `capstone_test_db`
- `PostgresEventRepository`를 사용하여 Event 18건 저장
- Event ID 기준 18건 재조회
- Event ID, timestamp, raw_ref 일치 확인
- 저장 성공: 18건
- 재조회 일치: 18건
- 불일치: 0건

## 3. Detection, Incident, Attack Path 검증

### Attack Path 단위 테스트

실행 명령:

```powershell
$env:PYTHONPATH = "backend"
python -m pytest backend/tests/test_attack_path_repository.py -q
```

결과: 9개 통과

### PostgreSQL Repository 통합 테스트

DB_PASSWORD를 Python getpass 방식으로 안전하게 입력하여 실행함.

검증 항목:
- Detection 저장 및 Event 참조 재조회
- Incident 저장 및 Event, Detection, Correlation Reason 참조 재조회
- Incident 시작 시각과 종료 시각이 같은 경우 저장 및 재조회
- inferred Edge와 Correlation Reason 참조를 포함한 Attack Path 저장 및 재조회
- 서로 다른 Source의 Event 2건과 Detection 2건을 연결한 Incident 및 inferred Attack Path 추적성 검증

결과: 5개 통과

테스트는 고정된 테스트 ID에 해당하는 데이터만 정리함. 기존 BASE-001 데이터와 분리된 테스트 ID를 사용함.

## 4. 실제 Detection/Correlation 엔진 출력의 PostgreSQL 저장 검증

신규 테스트 파일:

`backend/tests/test_engine_postgres_integration.py`

실행 명령:

```powershell
$env:RUN_POSTGRES_TESTS = "1"
python -m pytest backend/tests/test_engine_postgres_integration.py -v -s
```

결과: 1개 통과

검증 흐름:

1. BASE-001 Nginx 및 Suricata 샘플에 기존 합성 SQLi 이벤트를 추가함.
2. 실제 Nginx 및 Suricata ingestion pipeline을 실행함.
3. Parser 및 Normalizer를 통해 Common Event 생성.
4. DET-002 Detection 엔진 실행.
5. Nginx 및 Suricata Detection 각각 1건 생성 확인.
6. Correlation 엔진에서 후보 1건 생성 확인.
7. `reconstruct_http_candidate()`를 사용하여 Incident 후보 재구성.
8. `select_incident_candidates()`를 통한 후보 검증.
9. Incident가 참조하는 Event 2건과 Detection 2건을 PostgreSQL에 저장.
10. Incident 1건 및 Correlation Reason 참조를 PostgreSQL에 저장.
11. Event, Detection, Incident 및 연결 관계를 재조회하여 일치 여부 검증.

검증 결과:
- Event 저장 및 재조회: 2건
- Detection 저장 및 재조회: 2건
- Incident 저장 및 재조회: 1건
- Correlation Reason 연결: 1건
- 전체 통합 테스트: 1개 통과

해당 테스트는 실제 Scenario B 원본 로그를 사용한 검증이 아니라, BASE-001 샘플에 합성 SQLi 이벤트를 추가한 오프라인 엔진 검증임.

테스트에서 생성한 고유 Source ID와 Event ID를 기준으로 해당 테스트 데이터만 정리하도록 구성함.

## 5. Backend 전체 테스트 검증

### Common Event 정규화 계약 검증

대상 테스트 파일:

`backend/tests/test_normalizers.py`

추가 검증 항목:
- Suricata `flow_id`와 Ingestion에서 부여하는 `event_id`의 독립성
- 동일한 `flow_id`를 공유하는 여러 HTTP Event의 개별 Event ID 유지
- 관측되지 않은 필드의 `null` 처리
- `raw_event` 및 `source_fields` 내부 민감정보 마스킹
- URL 쿼리의 민감정보 마스킹 및 일반 파라미터 보존

결과: 13개 통과

실행 명령:

```powershell
python -m pytest backend/tests/ -q -rs
```

결과:

- Passed: 134
- Skipped: 11
- Failed: 0
- Warnings: 1
- Subtests passed: 28
- 실행 시간: 3.26초

Skipped 11건은 GitHub Actions 전용 임시 PostgreSQL 서비스가 필요한 테스트임.

경고 1건은 Starlette TestClient와 httpx 관련 Deprecation Warning임.

Backend 전체 테스트에서 실패한 테스트는 없음.

## 6. 기존 데이터 보존 및 테스트 데이터 정리 확인

대상 데이터베이스: `capstone_test_db`

통합 테스트 종료 후 읽기 전용 조회 결과:

| 검증 항목 | 결과 |
|---|---:|
| 전체 Event | 18건 |
| BASE-001 Event | 18건 |
| Phase 11 엔진 통합 테스트 Event | 0건 |
| Repository 통합 테스트 Event | 0건 |
| Detection 잔여 데이터 | 0건 |
| Incident 잔여 데이터 | 0건 |

기존 BASE-001 Event 18건이 모두 보존됨.

엔진 통합 테스트에서 생성한 Event, Detection, Incident 데이터는 테스트 종료 후 정리되었음을 확인함.

## 7. Scenario B 및 외부 의존성

- `request-details-attack.csv`는 가공된 요청 요약 CSV이며 Nginx Combined 원본 로그가 아님.
- `auditd-events.log`는 단순화된 샘플이며 실제 auditd 출력 형식인지 확인되지 않음.
- Scenario B 보조 스크립트는 합성 데이터 생성 또는 시뮬레이션 기반 검증을 수행하므로 실제 Backend 수집 파이프라인 검증을 대체하지 않음.
- 실제 Scenario B 원본 로그 수집 및 PostgreSQL 저장은 아직 검증하지 않음.
- WEB-001 원본 로그 및 manifest 확보는 외부 의존성으로 남아 있음.
- Frontend 상세 화면, Attack Path, Evidence 연동은 아직 완료되지 않음.

## 8. 확인된 제한 사항

- 현재 ingestion CLI는 Nginx와 Suricata 입력을 모두 요구함.
- Common Event 파이프라인에 auditd Parser는 구현되어 있지 않음.
- 실제 엔진 출력의 PostgreSQL 저장 검증은 BASE-001 샘플에 합성 SQLi 이벤트를 추가한 테스트 환경에서 수행함.
- 실제 Scenario B 및 WEB-001 원본 로그를 통한 Detection/Incident 생성과 PostgreSQL 저장은 아직 검증하지 않음.
- Evidence 접근 인증 및 권한 검증은 별도 보안 과제로 남아 있음.
- 실제 Scenario B / WEB-001 데이터와 API-to-Frontend 연동 검증 전까지 Phase 11 전체를 완료로 처리하지 않음.

## 9. 검증 산출물 관리와 Scenario B 데이터 출처 및 검증 범위 확인

- `backend/phase11-validation-output/`은 검증 산출물 디렉터리임.
- 해당 디렉터리를 `.gitignore`에 추가함.
- 생성된 JSONL 파일은 Git에 커밋하지 않음.

Scenario B 관련 파일을 조사하여 데이터 출처와 실제 로그 여부를 확인함.

### 9.1 정상 트래픽 데이터

- `request-details.csv`는 `parse_logs.py` 실행 시 BASE-001 Nginx 샘플을 파싱하여 생성됨.
- `noise_generator.py`는 동일한 `request-details.csv` 경로에 60건의 가상 요청 기록을 생성하도록 구현되어 있음.
- 두 스크립트가 동일한 출력 파일을 사용하며, `noise_generator.py`에는 실제 HTTP 요청 전송 코드가 없음.
- 따라서 현재 CSV의 생성 경로는 실행 이력 없이는 확정할 수 없으며, 60건 생성 결과를 실제 서버 관측 로그로 간주할 수 없음.

### 9.2 공격 데이터

- `attack_noise_generator.py`는 사전에 정의한 정상·SQL Injection·Command Injection 패턴을 이용해 50건의 요청 기록을 생성함.
- 실제 HTTP 요청 전송이나 서버 응답 수집은 수행하지 않음.
- `ground-truth-attack.csv`의 `malicious` 라벨은 생성된 공격 패턴에 대한 자체 분류이며, 공격 성공을 입증하는 독립적인 검증 결과가 아님.

### 9.3 Host Telemetry 및 Ground Truth

- `auditd-events.log`는 간이 CSV 형식으로 확인되었으며, 실제 Linux auditd 원본 로그 형식은 확인되지 않음.
- `ground-truth.csv`와 `ground-truth-attack.csv`는 각각 자동 생성 실험 및 공격 패턴 시뮬레이션을 설명하는 정답표임.
- 실제 공격 관측 결과와 독립적으로 대조된 Ground Truth는 확인되지 않음.

### 9.4 검증 범위 및 제한사항

- BASE-001은 실제 DVWA 실험에서 수집한 Nginx 및 Suricata 로그를 익명화·축약한 데이터셋으로 확인함.
- Scenario B의 기존 자료는 BASE-001 재가공 데이터와 코드 기반 시뮬레이션 데이터가 혼재함.
- 실제 Scenario B / WEB-001 공격 실험의 Nginx·Suricata·auditd 원본 로그는 현재 저장소에서 확인되지 않음.
- 따라서 해당 자료는 파서·정규화·탐지 로직의 시뮬레이션 테스트에는 활용할 수 있으나, 실제 공격 탐지 성능이나 공격 성공 여부를 검증하는 근거로 사용하지 않음.

## 10. 진행 상태 및 완료 평가

BASE-001 로그의 Backend 수집·파싱·정규화, PostgreSQL Event 저장·재조회, Detection/Incident/Attack Path Repository 통합 테스트를 완료함.

추가로 실제 Detection/Correlation 엔진을 통해 생성한 Event, Detection, Incident 후보를 PostgreSQL에 저장하고 재조회하는 통합 테스트를 완료함.

Backend 전체 테스트 134개 통과, 11개 건너뜀, 실패 0건을 확인함.

추가로 Common Event 정규화 계약에 대한 13개 테스트를 통과하여 Suricata Event ID와 Flow ID의 구분, 복수 HTTP Event 처리, 미관측 필드 및 민감정보 정제 동작을 검증함.

테스트 전용 데이터 정리 및 기존 BASE-001 Event 18건의 보존도 확인함.

따라서 Backend 독립 검증은 완료 수준에 도달함.

다만 실제 Scenario B / WEB-001 원본 로그 기반 파이프라인 검증과 Frontend 연동이 남아 있으므로 Phase 11 전체 상태는 진행 중으로 유지함.