# Development Log — 2026-11-17 WEB-001 Detection–Incident PostgreSQL 및 FastAPI 통합 검증

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-17 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation · Shared Backend Integration |
| Task | 검증된 WEB-001 Common Event 기반 Detection·Incident Candidate 재생성, 임시 PostgreSQL 적재·재조회, FastAPI 및 Timeline 참조 검증 |
| Status | Completed (WEB-001 HTTP 단일 요청 관측 후보의 실측 저장·조회·API 경로에 한함) |
| Related Issue | N/A |
| Related PR / Commit | N/A (이번 문서 PR에서 추가) |
| Prerequisite | [2026-11-16 WEB-001 원본 참조 문제 복구](../2026-11-16/shared-web001-evidence-provenance-recovery.md) |

## 2. Objective

2026-11-16 검증에서 WEB-001 원본 Archive·Manifest·정제본·Common Event 6건과 PostgreSQL Evidence API의 `raw_ref` 연결이 모두 일치함을 확인했다. 당시 결과는 Event 단위 저장·조회에 한정되었고, Detection Result와 Incident Candidate를 실제 DB에 저장한 뒤 API에서 다시 조회하는 경로는 아직 검증하지 않았다.

이번 작업의 목표는 기존 Detection / Correlation의 실측 출력이 Backend의 저장·조회 계약을 충족하는지 확인하고, HTTP 단일 요청의 교차 소스 관측 후보를 실제 데이터베이스 및 API에서 동일하게 추적할 수 있는지 검증하는 것이다.

완료 조건은 다음과 같다.

1. 기존 비공개 WEB-001 데이터로 Event 6건·Detection 2건·Correlation 후보 1건을 읽어, `reconstruct_http_candidates()`가 Incident Candidate 정확히 1건을 생성하는지 재검증한다.
2. CyberTrend에 영향을 주지 않는 전용 임시 PostgreSQL에 Event 6건이 이미 저장되어 있는지 확인하고, Detection·Incident 데이터가 없는 상태에서 결과를 적재한다.
3. 기존 Backend Repository를 변경하지 않고 Detection·Incident를 저장하고 참조 ID를 재조회한다.
4. 로컬 FastAPI의 Detection·Incident·Timeline 엔드포인트에서 참조 일치 여부를 확인한다.

## 3. Work Performed

### 3.1 기존 WEB-001 검증 결과 재생성

Kali의 Git 저장소 외부 개인 경로 `$HOME/capstone-private/web001/detection-results/`에 보관된 다음 JSONL을 사용했다.

| Private input | Records | Role |
| --- | ---: | --- |
| `events-nginx.jsonl` | 3 | Nginx Common Event |
| `events-suricata.jsonl` | 3 | Suricata Common Event |
| `detections-nginx.jsonl` | 1 | Nginx DET-002 결과 |
| `detections-suricata.jsonl` | 1 | Suricata DET-002 결과 |
| `correlation-candidates.jsonl` | 1 | 동일 HTTP 요청의 복수 관측 후보 (`inferred`) |

기존 `detection_engine.incident.reconstruct_http_candidates()`를 사용해 출력 JSONL에서 Incident 후보 1건을 재구성했다. `status=candidate`, 연관 Event 2건, Detection 2건을 확인했으며, 원래 후보의 단일 요청 교차 관측 관계를 임의로 다단계 공격으로 확대하지 않았다.

실제 실행 요약:

```text
Events: 6
Detections: 2
Correlation Candidates: 1
Incident Candidates: 1
Incident References: PASS
Overall: PASS
```

사용한 핵심 호출:

```python
from detection_engine.incident import reconstruct_http_candidates

incidents = reconstruct_http_candidates(
    candidates,
    events=events,
    detections=detections,
)
assert len(incidents) == 1
assert incidents[0]["status"] == "candidate"
assert len(incidents[0]["event_ids"]) == 2
assert len(incidents[0]["detection_ids"]) == 2
```

