# WEB-001 원본 로그 추적성 분석 및 검증 절차

| 항목 | 내용 |
| --- | --- |
| 작성일 | 2026-11-16 (KST) |
| Author | L_kkkxn |
| 분석 대상 | WEB-001의 Suricata HTTP 원본 3건, 정제 Event 및 Manifest 참조 |
| 구현 상태 | 원본 식별·바이트 무결성 검사 도구 및 합성 회귀 테스트 완료 |
| 실측 검증 상태 | 2026-11-16 원본 Archive 6건·정제 Event 6건·로컬 PostgreSQL·Evidence API 참조 일치 확인 (보존 이력 전체 및 Archive 직접 조회 제외) |

## 1. 분석 배경과 문제 정의

WEB-001은 DVWA의 SQL Injection 시험을 위해 수행한 통제된 HTTP 실험이다. 2026-10-24 UTC에 Nginx와 Suricata가 대응 HTTP 요청을 관측했고, 2026-11-04에는 보관 로그에서 추출한 Nginx 3건과 Suricata 3건을 정제해 DET-002 Detection 및 Cross-source Correlation을 검증했다.

그러나 2026-11-12 원본 참조를 재확인하는 과정에서, 기존 Manifest에서 참조하던 회전 파일명 `eve.json.2.gz`로 조회한 레코드의 시각이 2026-10-31인 것으로 기록됐다. 재조회된 파일이 2026-10-24의 원본과 동일한 파일인지 입증할 해시 또는 보존 이력은 확보되지 않았다.

이 문제는 다음 두 시각을 혼동해서 발생한 단순 날짜 표기 오류로 확정할 수 없다.

- Event Timestamp: HTTP 요청이 실제 관측된 시각
- Processing Timestamp: 원본을 추출·정제하거나 탐지 및 상관분석을 수행한 시각

로테이션된 로그 파일명은 시간에 따라 다른 파일을 가리킬 수 있다. 따라서 원본 파일명을 다시 조회한 결과만으로 이전 추출 데이터의 출처를 검증할 수 없다는 것이 핵심이다. 현시점에서 로그 유실, 위·변조 또는 로그 로테이션을 불일치의 최종 원인으로 단정하지 않는다.

### 관측 기록의 시간 순서

| 시점 | 기록상 확인된 사실 | 증거 수준 |
| --- | --- | --- |
| 2026-10-24 UTC | WEB-001의 HTTP 시험 3건 관측 | 당시 실험·관측 기록 |
| 2026-11-04 | Nginx/Suricata 정제 각 3건을 사용해 DET-002와 Correlation 후보 검증 | 정제 데이터 처리 기록 |
| 2026-11-12 | 재조회한 `eve.json.2.gz`의 레코드 시각이 2026-10-31과 일치 | 원본 참조 불일치 기록 |
| 2026-11-16 | 불변 파일·레코드 식별에 필요한 감사 도구 및 합성 테스트 추가 | 합성 데이터 기반 자동 검증 |

## 2. 기존 추적 구조의 기술적 한계

현재 `backend/app/ingestion/pipeline.py`는 입력 파일에서 정규화 Event를 생성할 때 `source_id`와 입력 행 번호를 Event ID 계산에 사용하며, `raw_ref.record_locator`에 파일명과 행 번호를 저장한다. 저장소 외부 파일의 Locator는 절대 경로를 노출하지 않기 위해 `basename#L행번호`로 표현된다.

```text
Suricata 원본 Archive (.gz)
    └─ 원본 JSONL 레코드와 원본 행 번호
          ↓ 추출·익명화
정제 파일 (web001-suricata.jsonl)
    └─ 정제 파일의 행 번호
          ↓ Backend Ingestion
Common Event
    ├─ event_id = source_id + 입력 행 식별값으로부터 생성
    └─ raw_ref.record_locator = 정제 입력 파일#L행번호
          ↓
Detection / Correlation / Evidence API
```

정제 파일의 `#L2`는 원본 압축 Archive의 두 번째 레코드를 뜻하지 않는다. 추출 과정에서 HTTP 기록만 선택하거나 배열 순서를 바꾸면 원본 행 번호와 정제 파일 행 번호는 달라진다. 별도의 대응 정보가 없다면 정규화 Event에서 실제 원본 Archive의 특정 레코드로 돌아가는 연결은 불완전하다.

이 구조는 기존 Event ID 및 API 계약의 오류를 직접 입증하지 않는다. 다만 원본 보존·재식별이 필요한 경우 가변 파일명과 입력 행 번호만으로는 충분하지 않음을 보여준다.

