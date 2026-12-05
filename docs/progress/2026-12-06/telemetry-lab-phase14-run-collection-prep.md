# Telemetry / Lab — Phase 14: Run 수집 및 독립 평가 준비

- **Date**: 2026-12-06
- **Role / Scope**: Telemetry / Lab (`kimmi`) — `private-run/` 인수 절차 및 예측 전 독립 평가/라벨 준비 (Phase 14)
- **Branch**: `work/v07-lab`
- **Gate I2 Status**: `Pending` (실제 Run 실행 보류)

## Summary
- Git 저장소 외부 `C:\project_fall\private-run\` 아래 `raw`, `reviewed`, `labels`, `reports` 폴더를 구성했다.
- `reports\run-intake-template.md`와 `labels\evaluation-criteria-draft.md` 초안을 마련해 Run/capture UTC 경계, 원본 해시·물리 참조, 예측 전 독립 평가/고정 기준을 정리했다.
- `I2` 승인과 `G0~G4` 현장 조건 확인 전까지는 실제 Run을 수행하지 않는다.

## Checklist
- [x] Git 외부 `private-run/` 비공개 폴더 구조 및 인수/평가 기준 초안 생성
- [ ] 실행 전 승인 범위, Run/capture UTC 경계, 중단/복구 조건 확정
- [ ] `G0~G4` 현재 Run 적용 가능 여부 및 제약 검토 (`I2` 승인 전 `Pending` 유지)