여기서 `events`·`detections`·`candidates`는 위 비공개 JSONL을 파싱해 만든 목록이다. 코드 블록은 호출·검사의 핵심 발췌이며 독립 실행 스크립트 전체를 의미하지 않는다.

### 3.2 테스트 DB 상태·대상 확인

기존 CyberTrend 프로젝트가 Docker PostgreSQL을 이용하고 있으므로 별도 테스트 인스턴스를 유지했다.

| Scope | Container | Local-only port | Observation |
| --- | --- | --- | --- |
| Capstone WEB-001 | `capstone-web001-pg-test` | `127.0.0.1:55433` | `running \| healthy` |
| CyberTrend | `cybertrend-local-staging-postgres-1` | `127.0.0.1:55432` | `running \| healthy` |

캡스톤 인스턴스는 PostgreSQL 16 기반 임시 `tmpfs` 저장소를 사용한다. 기존 CyberTrend 컨테이너·볼륨·포트, Kali의 PostgreSQL 18 기본 클러스터는 변경하지 않았다.

DB 환경변수를 로컬 비공개 `test-db.env`에서 읽어 지정한 뒤, `current_database()=web001_test`, `current_user=web001_test` 및 `127.0.0.1:55433` 연결 대상을 확인했다. 저장된 Event ID 집합이 실제 WEB-001 여섯 건과 정확히 일치하는지 검사했으며, 각 Event의 `raw_ref`·`source_type`를 Repository 재조회 결과와 대조했다. 결과 테이블에 기존 데이터가 있으면 실행을 중단하도록 했고, 대상 테이블만 생성했다.

### 3.3 기존 Repository로 Detection·Incident 적재

DB 스키마나 Repository 구현 코드를 수정하지 않고 아래 기존 클래스를 사용했다.

- [`PostgresDetectionRepository`](../../../backend/app/repositories/result_repository.py): Detection 결과와 `detection_events` 관계 저장, ID 조회.
- [`PostgresIncidentRepository`](../../../backend/app/repositories/result_repository.py): Incident와 `incident_events`·`incident_detections`·`correlation_reasons`·`correlation_reason_events` 관계 저장, ID 조회.
- [`PostgresEventRepository`](../../../backend/app/repositories/postgres.py): 이미 적재된 Event 6건의 존재·참조 검증.

실제 처리의 핵심은 다음과 같다.

```python
for detection in detections:
    detection_repo.save(detection)

incident_repo.save(incident)

for detection in detections:
    stored = detection_repo.get_by_id(detection["detection_id"])
    assert stored is not None
    assert set(stored["event_ids"]) == set(detection["event_ids"])

stored_incident = incident_repo.get_by_id(incident["incident_id"])
assert stored_incident is not None
assert stored_incident["status"] == "candidate"
assert set(stored_incident["event_ids"]) == set(incident["event_ids"])
assert set(stored_incident["detection_ids"]) == {
    d["detection_id"] for d in detections
}
assert len(stored_incident["correlation_reasons"]) == 1
```

실제 적재 전에는 Event·Detection ID 중복, Detection의 Event 참조, Incident의 Event·Detection 집합 및 기존 Repository 모델 유효성도 확인했다. 저장은 기존 `save()` 메서드 단위의 개별 트랜잭션으로 수행되므로 전체 Detection+Incident를 하나의 원자적 트랜잭션으로 묶는 신규 로직을 구현했다고 해석하지 않는다.

실행 요약:

```text
Input Validation: PASS
Database Target: PASS
Existing Events: PASS (6/6)
Result Tables: READY
Detection Insert/Readback: PASS (2/2)
Incident Insert/Readback: PASS (1/1)
Overall: POSTGRES_RESULTS_VERIFIED
```

Correlation의 원본 후보 JSONL 1건을 별도 테이블에 그대로 보존한 것이 아니다. 이번에는 Incident의 `correlation_reasons` 1건을 기존 Backend 모델에 따라 영속화하고 재조회했다.

### 3.4 로컬 FastAPI 재기동 및 HTTP 조회

