# Scenario B — 실제 Lab 현장 검증 실행서

2026-11-26 KST / 팀 검토 제안 / 실제 수행 기록 아님.

별개 정상 센서 관측 및 실제 정규화·개별 규칙 검증은 [실측 결과](../technical/2026-11-26/scenario-b-real-probe-results.md) 참조. 전체 Run 승인 및 독립 연결 근거는 미완료이며 아래 빈 체크표는 다음 Run용으로 유지한다.
기능 기준 #122 `eea0b30ab3be5fb4b69583263196d6302753489d`, 통합 검토 브랜치 `release/scenario-b-v05-lab-20261126`.
#121 [Quality](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914065) · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45666914073) 모두 성공(합성). #122 [Detection](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329544) success · [PG/API/Chromium](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45667329515) in_progress (조회 시점). 실제 시작 전 최신 CI와 승인된 정확한 커밋을 확인한다.

## 0. 작업 범위 및 역할

기존 [AWS Lab 검증](../infrastructure/aws-lab-server-validation.md), [팀 접근 가이드](../infrastructure/team-access-guide.md), [auditd 기록](../progress/2026-11-02/telemetry-lab-auditd-validation.md), [실측 Recon-Web 기록](../progress/2026-11-19/detection-correlation-recon-web-single-run-real-evidence-validation.md)을 기준으로 재점검한다. 과거 정상 상태를 현재 정상 상태로 간주하지 않는다.

- Lab 담당자/관리자: 서버 및 센서 현황, 수집 경계 및 원본 보존, 서비스 UID/컨테이너·네트워크 경계 확인.
- Detection 담당자: 승인된 Kali 실습, Run 범위 및 독립 검토 협업, 정규화/분석/평가 실행.
- Backend 담당자: 별도 승인된 격리 DB 및 API 준비, 스키마·migration·권한·복구 확인.
- Frontend 담당자: 실제 API 기반 Incident 상세, Timeline, Attack Path 비교.
- 팀 합의 전 서버 설정, 감사 규칙, 인터페이스, 보안 그룹, 컨테이너, DB 변경 금지. 외부 시스템 대상으로 실험하지 않는다.

## 1. AWS Lab 기본 상태 점검 (현재 첫 실행)

기존 개인 SSH 계정/Tailscale 경로로 접속한 승인된 담당자가 실행한다. 아래는 조회용 명령이며 서비스 재시작, 설정 변경, 네트워크 실험, 데이터베이스 접근을 수행하지 않는다. 명령별 실패/권한 부족을 그대로 기록한다.

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
timedatectl show -p Timezone -p NTPSynchronized
for svc in docker nginx suricata auditd tailscaled; do
  printf '%s: ' "$svc"
  systemctl is-active "$svc"
done
df -h / /var/log
free -h
```

확인: UTC 기준 및 NTP 동기화, 다섯 서비스 상태, 로그 저장 여유와 메모리. 활동 중이라는 상태만으로 수집이 정상이라고 판단하지 않는다. 실제 UTC 시각 및 서버와 Kali의 시계 차이는 비공개 기록으로 대조한다.

관리자 또는 이미 승인된 권한을 가진 Lab 담당자만 추가 조회한다. 권한이 없으면 관리자에게 요청하고 권한을 확대하지 않는다.

```bash
sudo auditctl -s
sudo auditctl -l
sudo stat -c '%n %F %s %y' \
  /var/log/nginx/access.log /var/log/suricata/eve.json /var/log/audit/audit.log
