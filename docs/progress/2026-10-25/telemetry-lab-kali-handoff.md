# Kali 실습 인계 및 미완료 작업 — 2026-10-25

> 실습 실행 담당자: L_kkkxn / Lab 담당 영역에 대한 지원. 이 문서는 **완료 확인**과 **아직 해야 할 작업**을 구별하는 체크리스트다. Lab 소유의 기존 문서와 서버 설정을 임의로 변경하라는 지시가 아니다. 필요한 경우 담당자·팀장 합의 후 작업한다.

## 1. 지금 즉시 보존할 증거 — Telemetry / Lab

- [ ] AWS 원본 Nginx/Suricata 로그가 아직 남아 있는지 **먼저 확인**. 로그 회전·덮어쓰기로 사라지기 전에 접근 제한된 비공개 보관 위치에 실험 시간대 사본 생성. 원본 로그 전체는 Git 저장소에 올리지 않음.
- [ ] 로컬 Kali 실험 폴더 `~/capstone-lab-runs/20261024T164425Z/` 내 실제 존재 파일 점검. 최초 실패 로그와 정상 재실행 로그를 구별. 로컬 파일은 Git에 통째로 추가하지 않음.
- [ ] 원본 파일 이름, 대상 서버, UTC 시간 범위, 추출 명령/기준, 담당자, SHA-256 해시(선택, 내부용), 파일 개수/크기 등 Provenance 기록.
- [ ] 수신기 `python3 -m http.server` 실행이 남아 있다면 종료(실습 터미널 Ctrl+C). DVWA는 실습 전용 보안 상태를 유지하되 외부 인터넷 노출이 없는지 확인.

## 2. 실험별 로그 수집과 최종 Ground Truth — Telemetry / Lab

| ID | 조회 키 및 UTC 시간 | 확인된 원본 사실 | 필요한 파일/검증 |
| --- | --- | --- | --- |
| NOISE-001 | `noise_id=NOISE-001-`, 정상 재실행 시각은 로컬 기록 참조 | Nginx 10 / EVE http 10, alert 10, fileinfo 5 | Nginx·EVE 샘플 및 GET 10개 개별 GT 행; 요청별 일치·Alert SID 분석 |
| RECON-001 | 2026-10-24 17:28:45–17:30 UTC / 22,80,443,8000 | Nmap open 22/80, closed 443/8000; EVE flow 4 | Flow 시작·종료 시각, 각 연결 상태 및 Nmap 대응, GT 행/시나리오 메타 |
| WEB-001 | 17:47 UTC / `/vulnerabilities/sqli/` | 정상 `1`, 시험 `1'`, SQL syntax error 화면 | Nginx·EVE HTTP 3건, 최종 시도 라벨 `attempt`(데이터 탈취 아님), 화면 증거 위치 |
| WEB-002 | 18:03–18:05 UTC / `/vulnerabilities/exec/` | GET 1 POST 2; `www-data` 명령 실행 화면 | Nginx·EVE HTTP, 앱 실행 증거, POST body 미관측 표시, auditd 후속 |
| OUTBOUND-001 | 18:40–18:44 UTC / 포트 8765, `scenario=OUTBOUND-001-DVWA` | 수신 HTTP 200, EVE http 1 flow 1 | Kali receiver 증거 + EVE 샘플, 앱발 통신과 호스트 직접 테스트 구분 |

### 익명화 및 데이터 품질 게이트

- [ ] 실제 클라이언트·서버 Tailscale IP가 같은 가명으로 모든 소스에서 일관되게 바뀌었는가? BASE-001의 문서용 주소 `192.0.2.10` (client) / `192.0.2.20` (server) 참조. 기타 내부 주소는 맵핑표를 비공개로 관리.
- [ ] Nginx `Session:"..."`, Cookie/PHPSESSID, Authorization, 토큰, 암호, 계정/사람 정보, 내부 시스템 정보 등 유출 점검 완료? Session은 `REDACTED` 처리.
- [ ] JSONL 파싱 성공? Nginx 레코드 수·Suricata event_type별 수·Ground Truth 행 수가 의미상 일치하는지 검사했나? EVE 총 이벤트 수는 HTTP 요청 수와 같을 필요가 없음.
- [ ] UTC 원본/변환 방식이 문서화되었나? Flow `timestamp`와 `flow.start/end` 구별했나?
- [ ] `flow_id`를 유일한 HTTP 요청 ID로 사용하지 않나? `fileinfo`를 호스트 파일 생성으로 오판하지 않나?
- [ ] 정상 행동에서 관측된 SID 2221036 원인 규칙/응답 헤더를 확인했나? 결론 미확정이라면 `unknown`으로 표기.
- [ ] 실험 시작·종료, Target, 계정 타입, DVWA Level, 실행 순서, 예상/관측 소스, 실제 성공/실패, 누락 데이터를 Ground Truth에 기록했나?
- [ ] GitHub 커밋 전 민감정보 스캔과 `git diff --cached`를 직접 확인했나?

