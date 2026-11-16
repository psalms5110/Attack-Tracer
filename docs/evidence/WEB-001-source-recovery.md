# WEB-001 원본 로그와 Manifest 재검증 · 재발 방지

- 기록일: 2026-11-16 (KST)
- Author: L_kkkxn
- 상태: **검증 도구 구현 / 실제 WEB-001 비공개 원본 대조 미완료**
- 대상: 2026-10-24 UTC WEB-001 Suricata HTTP 3건과 개인 영역의 `web001-manifest.csv`
- 참고: [DET-002 실측 기록](../progress/2026-11-04/detection-correlation-det002-web001-validation.md), [11월 12일 미해결 원본 추적](../progress/2026-11-12/detection-correlation-phase7-incident-candidate-validation.md), [Backend Evidence 기록](../progress/2026-11-10/backend-data-phase9-evidence-traceability.md)

## 1. 무엇이 확인됐고, 무엇이 미확인인가?

2026-10-24 UTC에는 Kali에서 WEB-001 시험 HTTP 요청 3개를 발생시켰다. 11월 4일에는 비공개 정제 파일 `web001-nginx.log`·`web001-suricata.jsonl` 및 `web001-manifest.csv`를 처리해 DET-002·Correlation 후보를 검증했다고 기록돼 있다. **실험 시각과 추출·정제 작업일이 다른 것은 정상적일 수 있다.**

하지만 11월 12일에 재조회한 `eve.json.2.gz`에서 2026-10-31 레코드가 확인됐다. 당시의 가변 회전 파일명만으로는 그 파일이 10월 24일 WEB-001 원본인지 확인할 수 없다.

- 사실: WEB-001 실험 기록은 10월 24일 UTC이며, 재조회 파일의 레코드 시각과 불일치했다.
- 가설: 로그 로테이션 후 **동일한 `eve.json.2.gz` 파일명에 다른 바이트가 존재**했을 수 있다.
- 미확인: 11월 4일 최초 추출 때의 압축 원본 Hash와 11월 12일 조회 파일 Hash, 최초 Manifest의 실제 컬럼·Locator 의미, 당시 AWS 보관·복사 이력.
- 구별: PR #58의 PostgreSQL/Detection/Incident/Attack Path API 테스트 성공은 **합성 자료 기반 통합 검증**이며 WEB-001 실측 원본 검증과는 별개다.

## 2. 원인 후보가 재발할 수 있는 구조

현재 `backend/app/ingestion/pipeline.py`의 외부 파일 `record_locator`는 `basename#L행번호` 형식이다. 또한 Event ID 생성용 입력 식별자는 `source_id`와 `line:행번호`다.

예를 들어 정제 파일을 `web001-suricata.jsonl`로 읽었으면 `raw_ref.record_locator`는 **그 정제 파일의 행 번호**다. 이것을 원본 AWS의 `eve.json.2.gz` 행 번호라고 해석하면 안 된다. 그 사이의 대응 관계는 추출 단계에서 별도로 기록해야 한다.

| 식별자 | 사용 목적 | 부족한 부분 |
| --- | --- | --- |
| `raw_ref.record_locator` | Ingestion 대상 파일에서 행 찾기 | 가변 파일명, 원본 압축 파일과의 대응 미확인 |
| `archive_sha256` | 원본 압축 파일 전체의 바이트 식별 | 실제 AWS 원본이라는 출처·보관 이력은 별도 증명 |
| `raw_line_number` | 압축 해제한 **그 원본 파일**의 1-based 행 번호 | Hash 없이 사용하면 회전 후 다른 행 참조 가능 |
| `raw_record_sha256` | 원본 JSONL 행 바이트(끝 개행 제외) 일치 검사 | 정제본의 치환 정책은 별도로 비교 |
| `sanitized_record_locator` | 정제하여 옮긴 입력 파일의 참조 | 원본 행과 자동 일치하지 않음 |

원본을 증명하기 위해 기존 Event ID·Backend API·DB 스키마를 조용히 변경하지 않는다.

## 3. 원본 확보 및 검증 절차

### 3.1 AWS에서 읽기 전용으로 보관 상태 확인

