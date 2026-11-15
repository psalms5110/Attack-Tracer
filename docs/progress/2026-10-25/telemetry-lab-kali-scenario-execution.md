# Development Log — 2026-10-25

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-10-25 (KST); 실제 실험 로그 2026-10-24 (UTC) |
| Author | L_kkkxn (실제 수행자; GitHub ID/표기 팀 기준 확인) |
| Work Area | Telemetry / Lab (Kali 측 실험 지원) |
| Task | NOISE-001 · RECON-001 · WEB-001 · WEB-002 · OUTBOUND-001 |
| Status | Completed (Kali에서 수행한 개별 실험 및 확인된 수집 검증에 한함) |
| Related Issue | N/A — 등록된 Issue 확인 필요 |
| Related PR / Commit | N/A — Git 반영 전 기록 |

> 이 문서는 `docs/progress/TEMPLATE.md`의 작업일지 규칙에 따라 실제 대화에서 확인된 실행·검증만 기록한다. GitHub 공유용 데이터셋, Ground Truth 확정, auditd 검증 및 Scenario B 통합 재현은 **미완료**이다. 작성자와 Telemetry/Lab 소유 담당자는 다를 수 있다.

## 2. Objective

격리된 AWS DVWA 실습 환경에서 정상·정찰·웹 공격 시도·명령 실행·Outbound 통신을 통제된 범위로 재현하고, Nginx 및 Suricata 관측 결과가 향후 Parser, Detection, Correlation 개발에 충분한지 확인한다. HTTP 200과 탐지 Alert만으로 공격 성립 여부를 오판하지 않고, 수행 행동(ground truth)과 센서 관측(evidence)을 구별한다.

### 실험 환경

- Client/시험자: Kali Linux, Tailscale을 통한 실습 서버 접근
- Server: AWS EC2 Ubuntu `capstone-lab` / Nginx → DVWA Docker
- Telemetry: Nginx Access Log, Suricata EVE JSON (`tailscale0` 감시 구성), auditd 서비스 실행 확인
- 실습용 DVWA 보안 수준: `Low` (WEB 실습 시)
- 시간: 서버 로그 UTC. 작업일지 날짜만 KST. 공유본은 실제 Tailscale 주소·웹 세션 ID 제외.
- 모든 실험은 프로젝트 팀이 통제하는 실습 환경으로 제한.

## 3. Work Performed

### 3.1 준비 및 HTTP Probe

서비스 `nginx`, `suricata`, `auditd`가 `active`임을 확인했다. 최초 `/var/log/nginx/access.log`가 0바이트였으나 Kali에서 식별자 `lab_probe`를 포함한 GET을 전송해 HTTP 302 응답과 Nginx 기록을 확인했다. 파일이 처음 0바이트였던 원인은 확정하지 않았다. Suricata EVE JSON 파일의 존재·크기를 확인했으며 크기 자체는 이벤트 품질 검증이 아니다.

### 3.2 NOISE-001 — 반복된 정상 HTTP

- 메인 `/` 5회, `/login.php` 3회, `/instructions.php` 2회: 총 GET 10회. 개별 Query에 `noise_id=NOISE-001-...`과 순번 포함.
- 최초 실행은 Zsh 특수 변수 `path` 할당이 `PATH` 명령 검색 경로와 충돌해 실패. 시간·HTTP 상태 출력이 비었음. `request_path`로 변경 후 재실행해 정상 요청 생성.
- 정상 재실행 결과: Nginx 해당 식별자 GET **10건**; Suricata `http` **10건**, `alert` **10건**, `fileinfo` **5건**.
- Alert 10건 전부 `SID=2221036`, `SURICATA HTTP Response excessive header repetition`, `severity=3`. 정확한 반복 응답 헤더와 Alert 발생 이유는 미확인. 정상 행동 중 관측된 Alert이며 *침해 또는 확정된 False Positive*라고 단정하지 않는다.
- `fileinfo`는 네트워크 파일 메타데이터 유형이지 서버 파일 생성이나 데이터 유출의 증거가 아니다.
- 이 작업은 `NOISE-001`의 **반복 정상 GET 사례**만 검증했다. 기존 Lab 가이드가 제시한 로그인 실패, 단기간 새로고침, 404, 정상 특수문자 입력 등 전체 Noise 케이스는 미수행.

