# Telemetry / Lab — Phase 13: AWS 및 센서 관찰 범위 검증

- **Date**: 2026-12-06
- **Role / Scope**: Telemetry / Lab (`kimmi`) — AWS EC2 `capstone-lab` 서버·로그·센서 및 Outbound 관측 범위 점검 (Phase 13)
- **Branch**: `work/v07-lab` (base `origin/develop/v0.7` `614acd1a5d12e1306235b66a81c5b46ae0a814a1`)

## Summary
- EC2 `capstone-lab`의 `Etc/UTC` 동기화, 서비스 상태(`nginx`, `suricata`, `auditd`, `docker`), 디스크/메모리 여유, 로그 파일 및 `auditd`·Suricata 통계를 점검했다.
- Suricata `af-packet` 감시 인터페이스가 `tailscale0`만 설정되어 있음을 확인했으며, 기본 라우트(`ens5`) 및 Docker `dvwa_dvwa`(`172.18.0.0/16` / `br-2c0ac67aa9ba` / `POSTROUTING` `MASQUERADE`) Outbound 경로는 현재 Suricata 직접 감시 대상에서 제외되어 있음을 정리했다.
- 승인 없이 Suricata 인터페이스 추가나 `auditd` 룰 수정·서비스 재시작은 수행하지 않았으며, 관측되지 않은 행위를 정상(benign)으로 분류하지 않는 원칙을 유지한다.

## Verification & Checks Performed
- `timedatectl`: `Etc/UTC`, `System clock synchronized: yes`, `NTP service: active` 확인.
- `systemctl is-active nginx suricata auditd docker`: 4개 서비스 모두 `active`.
- `sudo docker ps`: `dvwa-dvwa-1` (`127.0.0.1:8000->80/tcp`) 및 `dvwa-db-1` (`3306/tcp`) 실행 중 확인.
- `sudo auditctl -l` 및 `sudo auditctl -s`: `identity_changes`, `privilege_changes`, `process_execution`(`execve`), `network_socket`(`socket,connect`) 규칙 활성, `lost 0` / `backlog 0` 확인; `/var/log/audit/audit.log`(`log_group = adm`) 실시간 기록 확인.
- `df -h / /var/log` 및 `free -h`: `/` 28G 중 20G 여유(31%), 메모리 1.9Gi 중 가용 약 965MiB 확인.
- `ip route`, `docker network inspect`, `iptables -t nat -L POSTROUTING -n -v`, `/etc/suricata/suricata.yaml`, `/etc/nginx/sites-available/dvwa`, `/etc/nginx/conf.d/scenario_b_log.conf`: `default via ... dev ens5`, `172.18.0.0/16` `MASQUERADE`, Suricata `af-packet` `tailscale0` 단독 설정 및 `scenario_b` 로그 포맷 확인; Suricata 최근 `stats`에서 `kernel_drops: 0` 확인.

## Open Items / Next Steps
- Suricata Outbound 경로(`ens5` 등) 감시 추가 필요 여부 및 변경 시 백업·복구·중복 Flow 검토 후 승인 절차 진행(미승인 변경 금지).
- Phase 14(`private-run/` 비공개 인수 공간 및 예측 전 독립 평가/라벨 기준 준비) 및 `I2` 현장 실행 승인 대기.
'@ | Set-Content -Encoding UTF8 docs\progress\2026-12-06\telemetry-lab-phase13-sensor-observability.md"

powershell -Command "@'
# Telemetry / Lab — Phase 14: Run 수집 및 독립 평가 준비

- **Date**: 2026-12-06
- **Role / Scope**: Telemetry / Lab (`kimmi`) — `private-run/` 인수 절차 및 예측 전 독립 평가/라벨 준비 (Phase 14)
- **Branch**: `work/v07-lab`

## Summary
- 실제 Run 수행 전 `private-run/` 비공개 작업 공간, 원본/해시/물리 참조/누락·회전 기록 절차, 예측 전 독립 평가 기준(`labels`) 준비를 진행하는 단계 문서다.
- `I2` 현장 실행 승인 전에는 실제 Run을 실행하지 않으며, 기존 계약/스키마를 임의 변경하지 않는다.

## Checklist
- [ ] 실행 전 승인 범위, Run/capture UTC 경계, 중단/복구 조건 확정
- [ ] Git 외부 `private-run/` 보관 및 원본·물리 참조·해시·누락/회전 기록 절차 준비
- [ ] 정상 Baseline/Noise/양성·음성 기회 및 독립 평가 기준 사전 정의
- [ ] `G0~G4` 현재 Run 적용 가능 여부 및 제약 검토 (`I2` 승인 전 `Pending` 유지)
'@ | Set-Content -Encoding UTF8 docs\progress\2026-12-06\telemetry-lab-phase14-run-collection-prep.md"

powershell -Command "@'
# Telemetry / Lab — Phase 15: 승인된 동일 Run 실행 및 원본 인수

- **Date**: 2026-12-06
- **Role / Scope**: Telemetry / Lab (`kimmi`) — `I2` 승인 후 단일 Run 수행 및 비공개 원본 인수 (Phase 15)
- **Branch**: `work/v07-lab`

## Summary
- `I2` 승인과 `G0~G4` 현장 조건 충족 이후 단일 Run을 수행하고, Nginx/EVE/RAW `auditd` 및 독립 Witness 원본을 비공개로 인수하는 단계 문서다.
- 서로 다른 Run이나 과거 자료를 현재 Run에 합치지 않으며, 관측 근거가 부족한 연결은 `partial`/`inconclusive`로 남긴다.

## Checklist
- [ ] 단일 승인 Run 및 실제 capture UTC 경계 기록
- [ ] 원본 및 해시/물리 참조/회전·누락 여부 확인 및 비공개 `private-run/` 보관
- [ ] 독립 관측과 미확인/제약 항목 분리 및 종료 후 상태·복구 기록
'@ | Set-Content -Encoding UTF8 docs\progress\2026-12-06\telemetry-lab-phase15-run-execution-intake.md"

powershell -Command "@'
# Telemetry / Lab — Phase 16: 독립 Ground Truth 확정 및 최종 검증 지원

- **Date**: 2026-12-06
- **Role / Scope**: Telemetry / Lab (`kimmi`) — 예측 전 독립 `labels` 고정 및 최종 검증·시연 지원 (Phase 16)
- **Branch**: `work/v07-lab`

## Summary
- 탐지/상관 예측 결과 열람 전 독립 평가 기준의 `labels`·고정 시각·해시·근거를 확정하고, Backend/Frontend 연동 및 최종 시연 범위/제약을 명확히 공유하는 단계 문서다.
- 미관측·실패·불일치를 정상(benign)으로 처리하지 않으며, 합성 Local Demo 결과와 실제 Run 실측 결과를 구분한다.

## Checklist
- [ ] 예측 열람 전 독립 `labels` 및 정답 근거 고정
- [ ] 제외·미관측·누락·불충분 연결 명시 및 `labels` 고정 후 변경 이력 분리
- [ ] 승인된 동일 Run 인수/평가 자료 보존 및 시연 범위·제약 공유
'@ | Set-Content -Encoding UTF8 docs\progress\2026-12-06\telemetry-lab-phase16-ground-truth-verification.md"