승인된 AWS 실습 서버·계정에서만 수행한다. 파일의 존재·크기·수정 시각을 확인하되, 실행 전에 현재 파일을 백업 또는 변경 불가 보관하는 방법을 팀원과 합의한다.

```bash
# 승인된 Lab 서버에서, 해당 디렉터리 읽기 권한이 있을 때만
ls -lh --time-style=long-iso /var/log/suricata/eve.json*
```

로그의 수정 시각(`mtime`), 압축 파일의 이름, JSON Event의 `timestamp`는 서로 다른 값일 수 있다. `eve.json.2.gz` 이름만으로 특정 날짜를 확정하지 않는다. 서버 재시작, 강제 Logrotate, 보관본 덮어쓰기, 무단 권한 변경은 하지 않는다.

### 3.2 Kali 비공개 영역에서 원본 스캔

저장소 루트에서 Python 표준 라이브러리만 사용한다. 실제 파일 경로가 있는 경우에만 실행 가능하다.

```bash
cd ~/Projects/2026-fall-semester-capstone
umask 077

python3 docs/evidence/tools/verify_web001_source.py \
  --archive '/PRIVATE/ARCHIVE/eve.json.2.gz' \
  --legacy-manifest '/PRIVATE/MANIFEST/web001-manifest.csv' \
  > '/PRIVATE/OUTPUT/web001-audit.json'
```

여러 압축 원본이 있으면 `--archive`를 반복한다. 대상은 Suricata 원본 JSONL 및 `.gz` 파일이다. 기본 시간 범위는 `2026-10-24T17:46:12Z` ~ `17:48:05Z`(UTC), 검색 대상은 HTTP `GET` / SQLi 경로 / 응답 200 및 다음 세 요청 특징이다.

| 분류 | 기존 실험 기록상의 정밀 시각(UTC) |
| --- | --- |
| 페이지 접근 | 2026-10-24T17:47:34.176462Z |
| 정상 `id=1` | 2026-10-24T17:47:42.266420Z |
| 시험 `id=1%27` | 2026-10-24T17:47:48.211365Z |

도구는 원본 Raw JSON·전체 URL·IP를 출력하지 않고 Archive SHA-256, 행 번호, Raw Record SHA-256, UTC, 요청 분류만 JSON으로 출력한다. **출력 파일에도 민감할 수 있는 파일명·해시·시각이 존재하므로 공개 Git/PR에 올리지 않는다.** 결과 개수가 3이더라도 그 자체가 출처를 증명하지 않는다.

`--legacy-manifest`는 최초 Manifest의 **컬럼 이름과 행 수만 보여준다.** 실제 스키마가 아직 확인되지 않았으므로 Manifest 날짜나 행을 자동 보정하거나 일치 판정하지 않는다.

### 3.3 실제 원본과 정제본을 확인한 뒤 새 Sidecar 작성

원본을 찾은 담당자가 최초 `web001-manifest.csv`를 **덮어쓰지 않고**, 비공개 `web001-source-binding-v1.csv`를 새로 만든다. 필수 컬럼은 다음과 같다.

```csv
archive_sha256,raw_line_number,raw_record_sha256,event_timestamp_utc,source_type,sanitized_record_locator
```

- `archive_sha256`는 압축된 원본 파일 바이트의 SHA-256이다. 복사/파일명 변경 뒤에도 바이트가 같으면 Hash가 같다.
- `raw_line_number`는 압축 해제 후 원본 EVE의 행 번호다. *정제본*의 행 번호를 복사하지 않는다.
- `raw_record_sha256`는 원본 JSONL 해당 행 바이트(마지막 개행 제외)의 SHA-256이다.
- `event_timestamp_utc`는 원본 JSON 레코드의 정규화된 UTC Timestamp다.
- `source_type`은 `suricata`이고 `sanitized_record_locator`는 실제 대응 정제 파일의 Locator다.

임의로 빈칸이나 예상치를 채우지 않는다. 최초 Manifest, 원본 Archive, 11월 4일 정제본을 직접 대조한 경우에만 작성한다.