## 3. 불변 원본 식별과 검증 자료

원본 파일의 정체성을 확인하기 위해 파일 수준과 레코드 수준의 식별자를 분리한다.

| 필드 | 정의 | 검증 목적 |
| --- | --- | --- |
| `archive_sha256` | 원본 압축 파일 전체 바이트의 SHA-256 | 파일명 변경 또는 회전 이후에도 동일 바이트 여부 비교 |
| `raw_line_number` | 해당 Archive를 압축 해제해 읽은 1부터 시작하는 행 번호 | 파일 내부 레코드 위치 식별 |
| `raw_record_sha256` | 원본 JSONL 행에서 끝 개행을 제외한 바이트의 SHA-256 | 선택한 레코드의 내용 일치 확인 |
| `event_timestamp_utc` | 원본 Event에 기록된 UTC Timestamp | 실험 시간 범위 및 Manifest와 대조 |
| `source_type` | 원본 센서 유형(`suricata`) | Source 계약 확인 |
| `sanitized_record_locator` | 별도 정제 파일에서 해당 Event를 가리키는 참조 | 원본과 정제본의 대응 정보 유지 |

검증용 Sidecar CSV는 다음 헤더를 사용한다.

```csv
archive_sha256,raw_line_number,raw_record_sha256,event_timestamp_utc,source_type,sanitized_record_locator
```

Sidecar는 기존 `web001-manifest.csv`를 대체하지 않는다. 원래 Manifest의 형식과 생성 시점은 그대로 보존하고, 확인된 원본 식별 정보를 별도 자료로 관리한다.

파일 해시는 제시된 바이트의 동일성을 검증할 뿐이다. 해당 파일이 실제 AWS 실습 서버에서 수집됐다는 출처, 보관 이력, 원본과 익명화본 사이의 필드 대응은 파일 해시만으로 인증할 수 없다.

## 4. WEB-001 원본 검사 절차

### 4.1 보존 Archive의 파일 메타데이터 확인

원본이 존재하는 승인된 환경에서 Suricata 로그 파일과 보관본의 이름·크기·수정 시각을 조회한다.

```bash
ls -lh --time-style=long-iso /var/log/suricata/eve.json*
```

`mtime`은 파일시스템 수정 시각이며 Event의 `timestamp`와 다르다. 최초 추출에 사용한 Archive와 현재 회전 파일이 같은 파일인지 판단하려면 SHA-256 또는 별도의 불변 사본 식별자가 필요하다. 검사 과정은 읽기 전용으로 수행한다.

### 4.2 원본 HTTP 레코드 탐색

저장소 루트에서 다음 명령을 사용한다. `/PRIVATE/...`는 권한이 확보된 보관 위치로 교체한다. 출력 JSON 역시 원본 파일명과 해시가 포함되므로 접근이 제한된 위치에 저장한다.

```bash
cd ~/Projects/2026-fall-semester-capstone
umask 077

python3 docs/evidence/tools/verify_web001_source.py \
  --archive '/PRIVATE/ARCHIVE/eve.json.2.gz' \
  --legacy-manifest '/PRIVATE/MANIFEST/web001-manifest.csv' \
  > '/PRIVATE/OUTPUT/web001-audit.json'
```

검사 도구는 압축된 EVE JSONL을 읽어 HTTP Event를 선별하고, 기본적으로 `2026-10-24T17:46:12Z`부터 `2026-10-24T17:48:05Z`까지의 기록을 탐색한다. 해당 실험에서 확인할 요청은 다음 세 유형이다.

| 요청 유형 | Suricata의 기존 관측 시각(UTC) |
| --- | --- |
| SQLi 페이지 접근 | `2026-10-24T17:47:34.176462Z` |
| 정상 파라미터 `id=1` | `2026-10-24T17:47:42.266420Z` |
| 시험 파라미터 `id=1%27` | `2026-10-24T17:47:48.211365Z` |

도구의 결과에는 Archive SHA-256, 원본 행 번호, 레코드 SHA-256, UTC 시각, 요청 유형과 HTTP Method/Status 확인 결과가 포함된다. URL 전체, IP 주소 및 Raw JSON 본문은 결과에 출력하지 않는다. 여러 보관본을 비교할 때는 `--archive`를 반복해서 지정할 수 있다.

