Development Log — 2026-11-02

1. General Information
- **Date:** 2026-11-02
- **Author:** kimmin
- **Work Area:** Telemetry / Lab
- **Task:** Phase 7 — auditd Host Telemetry 검증 완료
- **Status:** Completed
- **Related Issue:** N/A
- **Related PR / Commit:** Local Lab Host Telemetry Configuration

2. Objective
AWS EC2 Ubuntu 실습 서버 환경에서 호스트 시스템의 커널 및 프로세스 수준 이벤트를 수집하기 위해 `auditd` 서비스를 구성하고, 핵심 보안 이벤트(프로세스 실행, 주요 시스템 파일 변경, 네트워크 소켓 생성)를 추적하는 최소 감사 규칙(`audit.rules`)을 수립 및 검증한다.

3. Work Performed
3.1 auditd 서비스 상태 점검
- AWS EC2 Ubuntu 실습 서버에 접속하여 `auditd` 패키지 설치 여부 및 백그라운드 데몬 구동 상태를 점검하였다.
- 시스템 컨트롤러를 통해 서비스가 정상 작동(`active (running)`) 중임을 확인하였다.
- 사용 명령어:
  ```bash
  sudo systemctl status auditd

  3.2 최소 감사 규칙(Audit Rules) 설정

프로세스 실행(execve), 주요 시스템 파일 변경(/etc/passwd, /etc/shadow, /etc/sudoers), 네트워크 소켓 생성(socket, connect)을 추적하는 최소 감사 규칙을 설정하였다.

설정 파일 경로: /etc/audit/rules.d/audit.rules (필요 시 추적 키 key="process_execution" 등 지정)

3.3 커널 규칙 로드 및 등록 확인

작성된 감사 규칙을 커널에 즉시 반영하기 위해 augenrules 유틸리티를 실행하였다.

현재 커널에 등록된 활성 감사 규칙 목록을 auditctl을 통해 최종 확인하였다.

사용 명령어:

Bash
sudo augenrules --load
sudo auditctl -l
3.4 실시간 로그 발생 및 필터링 검증

실시간 로그 모니터링 환경을 구성하고, 테스트용 호스트 명령어(whoami 등)를 실행하여 시스템 콜을 유도하였다.

grep 필터링 및 tail을 통해 type=SYSCALL, key="process_execution", SYSCALL=execve 로그가 실시간으로 정상 생성되는지 교차 검증하였다.

사용 명령어:

Bash
sudo tail -f /var/log/audit/audit.log
sudo grep -E "process_execution" /var/log/audit/audit.log
Verification & Results
| Check Item | Method / Evidence | Result |
| :--- | :--- | :--- |
| auditd Service Status | sudo systemctl status auditd | Passed — active (running) 확인 |
| Audit Rules Loading | sudo augenrules --load 및 auditctl -l | Passed — 커널 규칙 정상 등록 확인 |
| Process Execution Tracking | whoami 등 명령어 실행 후 로그 감지 | Passed — type=SYSCALL, key="process_execution", SYSCALL=execve 실시간 생성 확인 |

Deliverables

설정 파일: /etc/audit/rules.d/audit.rules

주요 검증 데이터: /var/log/audit/audit.log (호스트 시스템 콜 및 프로세스 실행 실시간 로그)

Issues & Limitations

Issue / 특이사항: 특이사항 및 에러 없음.

Limitation: 호스트 단의 auditd 텔레메트리 수집 기반이 마련되었으나, 향후 상위 시나리오 및 정규화 파이프라인과의 완전한 연동을 위해서는 추가적인 필드 매핑 및 파서 확장이 필요하다.

Next Steps & Dependencies

다음 작업: Scenario B 단계별 재현 및 연계 검증 준비.

전달 사항: 호스트 시스템 텔레메트리 수집 환경이 구축되었으므로 이후 공격 시나리오 재현 시 네트워크 로그와의 타임라인 상관관계 분석에 활용한다.

References

Linux Audit Framework Documentation (auditd, auditctl, augenrules)

AWS EC2 Ubuntu Host Telemetry Guidelines