### 3.3 RECON-001 — 네트워크 정찰

- 실행 시각: **2026-10-24 17:28:45 UTC** (Nmap 시작과 종료가 동일 초; 측정상 0.33초).
- 명령 구성: `nmap -sT -Pn -n -p 22,80,443,8000 --max-rate 10 --reason` 대상은 실습 서버 1대뿐.
- Nmap: `22/tcp`와 `80/tcp` `open`, `443/tcp`와 `8000/tcp` `closed`.
- Suricata: 대상 포트 80·443·8000·22에서 `flow` **4건** 관측. 서버 로그 `timestamp`는 **17:29:48–17:29:53 UTC**. 지정 필터에서 `alert` 0건.
- Flow 로그 기록 시각이 스캔 실행 시간보다 늦음. 원인은 현재 미확인; 타임라인은 EVE `timestamp`와 `flow.start`/`flow.end`를 분리 분석해야 함.

### 3.4 WEB-001 — SQL Injection 시험

- DVWA SQL Injection (`Low`)에서 정상 입력 `1`과 시험 입력 `1'`을 차례로 전송.
- Nginx/Suricata에서 대응 HTTP **3건** 수집:

| 시각 (UTC; Nginx 초 단위) | HTTP 요청 | HTTP 상태 | 직접 관찰 |
| --- | --- | --- | --- |
| 17:47:34 | `GET /vulnerabilities/sqli/` | 200 | 페이지 접근 |
| 17:47:42 | `GET /vulnerabilities/sqli/?id=1&Submit=Submit` | 200 | 정상 조회 |
| 17:47:48 | `GET /vulnerabilities/sqli/?id=1%27&Submit=Submit` | 200 | 시험 입력 (`%27` = `'`) |

- `1'` 응답 화면에 MariaDB SQL syntax error / PHP 예외가 노출됐음. 이는 입력의 쿼리 문법 영향과 정보 노출 증거이며 데이터 추출·변조 또는 시스템 침해 성공의 증거는 아님.
- 확인된 Suricata `http` 이벤트에 `alert` 필드가 없었음. **별도 Alert 이벤트 전체 부재**를 의미하지 않음.

### 3.5 WEB-002 — Command Injection 시험

- DVWA Command Injection (`Low`)에서 정상 `127.0.0.1`, 시험 `127.0.0.1; id`를 차례로 입력.
- Nginx `/vulnerabilities/exec/`: GET 1건 (**18:03:56 UTC**), POST 2건 (**18:04:31**, **18:04:50 UTC**), 모두 HTTP 200.
- Suricata `http` 3건 대응. 세 HTTP 이벤트 모두 동일 `flow_id=2130549218511174` 사용. **`flow_id`는 HTTP 요청 고유 ID가 아님.**
- 시험 응답 화면에 `uid=33(www-data) gid=33(www-data) groups=33(www-data)` 표시. 웹 애플리케이션의 `www-data` 권한에서 추가 명령어 실행 확인; root 권한 획득 아님.
- Nginx 기본 Access Log에 POST body가 없음. 두 POST 각각의 시험 입력 대응 관계는 실험 순서·화면 기록에 근거하며 원본 요청 body로 검증된 것은 아님.
- 호스트 auditd는 실행 상태만 확인했으며 실제 프로세스 이벤트는 검증하지 않음. Docker 내부 실행과 호스트 auditd 수집 가능 범위를 구별해야 함.

### 3.6 OUTBOUND-001 — 웹 애플리케이션발 Outbound 통신