`--legacy-manifest`는 기존 Manifest의 컬럼 목록과 행 수를 읽는 기능이다. 실제 Manifest의 스키마가 확인되지 않은 상태이므로 이 옵션만으로 원본과 Manifest가 일치한다고 판정하지 않는다.

### 4.3 원본과 Sidecar의 바이트 일치 검증

실제 보존 Archive를 확인하고 원본 레코드와 정제본의 대응을 조사한 후, `web001-source-binding-v1.csv`를 별도로 작성한다. 기록된 필드는 조회된 바이트와 원본 행 위치를 근거로 해야 한다.

```bash
python3 docs/evidence/tools/verify_web001_source.py \
  --archive '/PRIVATE/ARCHIVE/eve.json.2.gz' \
  --reviewed-binding '/PRIVATE/MANIFEST/web001-source-binding-v1.csv' \
  > '/PRIVATE/OUTPUT/web001-binding-check.json'
```

이 검사는 Archive Hash, 원본 행 번호, 레코드 Hash, UTC 시각을 Sidecar와 대조한다. `sanitized_record_locator`에 대해서는 현재 값의 존재 여부만 확인한다. 해당 Locator가 실제 정제 파일의 올바른 행을 가리키는지, 익명화 전후 Method·URI·Status·IP가 동일 요청에 대응하는지는 별도 비교가 필요하다.

### 4.4 검사 결과의 해석

| 도구 상태 | 의미 | 종료 코드 |
| --- | --- | ---: |
| `CANDIDATES_FOUND_NOT_SOURCE_VERIFIED` | 요청 조건에 부합하는 세 후보 레코드가 발견됨. 원본 출처·정제본 대응은 미확인 | 0 |
| `BYTE_BINDING_MATCH_NOT_AUTHENTICATED` | 제시된 Archive와 Sidecar의 바이트·행·시각 대응이 일치함. 실제 수집 출처의 진위는 미확인 | 0 |
| `REQUIRES_REVIEW` | 요청 개수·유형, 레코드 해시·행 번호 또는 시각의 불일치 | 2 |
| 실행 실패 | 파일 접근, 압축·인코딩, Manifest 파싱 등 입력 처리 오류 | 1 |

종료 코드 0은 도구가 수행한 검사 범위 내에서 성공했다는 뜻이지, WEB-001 전체 증거 추적성이 완료됐다는 뜻은 아니다.

## 5. 원본–정제본–Event의 검증 완료 기준

원본 증거 연결은 다음 네 조건이 모두 충족될 때에만 완료로 평가한다.

1. 원본 식별: 실험 당시 보존된 Suricata Archive의 출처와 파일 식별 정보를 확인한다.
2. 레코드 무결성: 세 HTTP 요청의 UTC 시각, 원본 행 번호, Archive·Record SHA-256을 대조한다.
3. 정제 대응: 원본 레코드와 `web001-suricata.jsonl`의 세 Event를 Method·URI·Status 및 비공개 익명화 매핑에 따라 확인한다.
4. 애플리케이션 참조: 정제 파일 `raw_ref`, Event ID 및 Evidence API 조회 결과가 검증된 원본 대응 관계를 유지하는지 확인한다.

위 절은 원본 Archive 미확보 단계의 검사 기준이다. 이후 2026-11-16에 비공개 원본·Manifest를 확인하고 6절의 실측 검증을 수행했다. Archive의 2026-11-04 당시 전체 해시가 없어 소급적 보관 연속성까지 확정하지는 않았다.

## 6. 실측 복구 결과와 Event 추적성 재검증 (2026-11-16)

실습 환경에서 별도로 보존한 Nginx·Suricata Archive를 읽기 전용으로 비교한 결과, 기존 Manifest의 원본 행 위치 및 HTTP 요청 특징이 모두 일치했다. 아래 표는 실습 터미널에서 수행한 검사 결과이며, 저장소 자동 CI에서 실측 Archive를 직접 검사한 결과는 아니다.

| 구분 | 보존 파일의 SHA-256 | 검증한 원본 행 번호 | 검사 결과 |
| --- | --- | --- | --- |
| Nginx | `fbe5bc8e22cecf22474177403a3c17c8a6937b73bd141b801c1efba9dcb3aa62` | 23, 24, 25 | UTC·Method·URI·Status 3/3 일치 |
| Suricata | `856f28a9004aa1c34dafc134a42e45a8e5223771211a56822fb3f7d931175c60` | 72911, 72914, 72917 | UTC·Method·URI·Status 3/3 일치 |

