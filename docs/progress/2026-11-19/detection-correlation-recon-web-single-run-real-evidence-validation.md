# Development Log — 2026-11-19 단일 RECON-WEB 실측 증거·탐지·상관분석 검증

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-19 (KST; 실습 트래픽 생성은 2026-11-18 UTC) |
| Author | L_kkkxn |
| Work Area | Detection / Correlation · Telemetry / Lab 증거 검토 |
| Task | 하나의 실제 Lab Run에서 Network Recon → DVWA SQLi 시험을 연속 수행하고 원본 보존·Source Binding·DET-001/DET-002·Verified-Run Correlation을 재현 검증 |
| Status | Completed (동일 Run의 `candidate_recon_precedes_web` 생성·검증 범위에 한함; Incident·DB/API/UI·전체 Scenario B 미검증) |
| Related Issue | N/A |
| Related PR / Commit | [PR #68](https://github.com/psalms5110/2026-fall-semester-capstone/pull/68) |
| Experiment Run ID | `RECON-WEB-20261118T092900Z` |
| Evidence scope | 팀이 통제하는 AWS Ubuntu/DVWA·Nginx·Suricata 및 Kali/Tailscale 실습 환경 |
| Verification level | Lab 실험 담당자(Operator) 원본 검토·승인. 독립된 제3자 감사 또는 CI 실측 재현 아님 |

> 이 문서의 `Completed`는 **실측 단일 Run의 Recon → Web 연관 후보 1건 생성과 해당 입력 증거의 검증**을 뜻한다. 실제 침해·SQL 데이터 추출·Attack Path·Incident의 생성이나 저장을 뜻하지 않는다.

## 2. Objective

기존 개발 단계에는 서로 다른 날짜·목적으로 수행한 `RECON-001`과 `WEB-001`, 합성 입력에 대한 DET-001/DET-002 및 `correlate_recon_web()` 검증이 있었다. 그러나 서로 독립적인 두 실험을 같은 공격 실행으로 묶으면 실제 사건 관계를 잘못 만들어 낼 수 있으므로, 기존 자료를 병합하는 대신 **새 단일 Run의 실제 관측 증거**를 확보하는 것이 필요했다.

이번 실험은 기존 프로그램을 변경하지 않고 아래 조건을 검증하는 것을 목표로 했다.

1. 동일 Lab 클라이언트·서버에 대해 제한된 TCP 포트 검사 후 DVWA SQL Injection 시험 요청을 실행한다.
2. 두 단계 사이의 수행 기록, 출발지·목적지 식별자와 UTC 시계를 확인한다.
3. Nginx Access Log 및 Suricata EVE JSON의 기준점 이후 데이터를 비공개 보존하고 SHA-256 및 원본 Record Locator를 확보한다.
4. 정제·익명화한 동일 Run의 증거만 Common Event v0.1.0으로 변환하고 DET-001/DET-002 결과를 실제 규칙으로 재생성한다.
5. Operator의 원본·매핑·시간 검토 이후에만 `verified_run` Manifest를 승인하고, 기존 `run_preflight` 및 `correlate_recon_web()`로 `inferred` 연관 후보를 생성한다.
6. 결과를 Git 저장소 밖에 보존하며 공개 문서에는 집계값, 알고리즘 계약, 검증 범위와 한계만 기록한다.

## 3. Environment, Execution & Work Performed

### 3.1 환경과 입력 경계

| Component | 실제 역할 | 관측 또는 주의 사항 |
| --- | --- | --- |
| Kali Linux | 제한된 Nmap `-sT` 검사 및 인증된 Chrome의 DVWA 실습 요청 | 실제 클라이언트 Tailscale 주소는 비공개 매핑에 보존 |
| AWS Ubuntu | 팀 통제 Lab 서버 | 서비스/로그 변경 없이 기존 환경 사용 |
| Nginx | Reverse Proxy 및 HTTP Access Log | 요청 URI·시각·클라이언트 관측. Common Event의 `dst_ip`를 추정해 채우지 않음 |
| DVWA Docker | 의도적으로 취약한 실습 대상 | 기존 계정으로 인증, Security Level `Low`; 실습 목적의 SQL 구문 오류 관측 |
| Suricata | TCP Flow 및 HTTP EVE JSON | Flow Timestamp와 실제 포트 검사 시작 시각을 구분 |
| Tailscale | Kali↔AWS 실습 네트워크 | 실제 주소를 공개 문서에 기록하지 않음 |
| Backend | 파일 Parser/Normalizer 및 결정적 Event ID | 기존 `ingest_suricata_file()`·`ingest_nginx_file()` 사용 |
| Detection / Correlation | DET-001, DET-002, Verified-Run Preflight, Recon-Web 게이트 | 기존 코드 재사용; 이번 단계의 소스 코드·DB 스키마 변경 없음 |

실험 대상은 팀이 통제하는 AWS/DVWA로 한정했다. 실제 IP는 공개 문서 및 Git 커밋에서 제외하고, 정제본에는 문서용 예약 주소 `192.0.2.10`(Kali) 및 `192.0.2.20`(AWS)을 사용했다. 이 값은 익명화 후의 식별자이며 실제 패킷 주소가 아니다.

### 3.2 사전 확인과 이전 실행의 분리

실험 이전에 AWS Nginx → DVWA 경로와 Kali → AWS HTTP 통신이 정상 동작하고, Nginx Access Log 및 Suricata EVE JSON 양쪽에 HTTP 요청이 기록됨을 확인했다. AWS에서는 Nginx·Suricata·Docker 서비스와 UTC/NTP 상태를 점검했다.

먼저 준비한 `RECON-WEB-20261118T082941Z`는 Nmap 측정 및 Suricata 4포트 후보 확인까지 진행됐으나, Web 요청 전 DVWA 인증 필요 여부를 점검하는 과정에서 약 1,335초가 경과하고 미인증 `curl`이 HTTP 302를 반환했다. 이 준비성 실험의 Recon 증거를 새 실험의 Web 증거와 합치지 않았다.

이후 Chrome에서 DVWA에 로그인하고 Security Level `Low` 및 `/vulnerabilities/sqli/` 페이지 접근을 확인한 다음, 별도의 `RECON-WEB-20261118T092900Z`를 생성해 두 단계 트래픽을 연속 수행했다. 브라우저의 로그인 Cookie가 `curl`에 자동 공유된다고 가정하지 않았으며, 실제 Web 단계는 인증된 브라우저에서 요청했다.

### 3.3 단일 Run의 로그 기준점과 Network Recon

AWS 비공개 경로에 Run별 Nginx·Suricata 로그 기준점(`inode`·`device`·`bytes`·`mtime_epoch` 및 UTC)을 기록했다. 기준점이 없는 기존 회전 로그의 행을 새 Run에 임의로 귀속시키지 않았다.

Kali에서는 팀 AWS Tailscale 주소를 검증한 후 다음과 같은 범위의 Nmap 명령을 실행했다(실제 주소는 표기하지 않음).

```bash
# 통제된 팀 Lab에서 실제 사용한 검사 옵션
nmap -sT -Pn -n \
  -p 22,80,443,8000 \
  --max-rate 10 \
  --host-timeout 120s \
  --reason \
  -oN "<PRIVATE_RUN_DIR>/recon-nmap.txt" \
  "<AUTHORIZED_AWS_TAILSCALE_IP>"
```

시작·종료 시각을 Kali 비공개 파일에 UTC로 기록했다. 스캔 이후 Suricata Flow의 보고 지연을 고려해 75초 간격을 둔 뒤 Web 요청을 실행했다. 검사 완료 메시지만으로 DET-001 성공을 확정하지 않고 실제 Suricata Flow를 따로 대조했다.

### 3.4 인증된 DVWA Web 단계

기존 로그인된 Chrome에서 다음 형태의 HTTP GET을 1회 전송했다.

```text
/vulnerabilities/sqli/?id=1%27&Submit=Submit&lab_run=RECON-WEB-20261118T092900Z
```

`id=1'` 입력에 대해 DVWA Low의 PHP 처리 경로(`/var/www/html/vulnerabilities/sqli/source/low.php` 11행)에서 MariaDB SQL 구문 오류가 브라우저에 표시됐다. 이것은 실습 요청이 애플리케이션에 도달했고 구문 오류가 관측됐다는 근거이며, 데이터 추출·변조·권한 획득·침해 성공의 증거가 아니다.

`lab_run` Query 값은 동일 Run의 HTTP 요청을 구별하기 위한 시험 마커다. Nginx·Suricata HTTP 기록에서 이 마커를 각각 1건 확인했다.

### 3.5 AWS 원본 스냅샷 보존

AWS 기준점 이후 `/var/log/nginx/access.log` 및 `/var/log/suricata/eve.json`의 바이트 범위를 **읽기 전용**으로 추출해 Run 외부 비공개 경로에 스냅샷을 생성했다. 스냅샷 `source-snapshots.json`에는 각 소스의 시작/종료 바이트 오프셋, 복사 길이, 스냅샷 SHA-256을 저장했다. 원본 활성 로그의 inode·device를 기준점과 비교해 회전·절단 가능성을 검사했으며, 확인 당시 두 소스 모두 식별 검사를 통과했다.

- Nginx: Run 식별자 포함 HTTP 요청 1건
- Suricata: Run 식별자 포함 `http` 1건 및 `fileinfo` 1건
- Suricata TCP Flow: 기준점 이후 지정 포트에 대한 미필터링 기록 8건

위 8건은 이 Run의 Recon으로 확정된 건수가 아니다. 실제 Kali/AWS 출발지·목적지, 포트, `flow.start` 또는 로그 시각, Kali Nmap 실행 구간으로 필터링한 결과 **Scan-bound TCP Flow 5건**을 얻었다. 이 가운데 서로 다른 목적지 포트·Flow ID 4건이 60초 시간창의 후보 조건을 만족했다.

`fileinfo`는 네트워크 메타데이터로 취급했으며 호스트에 새 파일이 생성됐다는 증거로 사용하지 않았다.

### 3.6 정제본·Source Binding 생성 및 Kali 전송

보존된 스냅샷에서 실제 Run 조건을 만족한 Suricata Flow 5건·HTTP 1건, Nginx HTTP 1건을 추출했다. 각 레코드는 정제본의 행 위치와 스냅샷의 원본 행·바이트 오프셋·원본 레코드 SHA-256·스냅샷 SHA-256을 연결하는 비공개 Binding을 남겼다.

| AWS 비공개 산출물 | 건수 / 역할 |
| --- | --- |
| `processed/recon-web-suricata.jsonl` | Flow 5 + HTTP 1 = 총 6건 |
| `processed/recon-web-nginx.log` | SQLi 실습 HTTP 1건 |
| `processed/source-binding.private.jsonl` | 원본 ↔ 정제본 대응 7건 |
| `processed/identity-map.private.json` | 실제 IP ↔ 문서용 IP 대응. 공개 금지 |
| `processed/processed.sha256` | 정제본·Binding·매핑 파일 해시 목록 |
| `source-snapshots.json` 및 `*-since-baseline.raw` | 원본 스냅샷 범위·해시 및 보존된 원본 바이트 |

Kali의 Git 저장소 밖 같은 Run 경로로 정제본을 전송했다. `sha256sum -c processed.sha256` 검증은 4개 대상 파일 모두 `OK`였고, 스냅샷 원본의 지정 행·바이트 위치·개별 원본 SHA-256과 정제본 SHA-256을 재검사한 결과 `Original Record Binding: PASS (7/7)`을 확인했다.

### 3.7 Common Event 정규화 및 DET-001 / DET-002 실행

기존 [파일 Ingestion](../../../backend/app/ingestion/pipeline.py)으로 정제본을 Common Event v0.1.0으로 변환했다. `source_id`는 Run ID·소스 종류·보존 스냅샷 해시 접두부를 사용해 소스별로 고정했고, Event ID는 기존 `generate_event_id(source_id, line:N)` 계약을 유지했다. `raw_ref.record_locator`는 정제 파일의 `파일명#L행번호` 형식이며 원본 스냅샷의 오프셋·Record SHA-256은 별도 비공개 Binding에서 연결한다. 두 좌표를 동일한 것으로 오인하지 않았다.

| Normalized Source | Common Event | Normalization Error |
| --- | ---: | ---: |
| Suricata | 6 | 0 |
| Nginx | 1 | 0 |
| 합계 | **7** | **0** |

기존 [DET-001](../../../detection-correlation/detection_engine/recon.py)의 기본값(서로 다른 TCP 목적지 포트 4개, 60초, 서로 다른 Flow ID, 같은 소스 구획·출발지·목적지)으로 **Detection 1건**, 지원 Event 4건을 얻었다.

기존 [DET-002](../../../detection-correlation/detection_engine/rules.py)를 7개 Event에 적용해 **Detection 2건**을 얻었다. 이는 Nginx HTTP Event 1건과 Suricata HTTP Event 1건에 대한 각 센서별 판정으로, 서로 다른 공격 시도 두 건이 아니다. `assessment=suspicious_activity`는 SQLi 성공 판정이 아니다.

결과는 Kali 비공개 `results/recon-web-events.jsonl` (7), `results/recon-web-detections.jsonl` (3), `results/results.sha256`에 저장했다. 파일 재읽기 및 해시 확인, Event ID·Locator·Source Binding 일치, Event 7/7 재생성 및 Detection 3/3 재생성 비교를 통과했다. Detection의 실행 시점 메타데이터 `detected_at`은 달라질 수 있으므로 결정성 비교에서 제외하고 나머지 필드를 검증했다.

### 3.8 시간·식별자 검토 및 검증된 Run Manifest

실제 원본과 정제본을 연결하는 검토에서 다음 결과를 얻었다.

- AWS 스냅샷 무결성: 2/2 PASS
- 원본 레코드와 정제본 Source Binding: 7/7 PASS
- 실제 Kali/AWS 주소와 문서용 IP 매핑: PASS (비공개 대응 정보 이용)
- Nginx와 Suricata HTTP 관측 시각 차이: **0.859초**
- DET-001 근거 Flow 중 마지막 관측 시각 → Suricata Web HTTP 관측 시각: **53.999초**
- Recon → Web 허용 시간창: **0~1,800초**, 관측 순서 PASS

단, Flow Timestamp는 Suricata 보고 시점을 반영할 수 있고, 센서 간 `0.859초`는 해당 HTTP 요청의 관측 시각 차이이지 모든 센서의 절대 시계 오차에 대한 정밀 측정은 아니다.

이후 실험 담당자가 위 AWS 원본 검토 결과를 확인한 것으로 명시하고, Kali에서 `APPROVE`를 직접 입력해 비공개 `verification/source-review.json`과 `verification/verified-run.json`을 생성했다. Manifest는 `schema_version=0.1.0`, Run ID, Event ID 7건, 검토 파일의 SHA-256 참조 및 `identity_mapping_checked=true` / `clock_alignment_checked=true`를 포함한다.

승인 자료의 `review_type=lab_operator_review`는 담당자 검토 진술이다. `true` 플래그나 파일 해시만으로 GitHub 코드가 실험의 실제 진위·최초 수집 이력 또는 제3자 독립 인증을 자동 증명한 것은 아니다.

### 3.9 구조적 Preflight 및 실측 Recon → Web Correlation

기존 [`preflight_run_evidence()`](../../../detection-correlation/detection_engine/run_preflight.py)로 Manifest Event 범위·참조·실제 탐지의 내부 일관성을 검사했다. 상태는 `structural_preflight_only`이고, 이 모듈은 `external_run_review_verified_by_code=false`를 반환하도록 설계되어 있다.

이어 [`correlate_recon_web()`](../../../detection-correlation/detection_engine/recon_web.py)에 동일 Run의 Event 7건·Detection 3건·Operator 승인 Manifest를 입력했다.

| Output | 실제 결과 |
| --- | --- |
| `recon_web_candidate_count` | 1 |
| `relation_type` | `candidate_recon_precedes_web` |
| `evidence_kind` | `inferred` |
| Correlation 지원 Detection | DET-001 1건 + Suricata DET-002 1건 |
| Correlation 지원 Event | Suricata TCP Flow 4건 + Suricata HTTP 1건 |
| Nginx DET-002 | 유효한 별도 관측이지만 Nginx Common Event의 목적지 IP 부재로 Recon-Web 연결 대상에서는 제외 |
| Incident 생성 | **NO** |

상관분석의 결과는 **네트워크 정찰 관측 이후 같은 출발지·목적지의 Web 의심 요청이 관측된 단일 연관 후보**다. 인과관계·악성 의도·SQLi 성공·사고 발생을 증명하지 않는다. `Reason ID`와 비공개 `Event/Detection ID` 원문은 공개 문서에 넣지 않았다.

저장된 출력은 Kali 비공개 `verification/` 아래 `source-review.json`, `verified-run.json`, `preflight-result.json`, `correlation-candidates.jsonl` 및 `verification.sha256`로 구분해 보존했다.

## 4. Verification & Results

아래는 사용자가 Kali/AWS 실습 터미널에서 직접 실행하여 전달한 출력에 근거한다. 본 문서 PR을 제출했다는 사실이나 GitHub CI로 비공개 실측 Run을 다시 실행했다는 주장이 아니다.

| Check | Method / Evidence | Result |
| --- | --- | --- |
| 실습 대상·수집 경로 사전 검증 | SSH/Tailscale, Nginx·DVWA, Suricata HTTP 수집 확인 | Passed |
| 신규 동일 Run 경계 | `RECON-WEB-20261118T092900Z`의 기준점·시작/종료 기록·Web 마커 확인 | Passed (별도 준비 Run과 미혼합) |
| 원본 스냅샷 무결성 | 두 소스의 파일 identity 및 보존 스냅샷 SHA-256 확인 | 2/2 PASS |
| 기준점 이후 HTTP | Nginx 1건 + Suricata HTTP 1건, 동일 Run 마커 | 2/2 PASS |
| Recon Flow 선별 | 출발지/목적지 및 실행 시간에 부합한 Suricata TCP Flow | 5건 |
| DET-001 고유 포트 근거 | 서로 다른 4개 목적지 포트·Flow ID / 60초 내 | PASS |
| 정제 소스 및 결합 자료 | Suricata 6, Nginx 1, Binding 7, IP 대응 | PASS |
| 원본 Record ↔ 정제 연결 | 스냅샷 행·바이트 위치·Record SHA-256·정제 SHA-256 재검사 | 7/7 PASS |
| 전송·저장 해시 | `processed.sha256`·`results.sha256`의 지정 파일 검사 | 각 파일 OK |
| Ingestion | Common Event 7건, 정규화 오류 0 | PASS |
| DET-001 실측 | 기본 4포트/60초 Rule, Event 참조 4건 | 1건 PASS |
| DET-002 실측 | Nginx/Suricata 동일 SQLi 요청의 센서별 Detection | 2건 PASS |
| Event/Detection 재생성 | 기존 Backend 및 Detection 엔진으로 전체 필드/결과 비교 (`detected_at` 제외) | 7/7 · 3/3 PASS |
| 센서 시간 일치 검토 | 동일 HTTP 요청의 Nginx/Suricata UTC 관측 시각 | 0.859초 차이 |
| Recon→Web 순서 | 마지막 지원 Flow Event → Suricata HTTP | 53.999초, 1,800초 이내 |
| 단일 Run Operator 검토 | 원본 검토 결과에 근거한 `APPROVE` 및 개인 참조 기록 | Approved (담당자 진술) |
| 구조적 Run Preflight | `preflight_run_evidence()` | PASS (`structural_preflight_only`) |
| 실제 Recon-Web Correlation | `correlate_recon_web()` | **후보 1건, `inferred`** |
| Incident Candidate 생성·저장 | 이번 실측 Run에서 호출·저장하지 않음 | Not Tested / No Incident Created |
| PostgreSQL / FastAPI / React | 이번 Run의 실측 결과 적재·조회·화면 확인 | Not Tested |
| Host / Outbound 및 전체 Scenario B | 별도 Host/Outbound 원본 또는 Attack Path 연결 | Not Tested |
| 오탐/미탐·Precision/Recall/F1 | 정상·잡음 대조 데이터셋 및 통계 평가 | Not Tested |

실제 최종 확인 메시지:

```text
=== RECON-WEB CORRELATION RESULT ===
Operator Review: APPROVED
Run ID: RECON-WEB-20261118T092900Z
Event Regeneration: PASS (7/7)
Detection Regeneration: PASS (3/3)
Structural Preflight: PASS
DET-001: 1
DET-002: 2
Recon-to-Web Gap: 53.999 seconds
Correlation Candidates: 1
Relation: candidate_recon_precedes_web
Evidence Kind: inferred
Incident Created: NO
Verification Files: SAVED PRIVATELY
Final Status: CORRELATION_CANDIDATE_VERIFIED
```

## 5. Deliverables & Reproduction

### 5.1 기존 저장소 코드 (변경 없음)

- [Suricata/Nginx 파일 Ingestion](../../../backend/app/ingestion/pipeline.py)
- [Common Event Normalizer](../../../backend/app/normalizers/common_event.py)
- [결정적 Event ID](../../../backend/app/ingestion/event_identity.py)
- [DET-001 TCP Fan-out](../../../detection-correlation/detection_engine/recon.py)
- [DET-002 DVWA SQLi 시험 규칙](../../../detection-correlation/detection_engine/rules.py)
- [Verified-Run Preflight](../../../detection-correlation/detection_engine/run_preflight.py)
- [Recon → Web Correlation Gate](../../../detection-correlation/detection_engine/recon_web.py)

### 5.2 비공개 실측 산출물 (Git 미포함)

- AWS: `~/capstone-private/recon-web/RECON-WEB-20261118T092900Z/` — 기준점, 원본 스냅샷, Source Snapshot Manifest, 정제본 및 실제 IP 매핑
- Kali: 같은 Run ID의 `processed/`(전송·해시 검증), `results/`(Common Event 7·Detection 3), `verification/`(Operator Review·Manifest·Preflight·Correlation 후보 1 및 SHA-256)
- 비공개 `run-id.txt`, Kali `recon-start-utc.txt`/`recon-end-utc.txt`, Nmap 결과 및 Web 요청 URI 식별자

정제본은 IP를 문서용 주소로 바꿨지만, 실습 URI나 원본 레코드 연결 정보가 남아 있으므로 검토 없이 Git에 커밋하지 않는다. 실제 IP·Session/Cookie·개인키·비밀번호·Raw Snapshot 및 비공개 Mapping은 공개 PR에 포함하지 않았다.

### 5.3 재읽기·구조 검증 명령 (기존 개인 환경 전제)

```bash
cd ~/Projects/2026-fall-semester-capstone
RUN_DIR="$HOME/capstone-private/recon-web/RECON-WEB-20261118T092900Z"

(cd "$RUN_DIR/processed" && sha256sum -c processed.sha256)
(cd "$RUN_DIR/results" && sha256sum -c results.sha256)
(cd "$RUN_DIR/verification" && sha256sum -c verification.sha256)

PYTHONPATH=detection-correlation python3 -m detection_engine.run_preflight \
  --events "$RUN_DIR/results/recon-web-events.jsonl" \
  --detections "$RUN_DIR/results/recon-web-detections.jsonl" \
  --verified-run "$RUN_DIR/verification/verified-run.json"
```

위 명령은 저장된 개인 파일을 읽고 구조적 검사를 재실행할 수 있다. 원본 AWS 스냅샷의 개별 Record까지 재검사하는 절차를 대신하거나 Manifest의 실제 Lab 진위를 독립 검증하는 명령은 아니다. 최종 승인·Correlation 검증은 당시 사용자가 수행한 일회성 Python 실행과 저장된 결과에 근거한다.

## 6. Issues, Resolutions & Limitations

### 6.1 실행 중 발생한 문제와 처리

| Issue / Observation | Diagnosis | Resolution / Impact |
| --- | --- | --- |
| SSH를 포함한 Here-document 실행에서 화면 출력 정지 | SSH가 표준 입력을 소비하거나 인증을 기다릴 가능성 | `ssh -n`으로 원격 주소 조회를 분리하고 스캔을 단계적으로 실행; 기존 준비 Run을 재사용하지 않음 |
| 미인증 `curl`의 DVWA 실습 경로 HTTP 302 | Browser Session이 curl에 공유되지 않음 | Chrome에서 인증·Security `Low` 확인 후 새 Run의 Web 요청 실행 |
| 준비 Run의 Recon 이후 1,335초 경과 | 상관분석 기본 1,800초 창에 근접 | 별도 신규 Run으로 Recon → Web 연속 수행; 이전 Run과 데이터 미혼합 |
| AWS SSH `Connection reset by peer` / `Broken pipe` | 원인 미확정; 당시 원본 스냅샷 보존 완료 출력은 수신됨 | Kali 보존된 파일과 Source Binding·Detection 해시 재확인; 재실험·삭제·재수집 없이 진행 |
| Python Here-document 내 `input()` 호출 시 `EOFError` | 표준 입력이 스크립트 소스로 소비돼 승인 문자열을 읽을 수 없음 | Bash `read ... < /dev/tty`로 승인을 받은 뒤 별도 Python 실행. 최초 실패에서 Manifest 생성 전 종료 |
| 단일 Run 검토와 자동 인증 혼동 위험 | Manifest `true`는 외부 검토 결과의 주장 | 승인 유형을 `lab_operator_review`로 명시; 구조적 Preflight와 독립 검증 구별 |

### 6.2 검증 범위의 한계

1. **상관관계와 인과관계 구분:** 동일 Run의 목적지·출발지·시간 순서 조건을 통과했어도 정찰 때문에 웹 요청이 발생했다는 인과관계 또는 실제 침해 성공을 입증하지 않는다. 결과는 `evidence_kind=inferred`의 후보 1건이다.
2. **기준점 기반 보존:** 스냅샷 해시는 수집 당시의 기준점 이후 추출 바이트의 무결성을 확인한다. 실험 시작 이전 전체 로그 역사나 최초 센서 기록의 독립적 연속 보관을 소급 인증하지 않는다.
3. **Operator 검토의 한계:** 원본/익명화 매핑/시간 검토는 실험 담당자 실행 출력·승인에 근거한다. 별도 제3자 감사, 센서 Clock의 독립적인 절대 오차 측정은 없었다.
4. **Nginx 목적지 IP:** Common Event에서는 Nginx가 직접 관측하지 못한 목적지 IP를 임의로 채우지 않았다. Recon-Web 관계 후보는 Suricata DET-002를 사용하며, 별도의 Nginx DET-002는 동일 요청의 보조 관측으로 남긴다.
5. **규칙 일반화 미검증:** DET-001 4포트/60초, Recon-Web 1,800초와 DET-002 작은따옴표 검출은 초기 Lab 규칙이다. 정상 관리자의 포트 점검이나 우연히 근접한 HTTP 요청에 대한 오탐률을 산정하지 않았다.
6. **실제 Incident/Backend 통합 미검증:** 이번 결과를 `reconstruct_recon_web_incident()`, PostgreSQL, FastAPI, React Timeline에 연결해 저장·조회·표시하지 않았다. 과거 WEB-001의 독립적인 UI/API 성공을 이번 Run의 성공으로 이전하지 않았다.
7. **Scenario B 범위 제한:** Host(auditd)·Outbound Flow 및 Attack Path는 별도 실제 증거와 검증이 필요하다. `Incident Created: NO`를 그대로 유지한다.

## 7. Next Steps & Dependencies

1. 본 실측 Run을 지원하는 Event 7건·Detection 3건·Correlation Reason 1건의 참조가 기존 [Incident Candidate 모델](../../specs/incident-model.md) 및 [Reason Handoff 계약](../../correlation/recon-web-handoff.md)에 어떻게 전달되는지 **비공개 데이터 기반 읽기/재생 검증**을 실시한다. Incident 생성 여부·상태는 결과를 확인한 후에만 기록한다.
2. Backend 담당자와 `evidence_kind`, `relation_type`, `matching_criteria`, `limitations`를 현재 Result Repository가 어느 수준까지 보존하는지 협의한다. 현재 Reason 구조에 없는 필드를 임의로 DB에 추가하지 않는다.
3. 격리된 PostgreSQL·FastAPI·React Preview에 이번 Run의 Event/Detection/Reason/Incident 후보를 연결해 저장·조회·Timeline E2E를 별도 검증한다. WEB-001 테스트 데이터 및 타 프로젝트 CyberTrend 환경을 변경하지 않는다.
4. 정상·잡음 Flow 및 복수의 유사한 Web 요청을 같은 Run에서 실행해 우연한 시간 근접·1:N 관계·오탐 반례를 점검한다. Precision/Recall/F1은 검증된 Ground Truth와 충분한 표본을 확보한 뒤 평가한다.
5. Lab과 함께 Host 및 Outbound 단계의 원본·시계·식별자 검토를 추가해 전체 Scenario B 확장 여부를 검토한다. 현시점에 완료된 것처럼 표기하지 않는다.

## 8. References

- [개별 RECON-001의 원본 검증 기록](../2026-11-18/detection-correlation-recon001-real-evidence-validation.md)
- [기존 WEB-001 실측 결과의 DB/API 통합 기록](../2026-11-17/detection-correlation-web001-result-api-integration.md)
- [기존 실험의 독립 Run 경계](../../../lab/scenarios/kali-validation-2026-10-25/README.md)
- [DET-001 규칙·상태](../../detection/recon-det001.md)
- [Common Event Schema v0.1.0](../../specs/common-event-schema.md)
- [단일 Run Evidence Preflight](../../correlation/run-evidence-preflight.md)
- [Recon-Web Evidence Gate](../../correlation/recon-web-evidence-gate.md)
- [Recon-Web Reason Handoff](../../correlation/recon-web-handoff.md)
- [개발 진행 Index](../README.md)