### Ground Truth 작성 원칙

기존 `lab/scenarios/baseline/ground-truth.csv`의 열(`scenario_id,timestamp_utc,action,label,http_method,request_path,expected_sources,note`)을 우선 비교하고, 새로운 열(`stage`, `actual_result`, `evidence_ref`)이 필요하면 Backend/Detection과 합의 후 확장한다. 이번 `observation-summary.csv`의 집계 건수만으로 요청별 GT를 자동 생성해서는 안 된다.

- NOISE-001: 반복 정상 GET 10개는 실행 사실에 따라 `noise` 또는 합의된 benign 라벨로 작성. 규칙이 Alert를 냈다고 `attack`으로 바꾸지 않음.
- RECON-001: 4개 포트의 테스트 행위와 4개 Flow는 서로 다른 관측 단위. 구분된 증거 참조를 기재.
- WEB-001: `1`은 정상, `1'`은 SQL Injection **시도**. SQL error 관측과 데이터 추출 성공을 구별.
- WEB-002: `127.0.0.1; id`는 실행 결과가 확인된 명령 삽입 실습. POST body는 Access Log에 없어 `not_observed`로 표시.
- OUTBOUND-001: Ubuntu 호스트 직접 curl과 DVWA 애플리케이션의 요청을 별도 행으로 기록. 기밀 데이터 유출이 아닌 통제된 HTTP 연결.
- 실험 참여·서비스 작업이 섞인 정상 로그는 시간만 비슷하다고 공격 행위로 라벨링하지 않음.

### 안전한 원본 보존 사전 점검(조회 전용)

AWS Ubuntu에서 다음처럼 회전된 파일이 있는지 먼저 조회한다. `eve.json` 등 전체 파일을 터미널로 출력하지 않는다.

```bash
sudo ls -lh /var/log/nginx/access.log* /var/log/suricata/eve.json* 2>/dev/null
sudo auditctl -l  # 적용 중인 감사 규칙만 조회; 수정 없음
```

원본 보존 및 권한 제어 방식은 서버 관리 담당자가 정하고, 추출 후 불변 사본과 공유용 익명화 사본을 혼동하지 않도록 파일명을 분리한다. 로그가 이미 회전되어 삭제됐으면 `missing`이라고 남기고 과거 이벤트를 임의 복원하지 않는다.

### 최종 수집 산출물 (Lab 담당자에게 요청; 지금은 미검증)

```text
lab/scenarios/kali-validation-2026-10-25/
    README.md                      # 이미 작성한 개별 실험 기록
    observation-summary.csv        # 이미 확인한 집계, 최종 GT가 아님
    ground-truth.csv               # Lab 검증 후 추가 (현재 미작성)
lab/samples/nginx/
    noise-001.log                  # 익명화·검증 후 추가
    web-001.log                    # 익명화·검증 후 추가
    web-002.log                    # 익명화·검증 후 추가
lab/samples/suricata/
    noise-001.jsonl                # 익명화·검증 후 추가
    recon-001.jsonl                # 익명화·검증 후 추가
    web-001.jsonl                  # 익명화·검증 후 추가
    web-002.jsonl                  # 익명화·검증 후 추가
    outbound-001.jsonl             # 익명화·검증 후 추가
lab/samples/auditd/
    ...                            # 관련 이벤트가 실제 확인된 경우에만
```

위 이름은 **새로 제안하는 인계 대상 경로**이며, 기존 Lab 팀원의 파일 구조·샘플 네이밍 규칙과 충돌하면 회의 후 결정한다. 이 문서에 있다고 해서 현재 Git에 생성된 파일이라고 보지 않는다.

## 3. 아직 하지 않은 실험/검증 — 소유자와 완료 조건

