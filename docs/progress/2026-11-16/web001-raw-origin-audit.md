# Development Log — WEB-001 원본 로그 추적성 및 무결성 검증

| Field | Value |
| --- | --- |
| Date | 2026-11-16 (KST) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation · Evidence Provenance |
| Status | Completed (실측 원본–Common Event–PostgreSQL–Evidence API 참조 일치 검증; 원본 Archive 직접 조회·전체 Incident 통합 제외) |
| Related PR | [#59 — Source Audit](https://github.com/psalms5110/2026-fall-semester-capstone/pull/59), [#61 — Evidence Chain](https://github.com/psalms5110/2026-fall-semester-capstone/pull/61) |
| Technical Report | [WEB-001 원본 로그 추적성 분석 및 검증 절차](../../evidence/WEB-001-source-recovery.md) |

## 1. 문제 정의

WEB-001 SQL Injection 시험의 실제 Event는 2026-10-24 UTC에 관측됐다. 2026-11-04에는 보관 중인 Nginx·Suricata 로그에서 각각 세 건을 추출해 Common Event 정규화, DET-002 탐지 및 Cross-source Correlation을 검증했다.

2026-11-12 추적성 검사에서는 `eve.json.2.gz`라는 회전 압축 파일명으로 다시 조회한 레코드의 시각이 2026-10-31에 해당했다. 이 결과만으로 11월 4일에 사용한 원본과 11월 12일의 파일이 같은 바이트인지 검증할 수 없었다.

로그 로테이션으로 파일명에 대응하는 내용이 달라졌을 가능성은 있지만 당시 Archive의 불변 식별자와 보관 이력을 확인하지 못했기 때문에 원인으로 확정하지 않았다. 실험일·추출일·재검증일이 서로 다른 것은 정상적인 데이터 처리 흐름이며, 실제 문제는 원본 파일의 동일성을 추적할 정보가 부족하다는 점이다.

## 2. 기존 구현 분석

`backend/app/ingestion/pipeline.py`의 파일 Ingestion 경로에서 두 종류의 위치 식별이 사용된다.

```python
identity_locator = f"line:{line_number}"
record_locator = _build_record_locator(log_path, line_number)
```

`identity_locator`는 `source_id`와 함께 Event ID 생성에 사용된다. `record_locator`는 `raw_ref`에 저장되며, 저장소 외부의 입력 파일은 파일명과 입력 행 번호를 이용해 `basename#L번호` 형태로 표현된다.

원본 압축 Archive에서 HTTP Event만 선별해 정제 파일로 옮기면, 정제 파일의 행 번호는 원본 Archive의 행 번호와 달라질 수 있다. 따라서 `raw_ref`만으로 원본 Archive의 특정 레코드를 영구 식별할 수 없다는 추적성 한계를 확인했다.

이는 현재 API의 응답 처리 또는 PostgreSQL 저장 기능이 실패했다는 의미는 아니다. PR #58의 통합 테스트는 합성 자료 기반 API 기능 검증이며, WEB-001 실측 원본의 보존·진위를 검증한 결과와 구분한다.

## 3. 구현 결과

| 파일 | 구현 내용 |
| --- | --- |
| `docs/evidence/tools/verify_web001_source.py` | Suricata JSONL/압축 Archive의 읽기 전용 스캔, HTTP 요청 후보 선별, 압축 파일 SHA-256·원본 레코드 SHA-256·행 번호·UTC 검사 |
| `docs/evidence/tests/test_verify_web001_source.py` | 가공된 Archive와 CSV Sidecar를 사용하는 7개 단위 테스트 |
| `docs/evidence/WEB-001-source-recovery.md` | 원본 식별 체계, Manifest·Sidecar 데이터 구조, 재현 명령, 검증 단계 및 판정 기준 |
| `.github/workflows/web001-source-audit.yml` | GitHub Actions Python 3.11 환경의 독립 합성 회귀 검사 |

기존 Backend API, Ingestion 처리, DB 스키마 및 저장 데이터는 변경하지 않았다. 새로운 검증 도구 역시 원본 파일이나 기존 Manifest를 자동 수정하지 않는다.

### 주요 식별 자료

```csv
archive_sha256,raw_line_number,raw_record_sha256,event_timestamp_utc,source_type,sanitized_record_locator
```

Archive SHA-256은 파일명 변경과 관계없이 제출된 압축 파일의 바이트를 비교한다. `raw_line_number`와 `raw_record_sha256`은 그 파일의 특정 JSONL 레코드를 식별한다. `sanitized_record_locator`는 정제 입력 파일의 별도 참조로, 원본과 정제본 사이의 대응 관계가 검증됐다는 의미를 자동으로 보장하지 않는다.

## 4. 검증 방법과 결과

### 실행 명령

```bash
python3 -m compileall -q docs/evidence/tools docs/evidence/tests
python3 -m unittest discover \
  -s docs/evidence/tests -p 'test_*.py' -v
```

GitHub Actions의 [WEB-001 감사 CI](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/43826704361)에서 합성 테스트 7개가 통과했고, GitGuardian 검사도 성공했다.

### 검증된 사례

| 테스트 조건 | 확인 결과 |
| --- | --- |
| 2026-10-24 UTC의 HTTP 요청 3종을 포함한 가공 Archive | 요청 종류·시간·원본 행 번호 식별 |
| 제출한 Archive/Record Hash와 Sidecar 값의 일치 | 불변 바이트 식별 검사 통과 |
| 동일 파일명에 2026-10-31 Event를 저장 | 기존 원본과 동일한 파일로 판단하지 않음 |
| 날짜가 같지만 레코드 내용이 달라짐 | 변경된 바이트 감지 |
| Sidecar의 원본 행 번호를 잘못 지정 | 매핑 불일치 탐지 |
| 레거시 Manifest에 파일 Hash가 없음 | 컬럼·행 수만 확인하고 원본 검증으로 승격하지 않음 |
| CLI의 Sidecar 없는 실행 | 후보를 반환하되 출처 검증 미완료로 명시 |

자동 테스트의 입력은 임시 디렉터리에 생성된 가공 자료이며 실제 2026-10-24 WEB-001 Archive를 사용하지 않았다.

## 5. 검증 범위 및 남은 불확실성

| 항목 | 상태 |
| --- | --- |
| 파일명 재사용 및 원본 바이트 변경을 식별하는 검사 로직 | 검증 완료 (합성 테스트) |
| 2026-10-24 Suricata 원본 Archive의 보존본과 SHA-256 | 미확인 |
| `web001-manifest.csv`의 실제 컬럼과 최초 원본 Locator 대응 | 미확인 |
| 원본 레코드 세 건과 `web001-suricata.jsonl`의 일대일 매핑 | 미검증 |
| 정제 Event → `raw_ref` → Evidence API → 보존 원본의 실측 연결 | 미검증 |

후속 검증은 보존된 Archive의 식별, 원본 HTTP 세 건의 행·UTC·해시 대조, 기존 Manifest와 정제본의 관계 확인, 실제 Evidence API 참조의 일관성 평가 순서로 진행된다. 자료가 소실되었거나 연결을 입증할 수 없는 경우에는 해당 실험의 원본 추적성을 미검증으로 유지한다.

검사 로직의 성공을 원본 진위 또는 전체 Scenario B의 Incident 재구성 성공으로 확대 해석하지 않는다.


---

## 6. 실측 Archive 복구 및 Common Event 대응 검증 (2026-11-16 추가 기록)

기존 기록의 ‘원본 미확인’ 상태는 최초 도구 구현 시점의 상태다. 이후 승인된 AWS 실습 서버에서 Nginx·Suricata 원본 Archive를 찾고 별도 보존한 다음, 두 보존 파일을 원본과 `cmp`로 비교했다.

| 소스 | Archive SHA-256 | 원본 행 | 원본 요청 검증 | 정제본 검증 |
| --- | --- | --- | --- | --- |
| Nginx | `fbe5bc8e22cecf22474177403a3c17c8a6937b73bd141b801c1efba9dcb3aa62` | 23, 24, 25 | 3/3 PASS | 3/3 PASS |
| Suricata | `856f28a9004aa1c34dafc134a42e45a8e5223771211a56822fb3f7d931175c60` | 72911, 72914, 72917 | 3/3 PASS | 3/3 PASS |

Manifest의 원본 Timestamp 및 HTTP GET/URI/Status와 일치하는 레코드 총 6건을 확인했고, 개인 영역의 `web001-nginx.log`·`web001-suricata.jsonl`도 Manifest의 세 요청에 각각 대응했다.

11월 4일 당시 생성한 Common Event 6건은 `raw_ref.source_id`, Timestamp, Event ID 존재 및 소스 내 중복 검사가 통과했다. `raw_ref.record_locator`는 당시 Backend 구현의 `line:1`·`line:2`·`line:3` 형식이었다. 현재 Backend의 `basename#L행` 형식을 과거 Event에 직접 적용한 최초 점검은 6건 모두 불일치했으나, 과거 Backend 커밋과 대조해 검증 코드의 버전 가정 오류임을 확인했다. Event 또는 원본 로그가 손상됐다는 증거는 없다.

### 불변 바이트 식별과 검증 자동화

원본 Archive 2건의 SHA-256과 원본 레코드 6건의 개별 SHA-256은 실습 환경에서 확인했다. 새 `docs/evidence/tools/verify_web001_chain.py`는 기존 Manifest를 그대로 유지한 채, 실제 Archive Hash 지정값과 원본 행/레코드, 정제 파일, Event의 ID/Locator를 연결하는 비공개 JSON을 생성한다. 합성 테스트는 `docs/evidence/tests/test_verify_web001_chain.py`에 별도로 작성했다.

실제 아카이브와 정제본의 CLI 재실행 및 로컬 Evidence API 검증은 구분한다. 현재 API는 PostgreSQL에 저장된 `raw_ref`와 정제된 `raw_event`를 반환하는 구조이며, 보존 Archive를 직접 읽는 기능은 아니다.

**완료 범위:** 실측 원본 보존·요청 대조 확인, 원본/정제본과 과거 Event의 Timestamp/ID/Locator 형식 분석.  
**미완료 범위:** 새 Bridge CLI를 통한 개인 환경의 전체 재검증, 실제 WEB-001의 PostgreSQL 적재 및 Evidence API 조회 일치 확인, 원본 Archive 직접 조회 기능.


## 7. 실측 PostgreSQL–FastAPI Evidence API 참조 검증 (2026-11-16)

6절의 원본 대응 확인 후, 별도 실습 환경인 Kali에서 실제 WEB-001 정제 Event 여섯 건을 대상으로 다음 단계를 수행했다. 아래 PASS 표기는 사용자가 제공한 현장 터미널 출력에 근거한다. GitHub CI의 합성 회귀 테스트나 운영 배포 성공을 뜻하지 않는다.

| 단계 | 환경 및 방법 | 관측 결과 |
| --- | --- | --- |
| 보존 Archive 전송 및 무결성 | AWS 보존 압축 파일을 Kali의 비공개 경로로 전송 후 이미 기록한 SHA-256 고정값과 비교 | Nginx·Suricata 두 파일 모두 OK |
| 원본→정제→Event Bridge | `verify_web001_chain.py`로 실제 Archive·Manifest·정제 파일·기존 Common Event 6건 검증 | `OFFLINE_CHAIN_VERIFIED_API_NOT_TESTED` / original=6, sanitized=6, events=6, api=0 |
| 격리 PostgreSQL 구성 | 캡스톤 전용 `capstone-web001-pg-test`, PostgreSQL 16, 로컬 포트 `127.0.0.1:55433`, 임시 `tmpfs` 저장소 | `running \| healthy` |
| 기존 프로젝트 격리 | CyberTrend 컨테이너와 별도 포트·데이터 영역 사용 | CyberTrend 컨테이너도 `running \| healthy` |
| 실측 Event 저장/재조회 | 비공개 Bridge와 Event 6건을 대조한 후 캡스톤 전용 빈 DB에 저장, `PostgresEventRepository.get_by_id` 재조회 | Bridge PASS, DB 대상 PASS, Insert 6/6, Readback 6/6 |
| 실제 HTTP Evidence API | 로컬 Uvicorn·전용 PostgreSQL 접속으로 `GET /api/v1/events/{event_id}/evidence` 조회 후 `event_id`, `source_type`, `raw_ref` 대조 | `LOCAL_API_REFERENCES_MATCH` / original=6, sanitized=6, events=6, api=6 |

비공개 Bridge 파일 `web001-evidence-bridge-v1.json`과 API 검증 결과 `web001-evidence-api-verified-v1.json`은 개인 보안 디렉터리에 생성했고, 원본·개인 식별 정보·비공개 JSON은 Git에 추가하지 않았다. 테스트 DB는 전용 컨테이너의 임시 메모리 볼륨을 이용한다. 기존 AWS 실습 서버·CyberTrend 데이터베이스·운영 환경의 스키마나 데이터를 변경하지 않았다.

### 판정 범위와 한계

`LOCAL_API_REFERENCES_MATCH`는 DB에 보관된 Evidence 응답의 `event_id`, `source_type`, `raw_ref`가 검증된 Event와 일치한다는 뜻이다. API 응답의 `redacted_raw_event` 및 `redacted` 필드 존재는 확인하지만, 실제 민감정보 마스킹의 완전성·권한 제어·외부 노출 안전성을 별도로 검증한 것은 아니다.

보존 Archive의 SHA-256과 여섯 레코드의 대응은 확인됐으나, 2026-11-04 당시 Archive 전체의 해시가 없어 소급적 보관 연속성은 확정하지 못한다. 현재 Evidence API는 PostgreSQL의 정제된 Raw Evidence를 반환하며, 물리 Archive에서 원본 바이트를 직접 복원하는 기능은 제공하지 않는다.

이번 검증은 WEB-001 Event 단위 증거 참조 추적성에 한정된다. 실제 Detection/Correlation 결과의 DB 적재·Incident 생성·Attack Timeline/Path·React 화면 연동 및 전체 Scenario B 재현은 별도 후속 범위다. 이전 5·6절의 미검증 표기는 해당 절 작성 당시 상태를 나타내며, 본 절이 이후 수행된 검증을 추가 기록한다.