sudo ss -lnt
```

출력은 비공개로 확인한다. auditd enabled/lost/backlog 및 실행/소켓 관측 범위, 파일 존재/형식/증가/회전, DVWA의 loopback 바인딩 및 DB 미노출을 점검한다. `ss`만으로 AWS Security Group 또는 Tailscale ACL을 증명할 수 없으므로 관리자가 별도 확인한다. 기존 설치/로그 경로가 다르면 문서와 실제 차이를 기록하며 자동 수정하지 않는다.

### 센서별 중점 확인

| 센서 | 확인 내용 | 통과 조건 또는 보류 이유 |
| --- | --- | --- |
| Nginx | 승인된 정상 HTTP 요청에 대응하는 실제 Access Log | 요청·시간·source 확인; 세션/쿠키 비공개 |
| Suricata | 실제 실행 구성과 수집 인터페이스, HTTP 및 Flow 출력, drop/보고 지연 | 내부 요청 및 승인된 outbound 관측 범위 각각 확인 |
| auditd | 현재 활성 규칙, native SYSCALL 기록, service euid/host, 컨테이너 경계 | 호스트 명령 로그만으로 DVWA 실행 관측을 단정하지 않음 |
| 전체 | UTC·NTP, source mapping, capture 범위와 권한 | 확인되지 않은 항목은 pending |

초기 AWS 문서의 Suricata `tailscale0` 및 outbound용 `ens5` 검토 항목은 과거 구성이다. 현재 인터페이스와 센서 방향/NAT를 관리자와 확인한다. 인터페이스나 규칙 변경은 별도 검토·승인·복구 계획이 필요한 작업이다. 11/02 auditd 기본 실측과 11/19 Recon-Web 실제 후보 1건은 전체 Scenario B가 아니다.

## 2. 실제 Run 수집 이전 Gate (팀 승인 필요)

- 새 고유 Run ID, 승인 범위, 시작/종료 UTC, 원본 파일 기준점 및 회전 정책, 예상 관측 기회와 정상/Noise 대조를 먼저 정한다.
- 실험 행위, 관측 가능성, 독립 Ground Truth를 예측 결과 확인 전에 기록한다. 별개 실행을 결합하지 않는다.
- 승인된 실습에서만 진행하고 원본 파일의 device/inode/byte 범위·해시와 추출/정제 대응을 별도 보존한다. 로그 회전·절단·수집 누락이 있으면 해당 범위를 미검증으로 남긴다.
- Web→Host 요청-프로세스 연결, Host→Outbound 프로세스-소켓-Flow 연결의 독립 검토 자료가 필요하다. 동일 시각 또는 동일 IP만으로 검토 플래그를 true로 만들지 않는다.
- 기존 [실측 자료 인수](scenario-b-lab-handoff.md)의 필드 계약을 따른다. 새로운 공격 재현 명령, 자동 수집기, 실제 Ground Truth를 이 문서가 생성하는 것은 아니다.

## 3. 분석 PC — 승인된 코드와 원본 준비

팀이 승인한 정확한 후보 커밋으로 별도 작업 공간을 준비하고 기존 프로젝트 가상환경의 의존성을 확인한다. 프로젝트 루트에서:

```bash
git rev-parse HEAD
git status --short
python --version
PYTHONPATH=backend:detection-correlation python -m detection_engine.scenario_b_lab_intake --help
```

승인된 커밋과 실제 HEAD를 비교한다. 기존 작업 트리를 초기화하거나 강제 checkout하지 않는다. private RUN_DIR은 Git 외부, owner-only 0700 하위 디렉터리와 0600/0400 regular export를 사용한다. 필요한 실제 변수를 독립 확인하고 [RAW intake](scenario-b-lab-intake-preflight.md) 명령을 실행한다. exit 3은 오류/누락 조치, exit 2는 입력 오류, exit 0은 독립 검토 진행 가능 상태일 뿐이다. 지원 밖 기록과 관측 범위를 사람이 검토한다.

## 4. 분석 및 평가 — 단계별 중단점

| 순서 | 실행/참고 | 중단점 |
| --- | --- | --- |
| Intake | [신규 preflight](scenario-b-lab-intake-preflight.md) | 오류, 범위 밖 Event, 관측 누락 |
| Prepare | [RAW workflow](../technical/2026-11-26/scenario-b-raw-workflow.md) | 오류 또는 원본/정규화 불일치 |
| Review | [review.json 계약](scenario-b-lab-handoff.md) | 실제 근거 불충분; 일부 연결은 빈 목록으로 유지 |
| Analyze | RAW analyze 또는 [Workflow](../technical/2026-11-25/scenario-b-workflow.md) | 검토 불일치; partial은 보존하고 complete 주장 금지 |
| Evaluate | [독립 labels](scenario-b-prediction-matching.md) 및 workflow --previous/--labels | 미대응 출력이면 대상별 지표 보류 |
| DB plan | [Persistence](../technical/2026-11-26/scenario-b-persistence-workflow.md) | complete 후보 아니면 신규 insert 금지 |
| DB insert/verify | 승인된 격리 DB에서만 명시적 실행 | exit 3/4 자동 재시도 금지 |
| UI | 실제 API opt-in 상세/Timeline/Path | 동일 Incident와 참조/시간/관계 불일치 시 조사 |

실제 labels는 분석 예측과 독립적으로 작성한다. 여러 Run은 [multi-run 평가](scenario-b-multi-run-evaluation.md)의 독립 번들로만 합산한다. DET-002 센서 Event 평가와 실제 요청 단위 평가를 구별한다. 정상/Noise 판정 기회가 없으면 정밀도 등을 일반화하지 않는다. 모든 실측 데이터와 해시는 비공개로 보존하고 공개 문서에 익명화 집계만 남긴다.

## 5. 팀 회신용 빈 체크표 (실측값 아님)

| 확인 항목 | 결과 |
| --- | --- |
| 점검 UTC / 승인 여부 | 미확인 |
| Docker/Nginx/Suricata/auditd/Tailscale 상태 | 미확인 |
| NTP / Disk / Memory | 미확인 |
| Nginx/Suricata/auditd 로그 접근 및 수집 범위 | 미확인 |
| Suricata outbound 관측 | 미확인 |
| auditd lost/backlog 및 DVWA 서비스 실행 대응 | 미확인 |
| 실제 단일 Run 및 독립 검토 자료 | 미확보 |
| 독립 Ground Truth | 미확보 |
| 격리 DB 및 최종 UI | 미실행 |

최초 회신은 서비스 상태, NTP, 저장공간·메모리, 수집 가능 여부 및 오류만 공유한다. IP, 호스트 내부 식별자, 계정명, 원본 로그, 세션, 감사 규칙 원문, 비밀값은 공개 채팅/PR에 붙이지 않는다. 문제가 있으면 수정 전에 진단한다. 이 단계가 끝나야 실제 실험 범위를 확정할 수 있다.

## 6. Independent witness collection feasibility (추가, 미실행)

[Phase 6a 읽기 전용 사전 점검 및 수집 계획](../technical/2026-11-26/scenario-b-witness-collector-preflight.md)을 먼저 실행한다. 기존 승인 계정만 사용한다. 실제 커널 추적·NAT 수집은 점검 결과와 Lab 담당자 별도 승인 이후 검토한다. 사전 점검 성공을 수집 성공으로 간주하지 않는다.

### 2026-11-27 — Flow interval and report capture scope

[Phase 03](../technical/2026-11-27/scenario-b-flow-intake-window.md) separates Run start/end from optional approved `--capture-end`. Preserve delayed reports for fully in-Run intervals; do not extend Run membership to other Events. Record both approved windows and actual capture boundary independently. Common Event timestamp/Timeline remain report time; review actual Flow interval separately.

### 2026-11-27 — opt-in Mapping CLI

After actual approved intake and independent external witness acquisition, use [Phase 06 private CLI contract](../technical/2026-11-27/scenario-b-mapping-workflow-cli.md). The CLI does not collect or validate capture completeness. Do not create approval until independent review; preserve the full private wrapper. Only complete unblocked plan may proceed to separately approved isolated DB.

### 2026-11-27 — Phase 08 field gate

#145 exact head synthetic integration passed all three CI workflows. Follow [field verification gates](../technical/2026-11-27/scenario-b-witness-field-gates.md) and the already documented separately authorized bounded smoke test. No new capture claim. Do not implement or approve an actual mapping using guessed kernel fields, previous unrelated probes or fabricated witnesses.

### 2026-11-30 — v0.7 field and evaluation handoff

[실측 Run 및 독립 평가 인수 체크시트](scenario-b-field-evaluation-checksheet.md)를 비공개 작업 공간에 복사해 승인 범위, 기회 정의, 원본·Witness 인수, 독립 labels 고정 및 예측 대조를 기록한다. 최신 검토 후보 #178 `591d52a63ca8cdbd110865a8ae351ddec7310179`의 4개 CI workflow / 7개 job 성공을 조회했다. 실제 실행은 별도 승인된 정확한 SHA를 확인한 후 진행한다. 개인 PC 시연, 실제 attach 및 수집, 독립 정답은 아직 검증되지 않았다. 이전 기준과 기록은 역사적 근거로 유지한다.

### 2026-12-02 — v0.8 local collector resume and final handoff

Use [v0.8 Detection resume and handoff](v08-detection-resume-and-handoff.md) for the staged local smoke sequence, exact-head status and boundary between the local diagnostic and the actual approved Run. Existing G0–G6 and independent review/labels remain in force. Local loopback success does not authorize real mapping, database insert or Scenario B completion.

### 2026-12-03 — integrated candidate and sensor intake worksheet

Use [sensor/intake worksheet](v07-lab-sensor-intake-checksheet.md) with the existing field checksheet to distinguish active service, configured capture path and independently observed coverage. The combined synthetic CI at de5f280 passed; see [exact evidence](v07-integrated-validation.md). No current AWS inspection or same-Run approval has occurred. Do not proceed through blocked field gates.