최초 로컬 연결 확인에서 `127.0.0.1:8000`에 실행 중인 서버가 없어 다음 오류가 출력됐다.

```text
curl: (7) Failed to connect to 127.0.0.1:8000
```

Uvicorn을 캡스톤 임시 PostgreSQL 연결 설정으로 로컬 인터페이스에서 재실행한 뒤 동일 경로로 확인한 결과 `FastAPI: READY`가 출력됐다. 최초 연결 오류만으로 Repository·DB 데이터 손상이라고 단정하지 않았으며, DB를 재초기화하지 않았다.

검증 대상은 기존 읽기 전용 API였다.

| Endpoint | Checked values | Passed |
| --- | --- | --- |
| `GET /api/v1/detections/{detection_id}` | Detection ID, 연관 Event ID 집합, `rule_id`, `assessment` | 2/2 |
| `GET /api/v1/incidents/{incident_id}` | Incident ID, `status=candidate`, Event·Detection ID 집합 | 1/1 |
| Incident 응답의 `correlation_reasons` | 원본 후보에서 생성된 Reason ID 집합 | 1/1 |
| `GET /api/v1/incidents/{incident_id}/timeline` | Incident ID 및 Timeline Item의 Event ID 집합 | 2/2 |

검증 스크립트는 `urllib.request.urlopen()`을 이용해 로컬 API를 조회했으며 모든 응답에서 HTTP 200과 지정된 계약 필드의 일치를 검사했다. Timeline은 Incident에 저장된 두 Event를 읽어 반환하므로, 이 통과는 시간순 Event 조회의 참조 일치 검증이지 별도 Attack Path의 생성·정확성 평가가 아니다.

사용자가 확인한 실제 출력:

```text
Detection API: PASS (2/2)
Incident API: PASS (1/1)
Correlation Reason: PASS (1/1)
Timeline API: PASS (2/2)
Overall: WEB001_API_INTEGRATION_VERIFIED
```

## 4. Verification & Results

| Check | Evidence / Method | Result |
| --- | --- | --- |
| WEB-001 입력 재사용 | 비공개 JSONL의 Event·Detection·Correlation 후보 건수 검사 | Passed: 6 / 2 / 1 |
| Incident Candidate 재구성 | 기존 `reconstruct_http_candidates()`와 Event·Detection 참조 검사 | Passed: 1/1 |
| 기존 타 프로젝트 격리 | Capstone 및 CyberTrend Docker 상태 조회 | Passed: 양쪽 `running \| healthy` |
| PostgreSQL 연결 대상 | 로컬 55433·`web001_test` DB/사용자·Event ID 집합 | Passed |
| Detection DB 저장·재조회 | 기존 Repository를 이용한 2건 저장·ID 비교 | Passed: 2/2 |
| Incident DB 저장·재조회 | 후보 1건 및 Event·Detection·Reason 관계 | Passed: 1/1 |
| Detection HTTP API | GET 및 ID/Rule/Assessment/연관 Event 비교 | Passed: 2/2 |
| Incident HTTP API | GET 및 후보 상태·참조 ID 집합 비교 | Passed: 1/1 |
| Correlation Reason HTTP 참조 | Incident API 응답의 Reason ID 집합 비교 | Passed: 1/1 |
| Timeline HTTP API | GET 및 두 연관 Event ID 비교 | Passed: 2/2 |
| 실제 Attack Path 및 전체 Scenario B | 본 작업 범위 아님 | Not Tested |
| React UI를 통한 실제 WEB-001 Incident 시각화 | 본 작업 범위 아님 | Not Tested |

상기 검증 결과는 사용자가 Kali 로컬 터미널에서 직접 실행하여 전달한 출력에 근거한다. GitHub Actions에서 실제 WEB-001 비공개 자료로 수행한 CI 결과라고 주장하지 않는다.

## 5. Deliverables