- Kali의 Tailscale 주소에 Python `http.server` 수신기(포트 `8765`) 실행.
- 먼저 Ubuntu 호스트에서 Kali로 HTTP 요청을 보내 **18:40:32 UTC** 수신 확인 (호스트 통신 테스트).
- 이후 DVWA의 Command Injection 실행으로 HTTP GET `/?scenario=OUTBOUND-001-DVWA`를 Kali 수신기로 보냄.
- Kali 수신 로그: **18:42:39 UTC**, HTTP 200. DVWA 화면에서 HTTP Directory listing 응답이 표시됨.
- Suricata: Ubuntu → Kali 방향 `http` **1건** (**18:42:39 UTC**), `flow` **1건** (**18:43:46 UTC**); 목적지 포트 8765.
- 이는 애플리케이션 유래 Outbound 연결의 관측이며 **민감정보 전송, 외부 침입 또는 실제 데이터 유출을 의미하지 않는다**.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Nginx/Suricata/auditd 프로세스 실행 | `systemctl is-active` | Passed — 3개 서비스 `active` |
| Kali → Nginx 통신 및 로깅 | `lab_probe` + Nginx Access Log | Passed |
| NOISE-001 반복 GET 생성·관측 | Kali 재실행 기록 / Nginx 10 / Suricata HTTP 10 | Passed — 해당 패턴만 |
| NOISE-001 Alert·Fileinfo 식별 | Suricata 유형 집계 + SID 확인 | Passed — alert 10, fileinfo 5 |
| RECON-001 스캔·Flow | Nmap 결과 및 EVE 시간/포트 비교 | Passed — Flow 4건 |
| WEB-001 정상·시험 요청 | Nginx / Suricata HTTP / SQL error 화면 | Passed — 3건 + 오류 화면 |
| WEB-002 추가 명령 실행 | `www-data` 화면 / Nginx & EVE HTTP | Passed — 앱 권한 실행 |
| OUTBOUND-001 수신·네트워크 관측 | Kali receiver / EVE HTTP 1 + Flow 1 | Passed |
| auditd 프로세스 증거 | 실제 실행 이벤트 및 수집 규칙 | Not Tested |
| 실험별 원본 로그 백업 | 관리 저장소 백업/무결성 확인 | Not Tested |
| 익명화 정제 샘플 / Ground Truth CSV | 공유용 파일별 검증 | Not Tested |
| 전체 Scenario B 통합 재현 | 단일 Run과 실제 상호 연관 근거 | Not Tested |
| 실제 Detection/Incident 구현 검증 | 프로젝트 모듈 통합 테스트 | Not Tested |

## 5. Deliverables

- [Kali 실험 재현 및 관측 기록](../../../lab/scenarios/kali-validation-2026-10-25/README.md)
- [관측 결과 집계 CSV](../../../lab/scenarios/kali-validation-2026-10-25/observation-summary.csv) — *Ground Truth 최종 CSV가 아님*
- [Telemetry/Lab 후속 작업 및 팀별 인계](telemetry-lab-kali-handoff.md)
- 로컬 실행 파일 예상 위치: `~/capstone-lab-runs/20261024T164425Z/`. 파일별 현재 존재 여부/원본의 완전성은 Git에 기록하기 전 Kali에서 재점검할 것.
- `noise-001-client.txt`는 최초 실패 기록, `noise-001-client-retry.txt`는 정상 재실행 기록으로 **분리**. `recon-001-nmap.txt`, `recon-001-time.txt` 등도 로컬 보존.
- Nginx·Suricata 전체 원본은 실습 서버에 있고, **저장소에는 포함하지 않았음**.
- PR / Commit: `N/A` (커밋 전 기록 — 병합 후 필요 시 링크 보완)

## 6. Issues & Limitations

1. `path` 변수 충돌로 NOISE 최초 명령 실행 실패. 수정 재실행 성공. 실패 기록을 지우거나 성공 요청으로 집계하지 말 것.
2. 정상 HTTP에서 SID 2221036이 발생했으나 반복된 응답 헤더/원인 미확인. ‘정상 행위 중 경고 관측’까지만 확정.
3. Flow `timestamp`와 요청 시각이 다름. 원인을 확정하지 않고 `flow.start`/`flow.end` 확인 예정.
4. Suricata `flow_id`는 같은 TCP 연결에서 재사용됨. HTTP 요청/이벤트별 고유 ID 분리 필요.
5. Nginx Access Log에는 WEB-002 POST body가 없음. 명령 삽입 문자열은 실험 입력·화면으로만 검증.
6. Docker DVWA의 `www-data` 실행이 호스트 auditd에서 수집됐는지 모름.
7. NOISE/RECON/WEB/OUTBOUND는 별개 실험. **같은 IP를 사용했다는 이유만으로 하나의 Incident로 연결하면 안 됨.**
8. 공개 대상 데이터에 Live session ID, 쿠키, 인증 정보, 실제 내부 주소가 포함되지 않도록 검증 필요.

## 7. Next Steps & Dependencies

