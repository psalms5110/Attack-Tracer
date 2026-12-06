# v0.7 Lab — 센서 관측 범위 및 RAW 인수 체크표

2026-12-03 KST / Lab 담당자와 Detection 공동 검토용 빈 양식 / 실제 AWS 조회 또는 승인 기록 아님.

기존 [Lab Phase 13–16 지침](../roles/v07-followup/telemetry-lab.md), [현장 실행서](scenario-b-field-runbook.md), [실측 체크시트](scenario-b-field-evaluation-checksheet.md), [RAW intake](scenario-b-lab-intake-preflight.md)를 대체하지 않는다. 작성된 사본은 접근 제한된 Git 외부 공간에 보존한다. 저장소에는 상태/집계만 공유하고 실제 IP, 계정, interface/host 식별자, 원본, 해시와 독립 labels는 비공개로 유지한다.

## 1. I1 / G0 — 현재 센서 점검

조회 명령은 현장 실행서 1절을 따른다. 다음은 담당자가 실제 확인할 항목이며 새 설정 적용, 재시작, 실험 명령이 아니다.

| 항목 | 무엇으로 확인하는가 | 상태 |
| --- | --- | --- |
| 시간 | UTC, NTP, Kali/서버 시간 차이 및 측정 구간 | Pending |
| 서비스 | Nginx, Suricata, auditd, Docker, Tailscale 현재 상태 | Pending |
| 리소스 | 로그 저장 여유, 회전/절단, 메모리, 수집 지연 | Pending |
| auditd | 활성 rule, lost/backlog 전후, native RAW 형식, 서비스/컨테이너 구획 | Pending |
| Suricata | 실제 적용 인터페이스 및 방향, HTTP/Flow 출력, drop 및 report 지연 | Pending |
| Nginx | access log 갱신, reverse proxy 관측 위치 및 요청 식별 근거 | Pending |
| 승인/격리 | 실제 허용 범위, 접근 권한, 노출/복구 조건 | Pending |

서비스 active는 해당 행위의 관측 가능성을 증명하지 않는다. 과거 tailscale0/ens5 기록은 현재 구성의 증거가 아니다. 변경이 필요하면 담당자의 변경 전 상태, 영향/복구 계획 및 별도 승인을 기록한다.

## 2. 경로별 관측 범위

| 실제 경로 | 독립 확인 항목 | 구성/관측 상태 |
| --- | --- | --- |
| Web ingress → Nginx | 승인된 요청과 Access Log, 실제 HTTP sensor record 대응 | 미확인 |
| Nginx → application container | 실제 reverse proxy/backend 구획, 요청·프로세스 대응 근거 | 미확인 |
| Container/host process | auditd SYSCALL/exec serial·물리 참조, 서비스 identity | 미확인 |
| Container → host outbound | socket/process witness와 tuple, namespace, 방향, 경쟁/재사용 | 미확인 |
| Host egress → Network sensor | 실제 관측 위치, NAT 전후 대응, EVE Flow interval/report | 미확인 |
| 정상/Noise | 평가 기회별 독립 관측 가능성 및 누락 여부 | 미확인 |

각 행은 설정 확인과 실제 benign 관측 확인을 별도로 기록한다. 관측 전후 시각, 근거 참조, 보이는 범위/보이지 않는 범위, 누락/중복/경쟁, 담당자를 사본에 기록한다. 별개 probe를 합쳐 전체 Scenario B로 만들지 않는다.

## 3. 동일 Run 원본 인수

실제 승인 전에는 아래 항목을 완료로 표시하지 않는다.

| 원본 | 고정 파일명 | 승인된 범위·무결성·관측 |
| --- | --- | --- |
| Nginx Access | raw/nginx.log | 미확인 |
| Suricata EVE | raw/eve.json | 미확인 |
| native RAW/ENRICHED auditd | raw/audit.log | 미확인 |

원본별 Run/capture 경계, 원본과 export의 대응, device/inode/byte 범위, 해시, 회전/절단/손실, 추출·정제·지원 밖 레코드 기록은 private 사본에 남긴다. legacy auditd CSV를 native RAW로 제출하지 않는다. Report capture-end를 늘려 out-of-Run 활동을 끼워 넣지 않는다. 증거가 부족한 경우 partial/inconclusive로 인계한다.

## 4. Detection 인수 확인

- 정확한 승인 SHA 및 POSIX private workspace, 세 source ID의 구별, auditd host 및 UTC Run/capture 범위 확인.
- 기존 intake CLI를 실행하고 status/exit/aggregate blocker를 기록한다. 0은 독립 검토 가능, 3은 조치 필요, 2는 잘못된/읽을 수 없는 입력. 0은 완전 수집·정답·관계 승인 아님.
- Prepare package와 실제 원본 대응을 별도 보존하고 독립 검토자가 정확한 Event membership과 관계 근거를 확인한다. 원본/평가자/labels는 예측에서 역생성하지 않는다.
- 실제 동일 Run과 독립 labels가 고정되기 전에는 G5/G6, DB 저장, 실제 지표를 승인하지 않는다. 미관측은 음성 또는 정상 판정이 아니다.

## 5. 공유 회신 양식 (빈 상태)

| 담당자 회신 항목 | 상태 |
| --- | --- |
| I1 / G0 현재 센서 상태 및 관측 범위 | Pending |
| 설정 변경 필요 여부 및 승인 | 미확인 |
| I2 실행 승인 및 예정 Run/capture | Pending |
| G1–G4 Witness 가능 범위 | Pending |
| G5 원본 3종과 독립 관계 근거 | 미확보 |
| G6 독립 labels | 미확보 |
| Detection 인수 | 미실행 |
| 다음 책임자 / 보류 사유 / 일정 | 미정 |

담당자 회신을 받기 전 빈 양식을 실제 성과로 취급하지 않는다. 현재 통합 합성 CI 결과와 실제 Kali 체크포인트는 [통합 기록](v07-integrated-validation.md)에 별도 기록한다.