- 사용한 기존 Detection·Incident 모듈: [Incident Candidate 생성](../../../detection-correlation/detection_engine/incident.py), [DET-002 교차 소스 후보](../../../detection-correlation/detection_engine/correlation.py).
- 사용한 기존 Backend: [Result Repository](../../../backend/app/repositories/result_repository.py), [PostgreSQL 모델](../../../backend/app/repositories/postgres.py), [FastAPI Router](../../../backend/app/api/routes.py).
- 실측 결과: 사용자 Kali 콘솔의 `POSTGRES_RESULTS_VERIFIED` 및 `WEB001_API_INTEGRATION_VERIFIED` 출력.
- 본 기록: `docs/progress/2026-11-17/detection-correlation-web001-result-api-integration.md`.
- 입력 데이터·로컬 DB 접속 정보·검증된 Event 및 Incident 원문은 Git 저장소에 게시하지 않는다.

## 6. Issues & Limitations

- 초기 FastAPI `curl` 검사는 연결 실패했으나, 로컬 Uvicorn 재기동 후 OpenAPI 연결 및 결과 조회가 정상화됐다. 기존 PostgreSQL 컨테이너를 재시작하거나 테이블을 초기화하지 않았다.
- 이번 Incident는 Nginx·Suricata가 동일 HTTP 요청을 관측했을 가능성을 보수적으로 묶은 `candidate`다. 독립된 공격 2회, 공격 성공, 실제 인과관계 또는 침해 확정이 아니다.
- Correlation 후보의 상세 `evidence_kind` 등 구조적 Provenance를 새 DB 테이블에 영속화한 것은 아니며, 현재 Incident `correlation_reasons` 계약으로 확인할 수 있는 참조를 검증했다.
- 세부 값 비교는 요청 스크립트에 포함된 ID 집합, `rule_id`, `assessment`, 상태 및 Reason 참조에 한정된다. API 응답 모든 필드의 동등성, 권한 제어, 운영 환경 지속성, 실제 브라우저 UI 출력은 검증하지 않았다.
- 임시 PostgreSQL은 `tmpfs` 기반이어서 컨테이너 중지 또는 재생성 시 저장 데이터가 유지되지 않을 수 있다. 다른 프로젝트의 Docker 데이터는 삭제·수정하지 않았다.
- 실제 원본 Archive까지의 참조 추적 범위는 전일 [원본 복구 기록](../2026-11-16/shared-web001-evidence-provenance-recovery.md)의 검증 범위를 상속하되, 당시 전체 Archive 보관 이력의 소급 증명까지 확장하지 않는다.

## 7. Next Steps & Dependencies

1. 검증된 WEB-001 Event–Detection–Incident의 DB 결과 계약을 Backend 담당자와 공유하고, 저장·조회 항목 및 재시도/중복 처리 정책을 협의한다.
2. 필요 시 실제 Detection·Incident 전용 DB/API 회귀 테스트를 합성 데이터 기반 CI에 추가한다. 이번 수동 실측 검증을 자동 CI 검증과 구분한다.
3. Frontend에서 실제 Incident Candidate·Detection·Timeline 조회 화면을 로컬 테스트 DB에 연결해 E2E 검증한다.
4. Recon → Web → Host → Outbound 전체 Scenario B는 별도의 승인된 단일 Run 증거·Ground Truth를 확보한 뒤 검증한다. 독립 실험인 RECON-001과 WEB-001은 근거 없이 하나의 사건으로 병합하지 않는다.

## 8. References

- [전일 WEB-001 원본 증거 추적 복구](../2026-11-16/shared-web001-evidence-provenance-recovery.md)
- [WEB-001 실제 DET-002 및 Correlation 초기 검증](../2026-11-04/detection-correlation-det002-web001-validation.md)
- [HTTP Incident 후보 설계](../../correlation/incident-reconstruction.md)
- [Incident v0.1.0 모델](../../specs/incident-model.md)
- [Backend Result Repository](../../../backend/app/repositories/result_repository.py)
- [Backend Read-only API](../../../backend/app/api/routes.py)
- [Development Progress Index](../README.md)
