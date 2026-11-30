# Development Log — 2026-11-25 RAW auditd Parser·Normalizer 및 DET-003 연동

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-25 (KST, 관련 PR 생성일 기준) |
| Work Area | Detection / Correlation · Backend |
| Author / attribution | L_kkkxn 작업 기록 기준, 팀 검토 대기 |
| Status | Draft implementation / synthetic CI passed; main merge pending |
| Related PR | [PR #96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) |

> 2026-11-25 사후 정리. 해당 PR의 작업 내용과 확인한 CI head를 기준으로 기록한다. 이 문서 작성 자체는 신규 실험 또는 테스트 실행이 아니다. 기존 설계 문서와 상세 개발 기록은 원래 브랜치에 보존한다.

## 2. Objective

합성 Common Event를 직접 구성하던 Host 탐지를 실제 Linux Audit RAW 형식의 입력 계약으로 확장한다.

## 3. Work Performed

- 기존 Lab 기록은 auditd 수집을 보고하지만 체크인된 auditd-events.log는 timestamp/syscall/uid/comm/args의 합성 CSV이므로 원본 SYSCALL로 간주하지 않는다.
- x86-64/AArch64 native ABI에서 execve/execveat의 번호를 매핑하고 epoch/serial, success, euid, exe를 추출한다.
- 검토된 source/host 및 선택적 node 일치 검사, 최소 필드 Common Event 변환, source/line ID, 동일 export 내 중복 실행 보류, 원문 인자·오류 원문 제외.
- RAW 형식 합성 Parser→Normalizer→DET-003 및 스키마 테스트 12개를 작성. 기존 ingestion CLI와 DB 저장은 변경하지 않는다.

## 4. Verification & Results

다음은 2026-11-25 재조회한 각 Draft의 정확한 head에 대한 자동 CI 성공 기록이다. 성공은 표시된 Workflow 범위에 한정되며 실측 검증 또는 병합 승인이 아니다.

| PR | Head | CI result |
| --- | --- | --- |
| [PR #96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) | `6a75103` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427943112) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427942813) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45427942524) |

## 5. Deliverables

- [docs/data/auditd-execution-ingestion.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6a751035ba7dbe85177645d66bfe61c79a14f85e/docs/data/auditd-execution-ingestion.md)
- [backend/app/parsers/auditd.py](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6a751035ba7dbe85177645d66bfe61c79a14f85e/backend/app/parsers/auditd.py)
- [detection-correlation/tests/test_auditd_ingestion.py](https://github.com/psalms5110/2026-fall-semester-capstone/blob/6a751035ba7dbe85177645d66bfe61c79a14f85e/detection-correlation/tests/test_auditd_ingestion.py)

## 6. Issues & Limitations

#87 기반 독립 Draft이며 #95와 결합된 RAW→UI 테스트가 아니다. 실제 RAW 파일, EUID/host 및 container 매핑, 멀티레코드·소켓 근거, CLI/DB 통합은 아직 필요하다. 지원 밖 기록은 benign 판정이 아니다.

## 7. Next Steps & Dependencies

실제 RAW 샘플 확보 및 검토 후 통합 브랜치에서 parser coverage와 DET-003을 재검증한다.

[전체 검증 기준선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-25.md) · [릴리스 검토 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
