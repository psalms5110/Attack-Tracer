# Development Log — WEB-001 원본 Evidence 참조 불일치 분석 및 복구 (2026-11-16)

WEB-001의 원본 증거를 재확인하던 중, Manifest에 남은 Suricata 회전 파일명으로 조회한 로그가 실제 실험 시각과 일치하지 않는 문제가 발생했다. 이후 정규화 Event의 `raw_ref.record_locator`를 검사할 때도 여섯 건 모두 불일치하는 결과가 나왔다. 조사 결과, 첫 번째 문제는 회전 파일명의 가변성으로 인한 원본 위치 식별 실패였고, 두 번째는 2026-11-04 생성 Event와 현재 Backend 코드의 Locator 형식 차이를 고려하지 않은 검증 오류였다.

2026-11-16에는 AWS의 원본 Archive를 재식별·보존하고, 기존 정제본 및 Common Event와 대조한 뒤, 격리된 PostgreSQL과 로컬 FastAPI Evidence API에서 동일한 Event 참조를 조회하는 데 성공했다. 여기서 `Completed`는 WEB-001 여섯 Event의 참조 일치 검증 범위이며, 전체 공격 시나리오·원본 Archive 직접 조회 기능의 완성을 의미하지 않는다.

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-16 (KST) |
| Author | L_kkkxn |
| Work Area | Shared — Detection / Correlation · Evidence Provenance · Backend API Integration |
| Task | WEB-001 원본 참조 불일치 원인 분석, 복구, 정제 Event 및 PostgreSQL–FastAPI 추적성 검증 |
| Status | Completed (WEB-001 여섯 Event의 실측 증거 참조 일치 검증) |
| Related Issue | N/A |
| Related PR / Commit | [PR #59 — Source Audit](https://github.com/psalms5110/2026-fall-semester-capstone/pull/59), [PR #61 — Evidence Chain](https://github.com/psalms5110/2026-fall-semester-capstone/pull/61), [PR #62 — Real API Verification](https://github.com/psalms5110/2026-fall-semester-capstone/pull/62) |
| Original Investigation | [WEB-001 원본 감사 및 검증 기록](web001-raw-origin-audit.md) |
| Technical Report | [WEB-001 원본 로그 추적성 분석 및 검증 절차](../../evidence/WEB-001-source-recovery.md) |

## 2. Problem Statement & Objective

### 2.1 문제의 배경

WEB-001은 2026-10-24 UTC에 승인된 DVWA 실습 환경에서 수행한 SQL Injection 시험이다. Nginx Access Log와 Suricata EVE JSON에서 페이지 접근, 정상 파라미터 입력, 시험 파라미터 입력 등 세 HTTP 요청을 각각 관측했다. 2026-11-04에는 두 소스에서 각 세 레코드를 선별·정제해 Common Event 총 여섯 건을 생성하고, DET-002 탐지 두 건과 교차 관측 Correlation 후보 한 건을 얻었다.

2026-11-12에 해당 증거의 출처를 다시 조사하면서 Manifest의 `eve.json.2.gz:line:72911` 등 원본 Locator를 현재 서버의 동일 파일명에 적용하자, 기대 시각인 2026-10-24가 아니라 2026-10-31의 레코드가 조회됐다. 이에 따라 당시 데이터가 실제 원본과 연결되어 있는지 확인할 수 없는 상태가 됐다.

이후 기존 Common Event 여섯 건을 현재 Backend의 `basename#L행번호` 형식과 비교한 최초 검사에서도 `Locator=FAIL`이 6/6 발생했다. 그러나 Timestamp·Source ID·Event ID의 존재 및 중복 여부는 통과했고, 기존 정제 데이터가 손상됐다는 직접적인 증거는 없었다.

### 2.2 완료 조건

원본 위치 문제를 파일명 변경만으로 임시 해결하지 않고, 다음 조건을 실제 데이터로 확인하도록 범위를 정했다.

1. AWS에서 2026-10-24 원본 Archive 두 개를 찾아 별도로 보존하고, 압축 파일 전체 SHA-256과 원본 레코드 SHA-256을 확보한다.
2. 원본 6건의 행 번호·UTC 시각·HTTP 요청과 11월 4일 Manifest·정제본 6건을 대응시킨다.
3. 당시 Backend 코드의 Locator 형식을 확인하고, Event ID를 변경하지 않은 상태로 기존 Common Event 여섯 건을 검증한다.
4. 원본→정제본→Event의 대응 관계를 Git 저장소 밖 비공개 매핑으로 보존한다.
5. 격리된 PostgreSQL에 검증된 Event를 저장하고 실제 FastAPI Evidence 응답의 `event_id`·`source_type`·`raw_ref`가 일치하는지 확인한다.

## 3. Root Cause Analysis

### 3.1 원본 Archive를 회전 파일명으로 식별한 한계

Suricata 원본을 최초 추출할 당시 Manifest에 `eve.json.2.gz`라는 회전 보관 파일명과 압축 해제 후 행 번호를 기록했지만, 당시 압축 파일 전체의 SHA-256을 함께 남기지 않았다. 로그 로테이션은 파일명을 순차적으로 재배치할 수 있으므로, 나중에 동일한 `eve.json.2.gz`라는 이름을 조회해도 이전과 동일한 바이트를 가리킨다고 보장할 수 없다.

재조사 결과, 현재 AWS의 `eve.json.4.gz`에서 2026-10-24의 동일 행 번호(72911·72914·72917), UTC 시각 및 HTTP 요청 조건에 부합하는 레코드 세 건을 확인했다. 이는 회전 파일명 변경이 참조 불일치의 원인이라는 설명을 강하게 뒷받침한다. 다만 11월 4일 당시 Archive 전체의 해시가 없으므로, 두 날짜의 전체 파일이 소급해서 동일했다고 단정하지 않는다.

핵심 문제는 실험일(10월 24일), 추출일(11월 4일), 재검증일(11월 12일)이 다르다는 것이 아니라, `파일명 + 행 번호`만으로 파일의 불변 동일성을 식별하려 했다는 점이다.

### 3.2 과거 Event와 현재 Locator 계약의 형식 차이

2026-11-04 정제 Event 생성 당시 Ingestion 코드는 다음 방식을 사용했다.

```python
# 당시 버전: Event ID 생성과 raw_ref 기록 모두 line:N 사용
record_locator = f"line:{line_number}"
event_id = generate_event_id(source_id, record_locator)
```

2026-11-10 이후의 [현재 Ingestion 코드](../../../backend/app/ingestion/pipeline.py)는 식별자와 표시용 Locator를 분리한다.

```python
# 현재 버전: Event ID 입력은 과거 정책을 유지
identity_locator = f"line:{line_number}"
record_locator = _build_record_locator(log_path, line_number)
event_id = generate_event_id(source_id, identity_locator)
```

현재 `_build_record_locator()`는 저장소 외부 파일에 `web001-nginx.log#L1` 같은 값을 반환한다. 반면 11월 4일 생성·보존된 Event의 `raw_ref.record_locator`는 `line:1`·`line:2`·`line:3`이었다. 최신 Locator 형식을 과거 Event에 그대로 적용한 최초 검사 결과 `FAIL`은 검증 전제의 오류였으며, 데이터 변조나 Event ID 손상으로 판정할 근거가 없었다.

또한 정제 입력의 `#L1`과 원본 압축 Archive의 `:line:72911`은 서로 다른 좌표계다. 기존 `raw_ref`만으로 물리적인 원본 Archive 레코드를 직접 조회할 수 없기 때문에 별도 매핑이 필요하다.

## 4. Work Performed — 복구 및 검증 절차

### 4.1 AWS 원본 재식별 및 보존

AWS의 Nginx·Suricata 회전 로그를 읽기 전용으로 조사하고, Manifest가 가리키는 행 번호와 Timestamp·HTTP GET·경로·쿼리 조건·응답 상태를 확인했다. 최초 Suricata UTC Timestamp 비교에서 `Z`와 `+0000`을 문자열 그대로 비교해 불일치로 판정했던 검사 오류를 수정해, 시간대를 정규화한 뒤 비교했다.

```python
from datetime import datetime, timezone

def utc(value: str) -> datetime:
    return datetime.fromisoformat(
        value.replace("Z", "+00:00")
    ).astimezone(timezone.utc)
```

확인한 압축 원본은 AWS의 개인 디렉터리 `~/capstone-private/web001/originals/`에 별도 보존했다. 로테이션 경로와 보존 사본은 `cmp`로 바이트 일치를 확인했고, 보존 사본의 압축 파일 SHA-256을 계산했다.

| Source | Preserved Archive | Original Lines | Archive SHA-256 |
| --- | --- | --- | --- |
| Nginx | `web001-nginx-20261024.gz` | 23, 24, 25 | `fbe5bc8e22cecf22474177403a3c17c8a6937b73bd141b801c1efba9dcb3aa62` |
| Suricata | `web001-suricata-20261024.gz` | 72911, 72914, 72917 | `856f28a9004aa1c34dafc134a42e45a8e5223771211a56822fb3f7d931175c60` |

개별 원본 레코드 여섯 건에서도 압축 해제된 각 행의 끝 개행을 제외한 바이트로 SHA-256을 계산했다. 상세 Record Hash와 비공개 대응 자료는 개인 보관 영역에서 관리하고 저장소에는 원본 로그 자체를 포함하지 않았다.

### 4.2 Manifest·정제본 및 기존 Event 대조

2026-11-04의 `web001-manifest.csv`, `web001-nginx.log`, `web001-suricata.jsonl`을 확인한 결과 세 파일은 각각 세 데이터 행을 가졌다. 원본 Archive 6건과 정제본 6건의 UTC·HTTP Method·URI·Status를 각각 Manifest와 비교해 모든 항목이 통과했다.

이어서 정규화 Event 파일 `detection-results/events-nginx.jsonl`과 `events-suricata.jsonl`의 총 여섯 건을 확인했다. Timestamp와 Source ID, Event ID 존재 및 소스별 유일성 검사는 통과했다. `raw_ref.record_locator`를 생성 당시 계약인 `line:N`으로 재검증한 결과 양 소스 모두 3/3 PASS였다.

과거 Event ID를 새 규칙으로 다시 생성하거나 저장된 `raw_ref`를 덮어쓰지 않았다. 원본 Archive의 좌표와 정제 입력의 좌표는 별도 Bridge에서 연결했다.

### 4.3 증거 연결 검증 코드 및 합성 회귀 테스트

[`verify_web001_chain.py`](../../evidence/tools/verify_web001_chain.py)를 추가해 원본 Archive → Manifest → 정제 기록 → Common Event → 선택적 Evidence API 검사를 하나의 읽기 중심 절차로 구성했다. 기존 `verify_web001_source.py`는 Suricata 원본 감사 도구로 유지한다.

새 검증 코드의 주요 판정 조건은 다음과 같다.

```python
# 이미 확보한 Archive 전체 해시를 기준으로 보존 파일 검증
ensure(
    archive_hash == expected_hashes.get(source, "").lower(),
    "ARCHIVE_SHA256_MISMATCH",
)

# 11월 4일 형식과 현재 형식을 구분해 수용
expected_old = f"line:{index}"
expected_new = f"{name}#L{index}"
ensure(
    ref.get("record_locator") in {expected_old, expected_new},
    "EVENT_LOCATOR_MISMATCH",
)

# 표시용 Locator 변경과 무관하게 기존 Event ID 정책 검사
ensure(
    event_id == generate_event_id(source_id, expected_old),
    "EVENT_IDENTITY_MISMATCH",
)

# 실제 Evidence 응답의 참조 정보 검사
ensure(
    payload.get("raw_ref") == row["raw_ref"],
    "API_RAW_REF_MISMATCH",
)
```

기본 검사에는 Nginx·Suricata Archive SHA-256의 외부 고정값, 원본 행 번호, 원본/정제 HTTP 요청, Event ID·Timestamp·Source ID·Locator 비교가 포함된다. API 옵션을 사용한 경우 로컬 `GET /api/v1/events/{event_id}/evidence` 응답의 `event_id`·`source_type`·`raw_ref`도 비교한다.

검사 결과는 개인 경로의 새로운 JSON 파일에 기록한다. 기존 Manifest·원본·정제 파일을 변경하지 않으며, 출력 파일을 덮어쓰지 않고 외부 API 주소도 허용하지 않는다.

합성 회귀 테스트는 원본 행/요청 변조, Event ID 및 Locator 불일치, 해시 핀 불일치, 구버전/신버전 Locator 구분, API opt-in과 출력 파일 덮어쓰기 방지를 포함한다. [PR #61](https://github.com/psalms5110/2026-fall-semester-capstone/pull/61)의 GitHub Actions에서 기존 원본 감사 테스트 7건과 신규 Bridge 테스트 11건, 총 18건이 통과했다. CI 테스트는 가공 자료를 사용했으므로 실제 WEB-001 로그 검증과 구분한다.

### 4.4 Kali의 실제 Archive 기반 오프라인 Bridge 생성

AWS 보존본 두 개를 Kali로 복사한 뒤 알려진 SHA-256과 동일한지 `sha256sum -c`로 확인했다. 비공개 정제 로그와 기존 Event는 Git 저장소 외부의 `$HOME/capstone-private/web001/`에 유지했다.

```bash
cd ~/Projects/2026-fall-semester-capstone
BASE="$HOME/capstone-private/web001"

python3 docs/evidence/tools/verify_web001_chain.py \
  --base-dir "$BASE" \
  --nginx-archive "$BASE/originals/web001-nginx-20261024.gz" \
  --suricata-archive "$BASE/originals/web001-suricata-20261024.gz" \
  --expected-nginx-sha256 fbe5bc8e22cecf22474177403a3c17c8a6937b73bd141b801c1efba9dcb3aa62 \
  --expected-suricata-sha256 856f28a9004aa1c34dafc134a42e45a8e5223771211a56822fb3f7d931175c60 \
  --output "$BASE/verified/web001-evidence-bridge-v1.json"
```

실제 실행 출력:

```text
PASS: OFFLINE_CHAIN_VERIFIED_API_NOT_TESTED; original=6 sanitized=6 events=6 api=0
Private bridge JSON created; do not commit or attach it to PRs.
```

생성한 JSON에는 각 Event의 ID·Source·과거 `raw_ref`와 원본 Archive SHA-256·원본 행 번호·개별 Record SHA-256·정제본 Locator를 연결한 여섯 건의 대응 정보가 있다. 파일 내용은 공개 저장소에 커밋하지 않는다.

### 4.5 격리 PostgreSQL 적재 및 실제 FastAPI API 조회

기존 CyberTrend 환경과의 충돌을 피하기 위해 Docker에서 캡스톤 전용 PostgreSQL 16 컨테이너 `capstone-web001-pg-test`를 별도 로컬 포트 `127.0.0.1:55433`으로 실행했다. 컨테이너는 휘발성 `tmpfs` 데이터 영역을 사용했고, 기존 CyberTrend PostgreSQL의 `127.0.0.1:55432` 포트·볼륨은 변경하지 않았다. 두 컨테이너 모두 `running | healthy` 상태를 확인했다.

현재 Kali에 FastAPI·Uvicorn·SQLAlchemy·Psycopg가 설치되어 있으나 API 서버가 실행 중이지 않고 DB 환경변수도 설정되지 않은 것을 확인했다. 이후 캡스톤 임시 DB의 비공개 접속 정보를 적용하고, [PostgreSQL Event Repository](../../../backend/app/repositories/postgres.py)의 테이블 계약을 이용해 검증된 Common Event 여섯 건만 빈 테스트 DB에 저장했다. 저장 전 Bridge의 ID·Source·Timestamp·`raw_ref`를 다시 비교했고, 적재 후 `PostgresEventRepository.get_by_id()`로 여섯 건을 조회했다.

```text
Evidence Bridge: PASS
Database Target: PASS
PostgreSQL Insert: PASS (6/6)
Repository Readback: PASS (6/6)
```

로컬 전용 Uvicorn을 실행한 후 두 번째 검증에서 다음 옵션을 추가했다.

```bash
# 4.4절의 검증 명령에 추가; --output은 기존 파일과 다른 새 경로 사용
--api-base-url http://127.0.0.1:8000 \
--output "$BASE/verified/web001-evidence-api-verified-v1.json"
```

API 실행 결과:

```text
PASS: LOCAL_API_REFERENCES_MATCH; original=6 sanitized=6 events=6 api=6
Private bridge JSON created; do not commit or attach it to PRs.
```

이 결과는 실제 저장된 여섯 Common Event와 FastAPI Evidence 응답의 식별자 및 `raw_ref`가 앞서 검증한 대응 정보와 일치한다는 뜻이다. 서버·임시 DB의 외부 노출은 허용하지 않았고 기존 Backend 코드나 DB 스키마를 변경하지 않았다. 테스트용 컨테이너의 종료·삭제는 이 기록에서 수행한 것으로 주장하지 않는다.

## 5. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| AWS 원본 파일 보존 | Nginx·Suricata 회전 Archive와 별도 보존 사본의 `cmp` 비교 | Passed (2/2) |
| 원본 SHA-256 | 보존 Archive 두 파일·개별 원본 레코드 여섯 건의 SHA-256 확보 | Passed |
| 원본 요청 검증 | Manifest에 기록된 원본 행·UTC·HTTP 요청과 Nginx 23–25 / Suricata 72911·72914·72917 비교 | Passed (6/6) |
| 정제본 비교 | Manifest ↔ Nginx·Suricata 정제 입력의 UTC/Method/URI/Status | Passed (6/6) |
| 기존 Event Locator | 생성 당시 `line:N` 계약과 Event ID·Source ID 비교 | Passed (6/6) |
| 공개 합성 회귀 테스트 | PR #61 GitHub Actions (기존 7 + 신규 11) | Passed (18/18) |
| 실제 Archive 고정 해시·오프라인 Bridge | Kali `verify_web001_chain.py` 실제 파일 재실행 | Passed (6/6, `api=0`) |
| 테스트 DB 격리 | `capstone-web001-pg-test` 및 CyberTrend 컨테이너 상태 | Passed (둘 다 healthy) |
| 실제 Event PostgreSQL 저장/조회 | Bridge 검사 후 빈 임시 DB에 저장 → Event Repository 재조회 | Passed (6/6) |
| FastAPI Evidence API 참조 | 로컬 HTTP Evidence 응답의 Event ID·Source·`raw_ref` 대조 | Passed (6/6, `api=6`) |
| API의 물리 원본 Archive 직접 조회 | 현재 구현에 해당 Resolver 없음 | Not Tested / Not Implemented |
| Detection·Correlation 결과 DB 적재 및 Incident/Frontend 통합 | 본 작업 범위 아님 | Not Tested |

이 검증의 실측 결과는 Kali·AWS 터미널에서 관찰한 출력에 근거한다. 원본 로그·민감정보·비공개 Bridge 결과물은 GitHub에 게시하지 않았다. GitHub CI에서 실제 비공개 원본을 실행했다고 해석하지 않는다.

## 6. Deliverables

| Deliverable | Location / Reference |
| --- | --- |
| Suricata 원본 감사 도구 | [`verify_web001_source.py`](../../evidence/tools/verify_web001_source.py) |
| 원본–정제–Event–API Bridge 검증 도구 | [`verify_web001_chain.py`](../../evidence/tools/verify_web001_chain.py) |
| 합성 회귀 테스트 | [원본 감사 테스트](../../evidence/tests/test_verify_web001_source.py), [Bridge 테스트](../../evidence/tests/test_verify_web001_chain.py) |
| CI | [`web001-source-audit.yml`](../../../.github/workflows/web001-source-audit.yml) |
| 상세 원본 추적성 기술 보고서 | [WEB-001 Source Recovery](../../evidence/WEB-001-source-recovery.md) |
| 초기 감사 작업 기록 | [2026-11-16 원본 감사](web001-raw-origin-audit.md) |
| 기존 Event/Detection/Correlation 실측 기록 | [2026-11-04 WEB-001 검증](../2026-11-04/detection-correlation-det002-web001-validation.md) |
| 개발·검증 PR | [#59](https://github.com/psalms5110/2026-fall-semester-capstone/pull/59), [#61](https://github.com/psalms5110/2026-fall-semester-capstone/pull/61), [#62](https://github.com/psalms5110/2026-fall-semester-capstone/pull/62) |

비공개 결과물: 개인 보존 Archive 두 개, Manifest와 정제 로그, Event/Detection/Correlation JSONL, `verified/web001-evidence-bridge-v1.json`, `verified/web001-evidence-api-verified-v1.json`. 해당 파일은 공유 Git 저장소에 포함되지 않는다.

## 7. Issues & Limitations

- **Root cause — 회전 파일명:** `eve.json.2.gz`와 같은 가변 파일명을 원본의 영구 식별자로 사용한 것이 참조 불일치를 유발했을 가능성이 매우 높다. 실제 2026-10-24 레코드가 현재 `eve.json.4.gz`에서 확인됐으나, 11월 4일 당시 전체 Archive 해시가 없으므로 과거 파일 전체의 동일성 및 보관 연속성은 소급 확정할 수 없다.
- **Root cause — 잘못된 검증 전제:** 최초 `Locator=FAIL` 6/6은 과거 `line:N`을 현재 `basename#L번호`와 직접 비교한 검증 오류다. 생성 시점 코드와 현재 코드를 대조하고 레거시 Locator를 지원해 해결했다. 기존 Event ID·`raw_ref`·Detection 참조를 강제로 재작성하지 않았다.
- **적용 범위:** 이번 Bridge는 WEB-001 실측 여섯 Event에 대한 비공개 대응 정보다. 일반 데이터 수집 과정의 모든 `raw_ref`에 불변 Archive 식별자를 자동 추가하는 기능이나 정식 Evidence Provenance DB 모델을 구현한 것은 아니다.
- **API의 역할:** `LOCAL_API_REFERENCES_MATCH`는 저장된 Event의 참조 정보 일치를 증명한다. Evidence API가 압축 Archive에서 원본 바이트를 직접 조회하거나 그 바이트의 진위를 보증한다는 의미는 아니다. `redacted_raw_event` 필드가 반환되는 사실과 실제 민감정보 제거 정책의 완전성도 구분해야 한다.
- **완료로 해석하지 않는 항목:** 실험의 최종 Ground Truth, 공격 성공, Detection 2건과 Correlation 후보의 PostgreSQL 적재, Incident/Attack Path/Timeline 및 Frontend E2E는 아직 별도 검증 대상이다.
- **환경의 휘발성:** 캡스톤 테스트 DB는 격리된 `tmpfs` 기반이므로 컨테이너 중지·재생성에 따라 검증 데이터가 소실될 수 있다. 비공개 Bridge 및 보존 Archive는 별도 저장된다.

## 8. Next Steps & Dependencies

1. 후속 수집부터는 원본 수집 시점에 보존 사본·Archive SHA-256을 확보하고, 추출 단계에서 Record SHA-256·원본 행 번호·UTC·정제 행 번호를 함께 기록한다.
2. 필요 시 Backend의 Provenance 영속화 계약을 별도 설계한다. 원본 Archive의 불변 식별자와 정제 입력의 `raw_ref`를 혼동하지 않고, 기존 Event ID 및 API 호환성을 보존한다.
3. 검증된 WEB-001 여섯 Common Event를 기반으로 Detection 두 건·Correlation 후보를 PostgreSQL Result Repository에 저장한 후 Incident/Evidence API 및 UI 연계를 별도의 통합 테스트로 확인한다.
4. 임시 FastAPI 프로세스와 캡스톤 테스트 컨테이너는 다음 작업에 필요한지 판단해 관리한다. 기존 CyberTrend 서비스·볼륨과 PostgreSQL 18 기본 클러스터는 변경하지 않는다.

이번 작업에 의해 기존 백엔드의 Event 저장·조회 및 Evidence API 개발이 막히는 문제는 확인되지 않았다. 다만 모든 향후 실험의 원본 증거 추적성을 자동으로 보장하는 상태는 아니므로, Provenance 정책 도입과 더 넓은 통합 검증은 독립적인 후속 과제로 관리한다.

## 9. References

- [WEB-001 원본 추적성 분석·검증 절차](../../evidence/WEB-001-source-recovery.md)
- [Backend Ingestion Pipeline](../../../backend/app/ingestion/pipeline.py)
- [Event ID 생성 정책](../../../backend/app/ingestion/event_identity.py)
- [PostgreSQL Repository](../../../backend/app/repositories/postgres.py)
- [FastAPI 조회 Router](../../../backend/app/api/routes.py)
- [Development Progress Index](../README.md)
