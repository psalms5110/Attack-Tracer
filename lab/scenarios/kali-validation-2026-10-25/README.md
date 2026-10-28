# Kali Validation Run — 2026-10-25 (KST)

> Repo location: `lab/scenarios/kali-validation-2026-10-25/`  
> 실행 결과는 2026-10-24 UTC, 기록일은 2026-10-25 KST.  
> 이 문서는 개별 트래픽 생성·검증 기록이다. **Scenario B를 하나의 연속 Incident로 재현한 결과가 아니다.**

## 1. Purpose / Data classification

실행 주체는 Kali 측 실습자이며, Lab 담당자의 수집·샘플 익명화·Ground Truth 확정 전에 검증 가능한 네트워크 및 웹 활동을 생성했다.

| Run ID | 종류 | Ground Truth 범위 | 검증된 수집 | 상태 |
| --- | --- | --- | --- | --- |
| NOISE-001 | 정상 반복 HTTP | GET 10회, 반복 정상 행위 | Nginx 10, EVE HTTP 10, Alert 10, Fileinfo 5 | 실행 검증 완료; Noise 다양성 미완료 |
| RECON-001 | 제한적 정찰 | 실습 호스트 1대, 4개 TCP 포트 검사 | EVE Flow 4 | 실행 검증 완료 |
| WEB-001 | SQLi 시도 | `id=1` 정상, `id=1'` 시험 | Nginx 및 EVE HTTP 3 | 구문 오류 확인; 데이터 유출 미검증 |
| WEB-002 | Command Injection | `127.0.0.1` 정상, `127.0.0.1; id` 시험 | Nginx 및 EVE HTTP 3 | 앱 권한 명령 실행 확인; auditd 미검증 |
| OUTBOUND-001 | App outbound test | 앱이 Kali 수신기로 요청 | Kali 수신, EVE HTTP 1/Flow 1 | 통신 검증 완료; 유출 행위 아님 |

이 표의 계수는 서로 다른 `event_type`을 포함하며 **HTTP 요청 수와 EVE 총 줄 수는 같을 필요가 없다.** `alert`는 센서 판단, ground truth는 실습자가 실제 수행한 행동이다.

## 2. Environment / Constraints

- 대상: 팀이 통제하는 AWS Ubuntu의 DVWA Docker 애플리케이션(Nginx 앞단)
- 네트워크: Tailscale; Suricata EVE JSON 및 Nginx Access Log
- 클라이언트: Kali; 임시 OUTBOUND-001 HTTP 수신기: Kali의 Tailscale 주소 포트 `8765`
- 공개 저장소용 주소 표기: 문서용 클라이언트 `192.0.2.10`, 서버 `192.0.2.20`; *원본 로그를 변환하기 전까지 실제 패킷/주소가 이 값이었다고 주장하지 않음*
- DVWA Security Level: Low (WEB 실험 시)
- 원본 로그 위치(AWS): `/var/log/nginx/access.log`, `/var/log/suricata/eve.json`
- 최초 실험자 기록 위치(Kali): `~/capstone-lab-runs/20261024T164425Z/` (로컬, 공개 Git에 미포함)
- 서버 서비스 active 검사는 통과했으나 auditd 규칙/호스트 실행 증거는 별도 검증 대상.

## 3. Procedure and actual observations

### NOISE-001

- 10회 GET: `/` ×5, `/login.php` ×3, `/instructions.php` ×2. `noise_id`·`seq` Query 부여, 약 2초 간격 설정.
- 첫 Zsh 스크립트에서 `path` 변수가 `PATH`와 연동돼 `date`·`curl` 등의 명령 검색 실패. 최초 기록에 비어 있는 `status` 필드가 남음. 재실행 시 변수 `request_path` 사용.
- 관측: Nginx 10건, EVE HTTP 10 / Alert 10 / Fileinfo 5.
- 10 Alerts: SID 2221036, 응답 헤더 반복 관련 메시지. 어떤 헤더가 반복됐는지는 **미검증**.
- Noise라고 부르지만 실제 확보한 패턴은 반복 정상 GET뿐임. 로그인 실패/404/정상 특수문자 사례는 추가 수집이 필요함.

### RECON-001

```text
Experiment: 2026-10-24T17:28:45Z
Command (주소 제외): nmap -sT -Pn -n -p 22,80,443,8000 --max-rate 10 --reason <LAB_TAILSCALE_IP>
Port states: 22 open, 80 open, 443 closed, 8000 closed
```

Suricata는 17:29:48.327178/17:29:51.330559/17:29:53.333670/17:29:53.334232 UTC에 각각 80/443/8000/22 대상 Flow 4건을 기록. 명령 실행 초와 Flow 이벤트 출력 시각이 다른 이유는 확정하지 않음. `flow.start`/`flow.end` 검사 필요.

### WEB-001

```text
17:47:34Z  GET  /vulnerabilities/sqli/                       HTTP 200
17:47:42Z  GET  /vulnerabilities/sqli/?id=1&Submit=Submit     HTTP 200
17:47:48Z  GET  /vulnerabilities/sqli/?id=1%27&Submit=Submit   HTTP 200
```

위 시각은 Nginx 초 단위. Suricata HTTP 정밀 시각은 각각 17:47:34.176462, 17:47:42.266420, 17:47:48.211365 UTC. 마지막 요청의 PHP/MariaDB syntax error 화면 확인. SQL 데이터 추출/변조는 수행 또는 검증하지 않음.

### WEB-002