| 항목 | 책임 영역 | 아직 필요한 이유 / 완료 조건 |
| --- | --- | --- |
| Noise 추가 패턴(로그인 실패/404/새로고침/특수문자) | Lab + 필요시 Kali 실습자 | 기존 Lab 가이드의 Noise 범위 미충족. 수행 시 새 Run ID, 별도 시간·기록 필요. |
| auditd 규칙·Host Activity 기록 | Lab / Infrastructure | `active`는 이벤트 관측 증거가 아님. Docker 내부 `www-data` 프로세스와 호스트 기록의 실제 매핑 필요. |
| OUTBOUND의 프로세스↔Flow 직접 연결 | Lab / Detection | 네트워크 이벤트는 확인, 어떤 프로세스가 소켓을 열었는지 auditd만으로 확정 안 됨. |
| 단일 연속 Scenario B (`B-001`) | Lab + Kali + Detection / 팀 합의 | 현재 실험은 별개 Run. Correlation 테스트를 위해 하나의 타임라인과 연속 인과 Evidence 확보 필요. |
| 익명화 샘플 / Ground Truth / 무결성 검사 | Lab | Backend·Detection 반복 테스트에 필요한 버전 관리된 입력 자료 미완성. |
| Schema/API v0.1 팀 리뷰 | Lab/Backend/Detection/Frontend | `docs/specs/`는 리뷰 초안. 기존 가이드와 충돌·결측 필드 확인 필요. |

## 4. 영역별 전달 사항

### Backend / Data

- BASE-001은 이미 사용 가능한 샘플. 이번 추가 Run의 익명화 샘플은 Lab 인계 후 제공 예정이므로 기다리지 않고 Nginx Parser를 먼저 개발 가능.
- Nginx HTTP 200으로 SQL 문법 오류 및 Command Injection 실행이 나타날 수 있음. HTTP status != 공격 성공 여부.
- SQLi URI에 URL 인코딩된 `%27` 존재. raw 원본 URI, 필요 시 정규화된 URI는 **별도 필드로 보존**; 중복 디코딩 주의.
- POST body는 Nginx Access Log에서 관측되지 않음. 임의 생성 금지; `null`/결측값 정책에 따라 처리.
- WEB-002 HTTP 세 이벤트가 하나의 Suricata `flow_id`를 공유. event_id·원본 로그 참조별 유일성을 확보하고 중복 제거/Join 기준 검토.
- HTTP/EVE timestamp와 Flow timestamp가 다름. 정렬 및 분석용 시간 정책 검토.
- 새 이벤트 스키마는 `docs/specs/` v0.1 **리뷰 초안** 기준. 변경 필요 시 PR 합의.

### Detection / Correlation

- NOISE-001 정상 행동에 대해 Suricata SID 2221036 Alert 10건. Rule 적중 = 침해 확정이 아님. 원인 추가 확인, 정상 데이터에서 false positive 검토.
- WEB-001 `1'`은 SQL syntax error 관측까지, 데이터 유출/변조 미관측. DET-002는 URL/encoding 기반 **시도**로 기록하고 Confidence 근거 제시.
- WEB-002는 `www-data`에서 `id` 실행 확인. 그러나 HTTP POST body 및 auditd host telemetry는 현재 미관측.
- RECON flow 4건에서는 별도 Alert 없음. Flow 패턴 기반 자체 Recon Rule 후보. 4포트/짧은 스캔 하나만으로 일반화하지 말 것.
- OUTBOUND는 HTTP + Flow + Kali 수신 증거 확인. 외부 유출이 아니라 통제된 요청. 인과 연결은 앱에서 실행한 테스트라는 Ground Truth 범위만 인정.
- **개별 NOISE/RECON/WEB/OUTBOUND를 같은 IP라는 이유로 하나의 Incident로 병합 금지.** 동일 연속 Run을 별도로 확보한 뒤 Correlation 검증.

### Frontend / Visualization

- Event(수집), Detection(규칙의 판단), Incident(근거에 의한 연관 결과)를 다른 단위로 표기.
- `observed`, `inferred`, `not observed/not tested` 구분; HTTP 200과 Alert가 공격 성공을 의미하지 않도록 UI 라벨 설계.
- Timeline의 HTTP 요청 시각과 `flow`의 EVE 기록 시각 차이 처리. 미관측 auditd·증거 링크 없는 단계를 추론 사실처럼 렌더링하지 않음.

