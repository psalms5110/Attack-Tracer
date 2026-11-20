# Backend/Data Phase 11 - 파이프라인 통합 진행 기록

작성일: 2026-11-20  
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

### PostgreSQL 통합 테스트

DB_PASSWORD를 Python getpass로 안전하게 입력하여 실행함.

결과: 4개 통과

검증 항목:
- Detection 저장 및 Event 참조 재조회
- Incident 저장 및 Event, Detection, Correlation Reason 참조 재조회
- Incident 시작 시각과 종료 시각이 같은 경우 저장 및 재조회
- inferred Edge와 Correlation Reason 참조를 포함한 Attack Path 저장 및 재조회

테스트는 고정된 테스트 ID에 해당하는 데이터만 정리함. 실행 전 해당 ID가 존재하지 않음을 읽기 전용 조회로 확인함.

## 4. 기존 데이터 보존 확인

통합 테스트 종료 후 확인 결과:

- events 테이블 전체 행 수: 18건
- BASE001-NGINX 및 BASE001-SURICATA Event: 18건

기존 BASE-001 Event 18건이 모두 보존됨.

## 5. Scenario B 및 외부 의존성

- `request-details-attack.csv`는 가공된 요청 요약 CSV이며 Nginx Combined 원본 로그가 아님.
- `auditd-events.log`는 단순화된 샘플이며 실제 auditd 출력 형식인지 확인되지 않음.
- Scenario B 보조 스크립트는 합성 데이터 생성 또는 시뮬레이션 기반 검증을 수행하므로 실제 Backend 수집 파이프라인 검증을 대체하지 않음.
- 실제 Scenario B 원본 로그 수집 및 PostgreSQL 저장은 아직 검증하지 않음.
- WEB-001 원본 로그 및 manifest 확보는 외부 의존성으로 남아 있음.
- Frontend 상세 화면, Attack Path, Evidence 연동은 아직 완료되지 않음.

## 6. 확인된 제한 사항

- 현재 ingestion CLI는 Nginx와 Suricata 입력을 모두 요구함.
- Common Event 파이프라인에 auditd Parser는 구현되어 있지 않음.
- Detection/Incident/Attack Path PostgreSQL 통합 테스트는 고정된 테스트 데이터를 사용함.
- 오프라인 Detection/Correlation 과정에서 생성된 실제 DET-002 결과와 Incident 후보의 PostgreSQL 저장은 아직 검증하지 않음.
- Evidence 접근 인증 및 권한 검증은 별도 보안 과제로 남아 있음.
- 실제 Scenario B / WEB-001 데이터와 API-to-Frontend 연동 검증 전까지 Phase 11 전체를 완료로 처리하지 않음.

## 7. 검증 산출물 관리

- `backend/phase11-validation-output/`은 검증 산출물 디렉터리임.
- 해당 디렉터리를 `.gitignore`에 추가함.
- 생성된 JSONL 파일은 Git에 커밋하지 않음.

## 8. 진행 상태 및 완료 평가

BASE-001 로그의 Backend 수집·파싱·정규화, PostgreSQL Event 저장·재조회, 기존 Detection/Incident/Attack Path Repository 통합 테스트의 독립 검증을 완료함.

실제 Scenario B / WEB-001 원본 로그 기반 파이프라인 검증과 Frontend 연동이 남아 있으므로 Phase 11 전체 상태는 진행 중으로 유지함.