```text
18:03:56Z  GET  /vulnerabilities/exec/  HTTP 200
18:04:31Z  POST /vulnerabilities/exec/  HTTP 200  (정상 입력 시험 순서)
18:04:50Z  POST /vulnerabilities/exec/  HTTP 200  (명령 삽입 시험 순서)
```

각 POST의 본문은 Nginx Access Log에 없음. Suricata HTTP 시각은 18:03:56.815197, 18:04:31.406688, 18:04:50.353072 UTC이며 세 이벤트가 `flow_id=2130549218511174`를 공유. 실제 화면에 `uid=33(www-data)`가 나타나 앱 권한 추가 명령 실행 확인. 호스트 auditd 기록 존재는 미확인.

### OUTBOUND-001

- Ubuntu 직접 요청 테스트: Kali 임시 HTTP 서버에 18:40:32 UTC 수신 확인. 이는 애플리케이션 외부 통신 증거와 혼동하지 않음.
- 웹 Command Injection을 통한 앱 유래 요청: Kali 수신기에서 18:42:39 UTC에 `GET /?scenario=OUTBOUND-001-DVWA`와 HTTP 200 확인.
- Suricata `http`: 18:42:39.359485 UTC. `flow`: 18:43:46.357537 UTC. 목적지 port 8765. 실습 식별자 외 민감정보 전송하지 않음.

## 4. Observed vs inferred / Correlation warning

- 관찰(Observed): Nginx/Suricata HTTP 및 Flow 이벤트, DVWA 출력, Kali 수신.
- 원인 추정(Inferred): Flow 출력 지연의 상세 원인, Alert의 반복 헤더 내용, host process parent/child 및 auditd 연결 관계.
- 분리 실험을 동일 Source IP와 유사 시각만으로 이어 붙여 ‘하나의 공격 성공 Incident’로 라벨링하지 말 것.
- `flow_id`는 하나의 TCP Flow를 가리키는 식별자이므로 HTTP 이벤트 하나와 1:1이 아님. `event_id`는 별도 생성해야 함.
- Command Injection의 HTTP POST 입력값은 원본 Access Log에서 확인할 수 없으며, 화면 증거와 요청 캡처의 상태를 별도 관리할 것.
- `fileinfo`는 네트워크 메타데이터이고 호스트 파일 생성과는 별개.

## 5. Evidence and reproducibility policy

### 실험에 실제로 사용한 명령 구조(공유용)

```bash
# Kali: 제한된 포트 스캔 (실습 환경에서만)
nmap -sT -Pn -n -p 22,80,443,8000 --max-rate 10 --reason <LAB_TAILSCALE_IP>

# Kali: 임시 수신 서버 (실험 종료 후 Ctrl+C)
python3 -u -m http.server 8765 --bind <KALI_TAILSCALE_IP> --directory <EMPTY_TEST_DIRECTORY>

# AWS: 수집 개요 확인만 수행한 예 (원본 전체 출력/커밋 금지)
sudo grep -Fc 'noise_id=NOISE-001-' /var/log/nginx/access.log
```

위 명령의 `<...>`는 설명용 자리표시자이며 실제 셸에 그대로 복사해 실행하는 명령이 아니다. 원본 실험 전송 명령과 실험 시간은 **Kali 로컬 실행 기록** 및 담당자 보안 저장소를 우선한다. 스크립트의 `path`라는 Zsh 특수 변수는 재사용하지 않는다.

### Evidence 보관 / 공개

1. **원본은 비공개로 보존**: AWS 로그 회전 상태 확인, UTC 구간 추출, 제한된 권한으로 보관; 원본의 생성·보존·복사 여부 및 checksum을 기록한다.
2. **공유용 사본은 익명화**: IP와 세션 식별자, 쿠키·토큰·Authorization·비밀번호·민감 POST body, 내부 호스트명, 사용자 식별자 포함 여부 검토. `192.0.2.10/192.0.2.20`은 예시 주소이고 이미 BASE-001에서 사용한 대응 체계와 일관성 유지.
3. **기록 보존**: 원본 타임스탬프·event_type·method·URI·status·flow_id·시퀀스 대응·Alert SID·실험 행위의 의미는 필요 이상으로 제거하지 말 것. `flow_id` 자체 공개 여부는 팀 정책 검토.
4. **검증**: CSV 형식/인코딩, JSONL 한 줄당 한 JSON 객체, 갯수, HTTP 로그 간 매핑과 누락 이벤트, 허위 라벨 방지, 개인정보·비밀정보 미포함을 확인.
5. **원본 vs 공유**: 샘플 공개 여부는 레포지토리의 현재 가시성(공개/비공개)과 무관하게 최소 공개 원칙 적용.

## 6. Status / Next owners

- 현재 이 디렉터리의 `observation-summary.csv`는 **확인된 요약 정보**이며 최종 Ground Truth 이벤트 CSV가 아님.
- 미생성/미검증: `ground-truth.csv`, 익명화 Nginx·EVE 샘플, auditd host sample, 전체 `B-001` 통합 재현.
- Lab 담당자: 로컬 원본 확보, 정제 샘플/GT/실험 조건·수집 한계 기록.
- Backend 담당자: RAW URL·정규화 URL·Flow↔HTTP 관계·null 처리 확인.
- Detection/Correlation 담당자: 관측된 위협 증거의 한계 및 합성 Incident 생성 방지.

## 7. Related docs

- [Progress Log](../../../docs/progress/2026-10-25/telemetry-lab-kali-scenario-execution.md)
- [Handoff](../../../docs/progress/2026-10-25/telemetry-lab-kali-handoff.md)
- [Previous Normal Baseline](../baseline/README.md)
- [Common Event Contract v0.1](../../../docs/specs/common-event-schema.md)
