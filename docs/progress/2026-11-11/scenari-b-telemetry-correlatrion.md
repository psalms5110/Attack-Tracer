# Development Log — 2026-11-11

## 1. General Information
- **Date:** 2026-11-11
- **Author:** kimmin
- **Work Area:** Telemetry / Lab / Scenario B
- **Task:** Phase 8 — 호스트 auditd 텔레메트리와 Scenario B 공격 로그 간 교차 검증 완료
- **Status:** Completed
- **Related Issue:** N/A
- **Related PR / Commit:** Lab Scenario B Host-Network Telemetry Correlation

## 2. Objective
앞서 구축한 호스트 `auditd` 텔레메트리 로그와 Scenario B에서 발생시킨 정상/공격 혼합 트래픽(`request-details-attack.csv`, 총 20회 공격 주입) 간의 타임라인 상관관계를 분석하고, 네트워크 레벨의 취약점 공격(SQLi, CmdI)이 호스트 커널 레벨 시스템 콜(`execve`, 파일 접근 등)로 정상 포착되는지 교차 검증한다.

## 3. Work Performed
3.1 공격 혼합 트래픽 및 호스트 로그 타임라인 대조
- `attack_noise_generator.py`를 통해 생성된 SQL Injection(10회) 및 Command Injection(10회) 페이로드 실행 시점과 호스트 시스템의 로그 발생 시점을 매칭하였다.
3.2 호스트-네트워크 교차 검증 스크립트 구현
- `lab/scenarios/scenario-b/host_telemetry_correlator.py`를 작성하여 공격 요청 건수와 호스트 커널 시스템 콜 감지 여부를 자동 검증하였다.
3.3 검증 리포트 생성
- 타임라인 동기화 및 파일 접근 모니터링(`/etc/passwd` 등) 결과가 정상 일치함을 확인하고 `telemetry-correlation-report.txt`를 출력하였다.

## 4. Verification & Results
| Check Item | Method / Evidence | Result |
| :--- | :--- | :--- |
| **Attack Injections Logged** | `request-details-attack.csv` 분석 | Passed — 총 20회 공격 (SQLi 10, CmdI 10) 확인 |
| **Host System Call Correlation** | `syscall=execve` 및 `/etc/passwd` 접근 탐지 | Passed — 커널 레벨 프로세스 실행 및 파일 변경 매칭 완료 |
| **Timeline Synchronization** | 네트워크 요청 시각과 호스트 로그 시각 대조 | Passed — 오차 범위 내 일치 확인 |

## 5. Deliverables
- **스크립트:** `lab/scenarios/scenario-b/host_telemetry_correlator.py`
- **검증 리포트:** `lab/scenarios/scenario-b/telemetry-correlation-report.txt`

## 6. Issues & Limitations
- **Issue / 특이사항:** 특이사항 및 에러 없음.
- **Limitation:** 로컬 실습 환경(AWS EC2 Ubuntu)에서 수집된 샘플 데이터를 기반으로 하였으며, 향후 대규모 분산 환경에서의 로그 수집 최적화는 별도 검토가 필요하다.

## 7. Next Steps & Dependencies
- **다음 작업:** Scenario B 관련 문서 최종 정리 및 팀내 공유.
- **전달 사항:** 네트워크와 호스트 텔레메트리 간의 교차 검증 체계가 마련되었으므로, 관련 리포트를 원격 저장소에 반영한다.

## 8. References
- Linux Audit Framework (`auditd`)
- Scenario B Attack Simulation & Telemetry Specifications