```bash
python3 docs/evidence/tools/verify_web001_source.py \
  --archive '/PRIVATE/ARCHIVE/eve.json.2.gz' \
  --reviewed-binding '/PRIVATE/MANIFEST/web001-source-binding-v1.csv' \
  > '/PRIVATE/OUTPUT/web001-binding-check.json'
```

검사에서 바이트·UTC가 모두 맞더라도 정제본 참조 문자열이 실제 파일에서 정확한 행을 가리키는지와 익명화 전후 IP·URI 대응 여부는 **별도로 사람이 검증해야 한다**. 검증하는 과정에서 원본·정제본·Manifest를 Git에 게시하면 안 된다.

### 3.4 반환 상태와 처리 기준

| 결과 상태 | 의미 |
| --- | --- |
| `CANDIDATES_FOUND_NOT_SOURCE_VERIFIED` | 지정 UTC와 요청 특징 3건 발견. 출처와 Manifest 연계는 아직 미검증 |
| `BYTE_BINDING_MATCH_NOT_AUTHENTICATED` | **제출한 Sidecar의** Archive/행/레코드 Hash·UTC 일치. AWS 원본 진위와 정제본 대응은 추가 확인 |
| `REQUIRES_REVIEW` | 개수, 요청 분류, Timestamp, Hash, 행 위치 등이 불일치(종료 코드 2) |
| 실행 실패 | 파일 누락, 형식 오류 등(종료 코드 1) |

원본 보존본이 유실됐다면 `MISSING_ORIGINAL / UNVERIFIED`로 남겨야 하며, 10월 31일 파일을 10월 24일 파일명으로 변경하여 맞추거나 Manifest를 조용히 재작성해서는 안 된다.

## 4. 백엔드 담당자에게 인계할 데이터

검증 후 전달할 기록은 (1) WEB-001의 실제 실험 UTC, (2) 원본 Archive 식별자·SHA-256, (3) 3개 원본 레코드의 행 번호·UTC·해시, (4) 최초 Manifest와 차이, (5) 정제본 Source ID/Locator와 Event ID 매핑, (6) 원본 보관/검토 일시와 담당자, (7) 미확인 사항이다. 민감 원본과 치환 표는 보안이 보장된 별도 공간에 둔다.

이 정보가 확인돼야 **실제 WEB-001 → 정제 Event → raw_ref → Evidence API**까지 증거 연결을 검증했다고 말할 수 있다. PR #58을 다시 개발하거나 기존 Event ID를 임의로 변경할 필요는 아직 확인되지 않았다.

## 5. 앞으로 모든 Lab Run에 적용할 재발 방지 정책

정제 전에 원본 파일의 변경 불가 사본과 SHA-256을 보존하고, 추출 시 원본 Archive ID/행 번호/Raw Record Hash를 확보한다. 정제한 파일명·행 번호와의 대응표를 **같은 작업에서** 생성한다. 외부 공개용 문서에는 비공개 위치와 원본 데이터를 넣지 않고, 실험자가 실제 날짜·정제한 날짜·검증한 날짜를 각각 구분한다. 이후 같은 `eve.json.2.gz` 이름이라도 SHA-256이 바뀌면 다른 원본으로 취급한다.

실제 단일 Run 검증과 관련 없는 RECON/WEB/OUTBOUND 개별 실험을 같은 Incident로 합치지 않는다. 외부 자료의 해시 일치가 진정한 공격 성공이나 원본의 서명·진위를 입증하지는 못한다.

## 6. 독립적인 합성 테스트

```bash
python3 -m unittest discover -s docs/evidence/tests -p 'test_*.py' -v
```

테스트는 임시 폴더 안에 가공된 `eve.json.2.gz`를 만들고, 회전한 같은 파일명·바뀐 레코드·잘못된 행 번호·기존 해시 없는 Manifest 등을 검사한다. AWS·Kali·운영 DB·실제 WEB-001 원본에는 접근하지 않는다.

**실제 원본 추적성 완료 조건:** 원본 Archive 보존/진위 검토 + 당시 3개 레코드의 Hash/UTC/행 일치 + 최초 Manifest와 새 Sidecar 대조 + 정제본까지의 담당자 검토. 어느 단계라도 실패/미검증이면 상태를 미완료로 유지한다.