로테이션 경로의 원본과 별도 보존 파일은 `cmp`로 바이트 일치가 확인됐다. 11월 4일 정제 로그도 Manifest의 세 요청과 소스별 3/3 일치했다. 생성된 Common Event 6건은 Timestamp·Source ID와 고유 Event ID를 충족했으며, `raw_ref.record_locator`는 당시 Backend 버전의 `line:1`·`line:2`·`line:3` 형식으로 확인됐다.

이 검증은 과거 Manifest에 기록된 원본 파일명 `eve.json.2.gz`가 현재 조회 시점에는 다른 Archive를 가리키는 문제를 발견·해소하는 데 필요한 레코드 증거를 제공한다. 로테이션과 파일명 변경이 가장 일관된 설명이지만, 11월 4일 당시 Archive 해시는 없어 두 시점 파일 전체의 동일성까지 소급 검증할 수는 없다.

### 6.1 원본과 Event ID 연결을 자동 검사하는 CLI

별도 보존한 Archive가 실제로 같은 파일인지 SHA-256으로 확인한 다음, 원본·Manifest·정제 로그·Common Event를 한 번에 검사한다.

실행 위치는 Kali의 프로젝트 저장소이며, 실측 Archive 두 개는 접근이 제한된 개인 경로에 존재해야 한다. AWS에서 복사해야 하는 경우 승인된 SSH 연결로 전송하고, 복사 후 해시를 다시 확인한다. 출력은 개인 디렉터리에만 생성하며 기존 파일은 덮어쓰지 않는다.

```bash
cd ~/Projects/2026-fall-semester-capstone
install -d -m 700 "$HOME/capstone-private/web001/originals"
install -d -m 700 "$HOME/capstone-private/web001/verified"
umask 077

# AWS에 보존한 압축 파일 두 개를 먼저 안전하게 복사한 후 실행
python3 docs/evidence/tools/verify_web001_chain.py \
  --base-dir "$HOME/capstone-private/web001" \
  --nginx-archive "$HOME/capstone-private/web001/originals/web001-nginx-20261024.gz" \
  --suricata-archive "$HOME/capstone-private/web001/originals/web001-suricata-20261024.gz" \
  --expected-nginx-sha256 fbe5bc8e22cecf22474177403a3c17c8a6937b73bd141b801c1efba9dcb3aa62 \
  --expected-suricata-sha256 856f28a9004aa1c34dafc134a42e45a8e5223771211a56822fb3f7d931175c60 \
  --output "$HOME/capstone-private/web001/verified/web001-evidence-bridge-v1.json"
```

검사가 통과하면 개인 JSON에 두 Archive의 Hash와 원본 행 번호·레코드 Hash, 정제본 Locator, 기존 `raw_ref`, 실제 Event ID를 연결한 여섯 개의 매핑이 기록된다. IP·Cookie·원본 HTTP URL 전체는 출력하지 않는다. 단, 식별자와 해시를 포함한 매핑 JSON은 공개 저장소에 커밋하지 않는다.

검사 실패 시 어떤 단계에서 일치하지 않는지 오류 코드만 출력하며 매핑 파일을 작성하지 않는다. 이미 존재하는 결과 파일도 덮어쓰지 않는다.

### 6.2 실제 Evidence API의 참조 일치 검사

실제 데이터가 로컬 PostgreSQL에 저장돼 있고 FastAPI가 동작하는 환경에서만 아래 옵션을 추가할 수 있다.

```bash
# 위 명령의 끝에 아래 옵션을 추가하며, --output은 새 파일명을 사용
--api-base-url http://127.0.0.1:8000
```

검사 도구는 로컬 API에 GET 요청만 수행한다. 여섯 Event의 `event_id`, `source_type`, `raw_ref`가 앞서 검증한 값과 같은지 확인한다. 실제 데이터가 DB에 없으면 `API_EVENT_NOT_STORED`로 실패하며, 이는 기존 API 구현 결함을 곧바로 의미하지 않는다.

현재 Evidence API는 DB에 저장된 `raw_event`를 안전하게 정제해 반환하며, 파일 보관소의 원본 Archive를 조회하는 인터페이스는 아니다. 그러므로 **API 참조가 일치해도 물리적 Archive를 조회하는 기능까지 검증한 것은 아니다.** 실제 DB에 실측 Event를 저장하고 Evidence API 참조를 대조하는 단계는 6.3절에서 실측 검증했다. 다만 별도의 File Resolver 구현과 물리 Archive 직접 조회는 아직 후속 범위다.

