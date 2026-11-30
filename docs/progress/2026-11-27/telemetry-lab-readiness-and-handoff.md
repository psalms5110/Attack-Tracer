# Development Log — 2026-11-27 EC2 텔레메트리·시간 동기화 1차 점검, 계약/Preflight 테스트 재실행 및 Scenario B 인수 준비

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) / 2026-11-28 재확인 |
| Author | kimmi |
| Work Area | Telemetry / Lab |
| Task | EC2 텔레메트리·시간 동기화 1차 점검, 계약/Preflight 테스트 재실행 및 Scenario B 인수 준비 |
| Status | In Progress (EC2·계약 검증; 실측 인수 대기) |
| Related Issue | N/A |
| Related PR / Commit | [PR #164](https://github.com/psalms5110/2026-fall-semester-capstone/pull/164) · [`4a5135a`](https://github.com/psalms5110/2026-fall-semester-capstone/commit/4a5135ac42a0ae78d14efde96ba6e941a66ea1cc) · main @ `be53779` (문서 병합) |
| Base | `main` |

> 2026-11-29 이력 정리. Lab 담당자의 기존 관측·테스트 기록을 그대로 보존하며 이번 수정은 서버를 다시 검사한 결과가 아니다.

## 2. Objective

EC2 준비 상태, 계약 테스트 및 실측 데이터 인수 조건을 확인한다.

## 3. Work Performed

Lab 담당자가 기록한 UTC/NTP, 디스크, 서비스 및 로그 관측과 75a3382 기준 계약 테스트 결과를 정리한다. 원본 기록을 그대로 유지하며 누락된 제목과 공통 항목만 복구한다.

| Field | Value |
| --- | --- |
| Date | 2026-11-27 (KST) / EC2·테스트 재확인 2026-11-28 (KST) |
| Work Area | Telemetry / Lab · Scenario B Readiness |
| Status | Baseline & Contract/Preflight Verified; Live Kali Run Pending |
| Base Commit | `75a3382` |
| Target Host | AWS EC2 `capstone-lab` (`Etc/UTC`) |

> **작성 목적**: 본 문서는 실제 공격 인과관계 확정이나 성능 수치 산출이 아니라, Kali 미사용 시점 기준 **확인된 서버·텔레메트리·계약/테스트 상태**, **기존 자료 재사용 한계**, **비공개 인수(`private-run/`) 준비 기준**, **팀장 실험·UTC 구간 전달 후 진행할 대기 항목**을 기록한다.

### 수행 작업 및 준비 사항

- **EC2(`capstone-lab`) 시간 동기화 및 서비스·로그 상태 확인**: `Etc/UTC` 동기화, NTP 활성, `chronyc` 오차 상태와 `/` 파티션 여유 공간(`28G` 중 `20G` 가용, `31%`)을 확인했다. `auditd`, `nginx`, `suricata`, `docker` 데몬 활성 상태와 `auditd` 감시 규칙(`execve`, `socket,connect`, `/etc/passwd`, `/etc/shadow`, `/etc/sudoers`), Nginx의 `/var/log/nginx/access.log`(`scenario_b`) 및 `127.0.0.1:8000` → `172.18.0.3:80` 프록시 구조, `dvwa-dvwa-1`(`172.18.0.3`) 및 `dvwa-db-1`(`172.18.0.2`) 컨테이너 실행 상태를 점검했다.
- **증거 수집 가능성 및 한계 정리**: `Recon–Web`, `Web–Host`, `Host–Outbound` 연결 근거 확인에 필요한 문맥과 한계를 구분했다. `flow_id`가 TCP Flow 단위이며 HTTP 요청과 1:1이 아닐 수 있는 점, 동일 IP·UID·인접 시각만으로 관계를 승인하지 않는 점, `auditd`의 `connect`/`socket` 기록만으로 특정 실행 프로세스의 실제 외부 연결을 입증할 수 없는 점, Docker 컨테이너 내부 실행과 서비스 identity 대응 미검증 상태를 정리했다.
- **로그 추출·보존 및 인수 준비 기준 확정**: 실측 UTC 구간 미전달 상태이므로 실제 Scenario B 로그 추출 산출물은 생성하지 않았고, 비공개 보관 구조(`private-run/raw/`, `normalized/`, `reviewed/`, `labels/`, `reports/`)와 인수 절차를 정리했다. 원본 SHA-256과 정규화 `event_fingerprint()` 구분, RAW `auditd` 유지, 수집 여유 구간과 실제 Run 판정 구간 분리, 민감정보 차단, 미확정 값(`review.json` 승인 플래그, 실제 Run ID/시간/정답) 보류 기준을 반영했다.
- **기존 실험 자료 재사용 범위 검토**: `BASE-001`, `NOISE-001`, 10월 24일 개별 Kali 실험(`kali-validation-2026-10-25`), 11월 19일 단일 Recon-Web 실측, 기존 Scenario B CSV/보고서 및 `auditd-events.log`의 보존·한계·재사용 조건을 정리했다.
- **계약 및 Preflight 테스트 재실행**: 기준 커밋 `75a3382`에서 `validate_contracts.py`와 `test_incident_contract_mapper.py`, `test_raw_log_to_incident.py`, `test_run_preflight.py`를 재실행했다.

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| PR-triggered workflow | 조회한 목록에 정확한 head의 별도 기록 없음 | Not Tested / 확인 불가 |
| EC2/NTP·서비스 및 로그 상태 | Lab 담당자의 11/28 점검 기록 | Passed (보고 범위) |
| Common Event/Incident 계약 및 Preflight | 75a3382, 5개 예제 PASS / 6 + 6 + 43 tests OK | Passed (담당자 기록) |
| 실제 전체 Scenario B 및 독립 Ground Truth | 신규 연속 Run 및 승인된 원본 증거 필요 | Not Tested |

### 검증 결과

- **EC2 로그·데몬·컨테이너 점검 결과**:
  - `auditd`: `active`, `lost 0`, `backlog 0`, `/var/log/audit/audit.log` 최신 갱신 확인, `SYSCALL`/`EXECVE`/`SOCKADDR` RAW 레코드 수집 및 로컬 소켓(`saddr_fam=local`, 예: `/dev/log`, `/var/run/nscd/socket`) 혼재 확인
  - `nginx`: `active`, 현재 `/var/log/nginx/access.log`는 `0`바이트이며 `access.log.1`~`.8.gz` 회전 로그 존재
  - `suricata`: `active`, `/var/log/suricata/eve.json` 최신 갱신(`kernel_drops: 0`) 확인, 최근 200줄 기준 `stats` 199건·`ssh` 1건 확인(`http`/`flow`/`alert`는 실측 트래픽 시 추가 확인 필요)
  - `docker`: `active`, `dvwa-dvwa-1`(`172.18.0.3`, `127.0.0.1:8000->80/tcp`) 및 `dvwa-db-1`(`172.18.0.2`, `3306/tcp`) `running` 확인
- **계약 및 단위 테스트 재실행(`75a3382`)**:
  - `validate_contracts.py`: 5개 예제 및 정적 교차참조 일관성 `PASS` (실측 로그 없는 계약·합성 검증 범위)
  - `test_incident_contract_mapper.py`: 6건 `OK`
  - `test_raw_log_to_incident.py`: 6건 `OK`
  - `test_run_preflight.py`: 43건 `OK`
- **저장소 자료 확인**: `lab/samples/`, `lab/scenarios/`, `docs/evaluation/`, `docs/correlation/` 하위 관련 문서와 시나리오/샘플 파일 존재를 확인했다.

## 5. Deliverables

- [PR #164 변경 파일 및 diff](https://github.com/psalms5110/2026-fall-semester-capstone/pull/164/files) — 실제 변경 범위.
- [Development Log Index](../README.md).

## 6. Issues & Limitations

실측 Run과 실제 로그 교차 대조는 대기 상태이며 이번 문서 정리에서 서버에 접속하지 않았다.

### 한계 및 미확인 사항 (`missing_evidence` / 미검증 경계)

- **연결 근거 미검증**: `Recon–Web`, `Web–Host`, `Host–Outbound`의 실제 로그 기반 연결 가능 여부와 Docker 컨테이너(`172.18.0.3:80`) 내부 실행·서비스 identity 대응은 실측 전까지 미확인 상태다.
- **상관 키 및 로컬 소켓 한계**: Nginx 액세스 로그와 호스트 `auditd` 간 직접 상관 키가 없으며, `network_socket` 규칙에 로컬 소켓(`/dev/log`, `/var/run/nscd/socket` 등)이 포함되므로 시간·IP 근접성만으로 인과관계를 확정하지 않는다.
- **과거 자료 제약**: `NOISE-001`의 날짜별 Run ID 중복, 합성 `auditd-events.log`의 비-RAW 형식, step 단위 과거 레이블과 case 단위 평가 차이, 과거 보고서 수치의 현행 Detection 정확도 전용 금지 기준을 유지한다. 기존 기록 삭제나 정답 레이블 수정은 수행하지 않는다.
- **실측·승인 대기 항목**: 실제 Run ID, UTC 시간 범위, 해시/건수, `review.json` 승인 플래그, 독립 Ground Truth, 신규 연속 Scenario B 실측, Kali와 실제 UTC 정렬, 단계별 로그 교차 대조 및 Phase 12 실측 연동 검증은 팀장 실험 및 UTC 전달 후 진행한다.

## 7. Next Steps & Dependencies

Kali 실험의 Run ID·UTC 범위·단계별 조건을 받고 비공개 인수 및 검토를 진행한다.

### 다음 작업

1. 팀장에게 서버 준비 상태 표와 빈 인수 기록 양식을 공유하고, `docs/progress/` PR을 `main`에 반영.
2. 팀장 측 Kali 실험 및 UTC 시간 구간 전달 시 `private-run/` 비공개 사본 확보 및 로그 추출 진행.
3. 실제 로그 기반 `Web–Host` / `Host–Outbound` / `Docker` 대조, Ground Truth 및 `review.json` 검토, Parser → Detection → Correlation → Incident → Frontend 통합 검증 진행.

## 8. References

- [PR #164 설명 및 검토 이력](https://github.com/psalms5110/2026-fall-semester-capstone/pull/164) · main @ `be53779` (문서 병합)
- [정확한 변경 커밋](https://github.com/psalms5110/2026-fall-semester-capstone/commit/4a5135ac42a0ae78d14efde96ba6e941a66ea1cc)
- [기존 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/blob/f5c1fc982ffc3a1d33ad6767d88c8c0ea577c248/docs/progress/2026-11-27/telemetry-lab-readiness-and-handoff.md)
- [공통 기록 기준](../TEMPLATE.md) · [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

