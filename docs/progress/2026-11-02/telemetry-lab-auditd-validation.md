# Phase 7 — auditd Host Telemetry 검증 완료

- **Date**: 2026-11-02
- **Work Area**: Telemetry / Lab
- **Author**: kimmi
- **Status**: Completed

## 1. 수행 내용
- AWS EC2 Ubuntu 실습 서버의 `auditd` 서비스 상태 점검 (`active (running)` 확인).
- 프로세스 실행(`execve`), 주요 시스템 파일 변경(`/etc/passwd`, `/etc/shadow`, `/etc/sudoers`), 네트워크 소켓 생성(`socket`, `connect`)을 추적하는 최소 감사 규칙(`audit.rules`) 설정 및 반영.
- `augenrules --load` 명령어를 통한 커널 규칙 로드 및 `auditctl -l`을 통한 정상 등록 확인.

## 2. 검증 결과
- `sudo tail -f /var/log/audit/audit.log` 및 `grep` 필터링을 통해 호스트 명령어(`whoami` 등) 실행 시 `type=SYSCALL`, `key="process_execution"`, `SYSCALL=execve` 로그가 실시간으로 정상 생성됨을 검증 완료.

## 3. 특이사항 및 다음 작업
- 특이사항 없음. 다음 단계인 Scenario B 단계별 재현 및 연계 검증 준비.