### 6.3 실측 PostgreSQL–FastAPI Evidence API 검증 결과

2026-11-16 Kali 실습 환경에서 보존 Archive 두 개를 AWS로부터 안전하게 복사하고, 고정 SHA-256과 일치함을 확인했다. `verify_web001_chain.py` 실행 결과는 다음과 같았다.

```text
PASS: OFFLINE_CHAIN_VERIFIED_API_NOT_TESTED; original=6 sanitized=6 events=6 api=0
```

전용 PostgreSQL 16 컨테이너(`capstone-web001-pg-test`, `127.0.0.1:55433`, 휘발성 `tmpfs` 데이터 영역)에 검증된 Common Event 여섯 건을 저장했으며, `PostgresEventRepository` 재조회까지 6/6 통과했다. 타 프로젝트인 CyberTrend의 PostgreSQL 컨테이너는 별도의 포트와 저장소를 유지했다.

로컬 Uvicorn에서 제공하는 Evidence API에 `--api-base-url http://127.0.0.1:8000` 옵션으로 다시 검증한 결과, 사용자가 다음 성공 출력을 확인했다.

```text
PASS: LOCAL_API_REFERENCES_MATCH; original=6 sanitized=6 events=6 api=6
```

이는 보존 Archive의 검증된 레코드, 정제 입력, 2026-11-04 Common Event의 고유 ID, 임시 PostgreSQL에 저장된 Evidence 응답의 `raw_ref`가 일치한다는 관측 결과다. GitHub CI에서 실제 비공개 자료를 실행한 결과가 아니라 현장 실습 결과를 반영한 기록이다.

보존 Archive에서 원본 레코드를 조회해 API로 직접 제공하는 기능을 구현하거나 검증한 것은 아니다. 마스킹·인증·권한 통제·Incident 및 Detection/Correlation DB 적재·Frontend E2E 검증은 이 범위에 포함되지 않는다. 최초 2026-11-04 시점 Archive 전체의 SHA-256이 남아 있지 않아 당시 보관본 전체의 소급적 동일성도 미확정이다. 비공개 매핑 및 로그 파일은 Git에 올리지 않는다.

## 7. 재발 방지를 위한 증거 보존 기준

향후 실험에서는 원본 수집 시점에 변경 불가능한 보존본과 Archive Hash를 확보하고, 추출 시 원본 Record Hash·행 번호·UTC와 정제본 Locator를 같은 작업 기록에서 연결해야 한다. 수집 시각, 추출 시각, 분석 시각은 분리하여 기록한다.

로그 로테이션 후 동일한 `eve.json.2.gz` 파일명이 나타나더라도 Archive Hash가 다르면 다른 파일로 취급한다. 외부에 공개하는 기록에는 재현 가능한 검증 방법과 결과만 포함하고, 원본 로그, 인증정보 및 익명화 대응표는 접근 통제된 보관소에서 관리한다.

기존 `raw_ref` v0.1.0 계약과 Backend API/DB 스키마는 이번 작업에서 변경하지 않았다. 원본 식별자를 API 저장 계약에 확장하는 문제는 현재 데이터 복구와 별개의 설계 과제다.

## 8. 합성 회귀 검증

```bash
python3 -m unittest discover \
  -s docs/evidence/tests -p 'test_*.py' -v
```

`docs/evidence/tests/test_verify_web001_source.py`는 동일 파일명에서 다른 날짜로 회전한 경우, 같은 날짜에 레코드 내용이 변경된 경우, Sidecar의 행 번호가 틀린 경우, 해시 정보가 없는 기존 Manifest 등을 가공된 Archive로 검사한다. 7개 테스트는 GitHub Actions에서 통과했으며 실제 WEB-001 원본의 진위를 검증한 결과는 아니다.

## 관련 구현 및 기록

- [원본 감사 도구](tools/verify_web001_source.py)
- [원본–정제본–Common Event 연계 검증 도구](tools/verify_web001_chain.py)
- [연계 검증 합성 테스트](tests/test_verify_web001_chain.py)
- [합성 검증 테스트](tests/test_verify_web001_source.py)
- [원본 추적 문제에 대한 기존 Incident 검증 기록](../progress/2026-11-12/detection-correlation-phase7-incident-candidate-validation.md)
- [DET-002와 WEB-001 정제 데이터 검증 기록](../progress/2026-11-04/detection-correlation-det002-web001-validation.md)
- [원본 검사 도구 도입 PR #59](https://github.com/psalms5110/2026-fall-semester-capstone/pull/59)