### Team lead / 공통

- 팀 역할별 소유 문서는 원 소유자 리뷰 후 변경. 공통 계약과 신규 인계 문서는 변경 내역 PR로 검토.
- 원본 공개/샘플 공개 정책과 임시 HTTP 수신기 종료 여부를 점검.
- 서버 노출, 지속 포트 개방, 불필요한 audit 규칙 추가 여부를 점검하고 임의로 큰 환경 변경을 하지 않음.

## 5. 팀 합의가 필요한 결정

1. Noise 4가지 미수행 유형을 이번 차수에 추가할지, 최초 MVP 필수 범위에서 제외할지.
2. auditd가 Docker 내부 실행을 충분히 기록하지 못하면 대체 호스트 증거를 추가할지, ‘미관측’으로 한계를 수용할지.
3. 연속 Scenario B (`B-001`)를 언제·어떤 단일 시간 창으로 재현할지 및 Ground Truth 라벨 규칙.
4. 샘플 파일명/경로, 원본 보존 기간, 비공개 원본 접근 권한, 익명화 검증 책임자.
5. Common Event/API v0.1에서 식별자·HTTP body 부재·UTC·Flow 시간 처리 기준.

## 6. 인계 승인 기준

- [ ] Lab 담당자가 자료·미완료 목록을 읽고 수집 가능 여부 및 담당 일정을 회신.
- [ ] Backend/Detection 측이 사용할 수 있는 샘플 범위와 없는 필드를 명시적으로 확인.
- [ ] PR 리뷰에서 신규 파일만 추가되고 기존 팀원 문서/코드 무단 수정이 없는지 확인.
- [ ] 작업일지와 Progress Index 링크 정상, 수치·날짜·상태 표현 일치.

참고: [오늘 작업일지](telemetry-lab-kali-scenario-execution.md) / [Kali 시나리오 기록](../../../lab/scenarios/kali-validation-2026-10-25/README.md) / [BASE-001](../../../lab/scenarios/baseline/README.md)

---

## 8. 인계 파일 검사 및 재현 가능한 체크리스트 (2026-11-16 보강)

### 공유 전 안전한 점검 명령

```bash
cd ~/Projects/2026-fall-semester-capstone
git status --short
git ls-files lab/scenarios/kali-validation-2026-10-25/
git ls-files lab/samples/
```

공유 가능한 정제 자료가 Git의 추적 대상인지 확인한다. 원본 로그·실제 Session·네트워크 인증정보를 보호하려면 비공개 폴더에 대해 `git add .`를 사용하지 않는다. 이 명령들은 **읽기 전용 확인**이며 Lab 원본 파일을 백업하거나 검증했다는 뜻이 아니다.

### 인계 메타데이터가 갖춰야 할 내용

| 항목 | 기록 방식 | 검증 담당 |
| --- | --- | --- |
| Experiment/Run ID | NOISE-001 등 분리된 실행의 고유 ID | 실험 수행자 |
| UTC 실행 및 로그 시간 | 행동 시작·끝, 센서별 Record 시간 | Lab/Telemetry |
| 원본 출처 | 원본 파일·Raw Locator의 비공개 식별자 | 원본에 접근 가능한 담당자 |
| 익명화 정책 | IP·Cookie·Token·Header 치환/삭제 내용 | Lab 및 Reviewer |
| Event 대응 | Method/URI/Status/Flow 및 모호한 1:N 관계 | Lab→Backend |
| Ground Truth | 정상·시험 입력·관측 결과 분리 | 실험 수행자 |
| 누락/보류 | POST Body, Host Audit, 실제 동일 Run 여부 | 수신 팀과 공동 |

`Verification` 항목에 실제 접근해 확인한 증거가 없다면 '완료'로 체크하지 않는다. 최근 [Run Preflight](../../correlation/run-evidence-preflight.md)는 제공된 Manifest의 **구조**만 검사하며 원본의 진위·익명화 매핑의 정확성을 자동 인증하지 않는다.

후속 개발에 제공할 수 있는 결과는 각각 '관측된 HTTP/Flow'와 '미확인 Host/Outbound 연결'로 명확히 분리하고, 기존 RECON-001과 WEB-001을 하나의 실행으로 주장하지 않는다.