- [ ] Lab: 원본 로그 보존·실험별 추출·익명화·Nginx/Suricata 대응·Ground Truth CSV 및 점검 기록 작성.
- [ ] Lab: Noise 미수행 사례(실패 로그인, 404, 정상 특수문자, 빈도 변형)를 필요 시 추가 확보.
- [ ] Lab: Docker 안의 프로세스 이벤트에 대한 auditd 수집 가능 여부 점검; 미관측이면 한계 기록, 필요할 때만 감사 규칙 조정.
- [ ] Lab/팀: 연속 Scenario B 실행이 필요한지 결정하고 별도 `B-001` Run 생성. 이미 끝난 분리 실험을 사후 하나로 연결하지 않음.
- [ ] Backend: HTTP 이벤트 `event_id` 분리, raw/normalized URL, 이벤트 시간·네트워크 Flow 시간 구별, POST body 결측 처리.
- [ ] Detection: 정상 요청의 Alert, SQLi 시험 입력, Command Injection 실제 실행의 Evidence Level 구분하여 규칙 검증.
- [ ] Frontend: 관측된 이벤트와 추론된 Incident 연관 링크, 결측·미확인 상태 표기 설계.

## 8. References

- [Development Progress Index](../README.md)
- [Progress Template](../TEMPLATE.md)
- [Telemetry/Lab Guide](../../roles/telemetry-lab-guide.md)
- [BASE-001 Progress](../2026-10-14/telemetry-lab-baseline.md)
- [BASE-001 Sample](../../../lab/scenarios/baseline/README.md)
- [Common Event Schema v0.1 review draft](../../specs/common-event-schema.md)

---

## 9. 실험 재검토 절차와 입력·증거 구분 (2026-11-16 보강)

### 공유본에 대한 읽기 전용 점검

```bash
cd ~/Projects/2026-fall-semester-capstone
git ls-files lab/scenarios/kali-validation-2026-10-25/
wc -l lab/scenarios/kali-validation-2026-10-25/observation-summary.csv
```

위 명령은 공개 가능한 파일의 목록·행 수를 확인할 뿐 **실험을 재실행하지 않으며**, 원본 로그나 Ground Truth의 완전성을 증명하지 않는다. 비공개 Kali 기록과 AWS 원본은 승인된 담당자만 별도 검토한다.

### 시나리오별 관측의 해석 경계

| 단계 | 원래 시험 내용 | 당시 확인한 값 | 아직 확보되지 않은 검증 |
| --- | --- | --- | --- |
| NOISE-001 | GET 5+3+2건 | Nginx 10 / EVE HTTP 10·Alert 10 | SID 2221036 원인 및 정상 특수문자·404·로그인 실패 |
| RECON-001 | `nmap -sT -Pn -n -p 22,80,443,8000 --max-rate 10 --reason` | Flow 4, 지정 필터의 Alert 0 | Flow 기록 시각과 스캔 실제 시작 시각 분리 |
| WEB-001 | 정상 `id=1`과 시험 `id=1%27` | 요청 3쌍, SQL 구문 오류 화면 | 데이터 탈취나 침해 성공 |
| WEB-002 | 정상 입력과 `127.0.0.1; id` | HTTP 3쌍 및 `uid=33(www-data)` | POST Body·컨테이너 내부 auditd 대응 |
| OUTBOUND-001 | 앱→Kali의 통제된 포트 8765 HTTP | EVE HTTP 1/Flow 1 및 수신 기록 | 실세계 외부 유출 판단은 범위 밖 |

### 실패 이력과 신뢰성

최초 NOISE 생성의 Zsh 변수 `path` 할당 실패와 `request_path`로 재시도한 결과를 분리한다. Suricata `flow_id`는 TCP 연결 식별에 가까워 하나의 Flow에 복수 HTTP가 있을 수 있다. `flow`의 `timestamp`는 네트워크 행위 시작·종료 시각과 다를 수 있으니 `flow.start`/`flow.end`를 별도로 확인한다.

향후 재현·인계시 최소한 실행 UTC, 대상 범위, 센서별 건수, 원본 위치(비공개), 익명화 정책, 실패·결측 내역, 요청별 Ground Truth를 한 묶음으로 남긴다. 다섯 개별 실험을 사후 동일 Run으로 결합하는 것은 금지한다.
