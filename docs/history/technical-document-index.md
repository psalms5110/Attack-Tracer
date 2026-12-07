# Technical Document Index

> Historical record — 작성 당시의 개발 계획·검토·검증 기록이다. 현재 사용 및 검증 기준은 [Documentation](../README.md), [Validation](../validation.md), [Integration Guide](../integration-guide.md)를 참고한다.

> 최종 통합 기준(2026-12-07): main `439b98b`. 현재 구현·검증 범위는 [종합 기술 설계](../scenario-b-technical-design.md), [최종 검증 기록](project-status-2026-12-07.md) 및 [날짜별 기술 기록](../technical/README.md)을 참고한다. 아래 11월 색인은 작성 당시의 원본 PR과 검증 상태를 보존한다.

> 2026-11-28 v0.6: [중간 개발 현황 및 통합 검증 보고서](project-status-2026-11-28.md) · [평가 Case ID 무결성](../technical/2026-11-28/evaluation-case-id-integrity.md). #162 CI 2종/4 jobs 성공; 실측 및 팀 인수 별도.

> 2026-11-28 Phase 07-J: [최종 시연 실행서](../evaluation/scenario-b-demo-runbook.md) 추가. 기존 기술/검증 문서와 연결하여 사용한다.

> 2026-11-28 후속: [설치·실행 재현 가이드](reproduction-guide.md) · [종합 검증 및 인수](../evaluation/scenario-b-consolidated-validation-20261128.md). #159 정확한 head CI 3종 성공; 아래 기존 색인은 당시 기준이다.

이 문서는 이전 개발 PR에만 존재하던 상세 기술 문서와 검증 이력을 main에서 확인하기 위한 색인이다. 원본 문서의 설계, 입력 계약, 제한 사항과 작성 당시의 상태는 보존하고, 상단에 출처와 후속 검증 상태를 추가했다.

**문서 반영 ≠ 기능 코드 병합.** 아래 구현안은 원본 PR 기준이다. main의 실행 가능한 기능 및 최신 검증 상태는 [Project Status](project-status-2026-11-25.md), 각 모듈 README, [Release Readiness](release-readiness.md)를 따른다. 서로 다른 브랜치의 성공한 합성 CI는 통합된 실측 성공을 뜻하지 않는다.

## 1. Detection / Correlation / Evaluation

| 문서 | 원본 | 범위 |
| --- | --- | --- |
| [DET-003 Host Activity](../detection/host-det003.md) | [PR #87](https://github.com/psalms5110/2026-fall-semester-capstone/pull/87) | 검토된 서비스 EUID 및 실행 관측 |
| [DET-004 Outbound Activity](../detection/outbound-det004.md) | [PR #88](https://github.com/psalms5110/2026-fall-semester-capstone/pull/88) | 검토된 센서 구획·endpoint |
| [Web → Host](../correlation/web-host-evidence-gate.md) | [PR #89](https://github.com/psalms5110/2026-fall-semester-capstone/pull/89) | 요청-프로세스 검토와 재실행 검증 |
| [Host → Outbound](../correlation/host-outbound-evidence-gate.md) | [PR #90](https://github.com/psalms5110/2026-fall-semester-capstone/pull/90) | 프로세스-소켓-Flow 연결 검토 |
| [Full Scenario B Incident](../correlation/scenario-b-incident-reconstruction.md) | [PR #91](https://github.com/psalms5110/2026-fall-semester-capstone/pull/91) | 단일 Run·공유 앵커·후보 구성 |
| [Recon-Web Attack Path Builder](../correlation/attack-path-builder.md) | [PR #84](https://github.com/psalms5110/2026-fall-semester-capstone/pull/84) | 관측 관계 및 근거 기반 추론 |
| [Full Scenario B Attack Path](../correlation/scenario-b-attack-path.md) | [PR #92](https://github.com/psalms5110/2026-fall-semester-capstone/pull/92) | Host/Outbound 확장 |
| [Storage Handoff](../correlation/scenario-b-storage-handoff.md) | [PR #93](https://github.com/psalms5110/2026-fall-semester-capstone/pull/93) | Incident-scoped Reason ID와 binding |
| [Detection/Correlation 정량 평가](../evaluation/detection-correlation-evaluation.md) | [PR #77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77) | 독립 레이블·계산 및 Offline Report CLI |

[규칙 카탈로그](../detection/event-catalog.md) 및 [Detection README](../../detection-correlation/README.md)에 변경 내용을 연결한다.

## 2. Backend / Data / Frontend

| 문서 | 원본 | 범위 |
| --- | --- | --- |
| [RAW auditd 입력·정규화](../data/auditd-execution-ingestion.md) | [PR #96](https://github.com/psalms5110/2026-fall-semester-capstone/pull/96) | 독립 합성 RAW → DET-003 |
| [Reason–Event 무결성](../technical/2026-11-24/attack-path-reason-event-integrity.md) | [PR #85](https://github.com/psalms5110/2026-fall-semester-capstone/pull/85) | Backend 저장 참조 검증 |
| [Evidence API 보안 변경안](../specs/api-contract.md) | [PR #82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) | metadata-only, 임시 fail-closed Gate |
| [Local 상세 및 화면 흐름 변경안](../frontend/screen-flow.md) | [PR #76](https://github.com/psalms5110/2026-fall-semester-capstone/pull/76), [PR #79](https://github.com/psalms5110/2026-fall-semester-capstone/pull/79), [PR #80](https://github.com/psalms5110/2026-fall-semester-capstone/pull/80), [PR #82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82), [PR #95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) | 선택적 Local API·관계 목록 |
| [Backend README](../../backend/README.md) / [Frontend README](../../frontend/README.md) | 관련 Draft | 현행 사용법과 추가 구현안 분리 |

## 3. 통합·검증 상세 기록

| 문서 | 원본 |
| --- | --- |
| [Recon-Web 합성 PostgreSQL/API](../technical/2026-11-23/recon-web-synthetic-postgres-api-roundtrip.md) | [PR #78](https://github.com/psalms5110/2026-fall-semester-capstone/pull/78) |
| [11/23 당시 병합·시연 계획](../technical/2026-11-23/merge-review-and-demo-checklist.md) | [PR #80](https://github.com/psalms5110/2026-fall-semester-capstone/pull/80) |
| [Recon-Web Attack Path 저장·브라우저](../technical/2026-11-24/attack-path-postgres-api-roundtrip.md) | [PR #86](https://github.com/psalms5110/2026-fall-semester-capstone/pull/86) |
| [전체 Scenario B PostgreSQL/API 및 UTC 오류 수정](../technical/2026-11-24/scenario-b-postgres-api-roundtrip.md) | [PR #94](https://github.com/psalms5110/2026-fall-semester-capstone/pull/94) |
| [전체 Scenario B Chromium 및 Detection 비교 오류 수정](../technical/2026-11-25/scenario-b-browser-roundtrip.md) | [PR #95](https://github.com/psalms5110/2026-fall-semester-capstone/pull/95) |

요약 개발 일지와 상세 기술 기록은 [Development Progress](../progress/README.md)에서 함께 확인한다. 과거 병합 계획은 당시의 판단이며 최신 통합 순서는 Release Readiness를 우선한다.

## 4. 초기 Lab 및 Backend 역사적 문서

| 문서 | 원본 |
| --- | --- |
| [NOISE 생성기 안내](../../lab/scenarios/noise/README.md) | [PR #13](https://github.com/psalms5110/2026-fall-semester-capstone/pull/13) |
| [초기 Nginx Parser Vertical Slice](nginx-parser-first-vertical-slice.md) | [PR #14](https://github.com/psalms5110/2026-fall-semester-capstone/pull/14) |
| [BASE-001 오프라인 검사기](../../lab/tools/README.md) | [PR #20](https://github.com/psalms5110/2026-fall-semester-capstone/pull/20) |
| [WEB-001/002 정제 후보 Export](../../lab/tools/WEB-EXPORT.md) | [PR #21](https://github.com/psalms5110/2026-fall-semester-capstone/pull/21) |

초기 코드와 실행법을 다시 채택한 것이 아니다. 현재 코드 경로와 승인된 환경을 확인한 뒤 사용한다. 실제 원본, 인증정보 및 민감한 경로·주소는 Git에 공유하지 않는다.

## 5. 문서 유지보수 기준

- 원본 기술 문서와 Development Progress는 삭제하지 않고 검증 범위와 이후 수정 이력을 추가한다.
- 코드의 신규 구현, 합성 CI, 실측, main 병합을 별도로 표기한다.
- 의미 있는 작업 이후 관련 README·설계·Progress의 링크 및 검증 상태를 맞춘다.
- 기능 변경을 포함하지 않는 문서 반영은 별도 커밋으로 진행하고, 팀 검토가 필요한 정책은 제안으로 남긴다.

## 6. 후속 실행 모듈

- [Scenario B Offline Runner](../correlation/scenario-b-offline-runner.md) — [PR #101](https://github.com/psalms5110/2026-fall-semester-capstone/pull/101), #100 이후 JSONL 입력부터 저장 인계까지 오프라인 실행 계약. 실제 DB 자동 저장 및 실측은 별도다.

- [Scenario B Atomic Persistence](../data/scenario-b-atomic-persistence.md) — [PR #102](https://github.com/psalms5110/2026-fall-semester-capstone/pull/102), 새 Run의 9개 테이블 원자적 insert 및 실패 rollback 검증 계획.

- [Scenario B Provenance Persistence](../data/scenario-b-provenance-persistence.md) — [PR #103](https://github.com/psalms5110/2026-fall-semester-capstone/pull/103), Incident-scoped binding 및 10개 테이블 원자적 저장.

- [Scenario B Verified Record Reuse](../data/scenario-b-verified-record-reuse.md) — [PR #104](https://github.com/psalms5110/2026-fall-semester-capstone/pull/104), 기존 Event/Detection 검증 및 신규 후보 원자적 저장.

- [Scenario B Migration Validation](../data/scenario-b-migration-validation.md) — [PR #105](https://github.com/psalms5110/2026-fall-semester-capstone/pull/105), 기존 데이터가 있는 9개 테이블에서 SQL 적용 및 회귀 검사.

- [Scenario B Final Review](scenario-b-final-review.md) — [PR #106](https://github.com/psalms5110/2026-fall-semester-capstone/pull/106), 단일 검토 후보 및 역할별 인수 조건.

- [Scenario B Lab Handoff and Evaluation](../evaluation/scenario-b-lab-handoff.md) — [PR #107](https://github.com/psalms5110/2026-fall-semester-capstone/pull/107), 실측 자료 인수 및 1.1 평가 계약.

- [Lab Dataset Reuse Review](../evaluation/lab-dataset-reuse-review.md) — [PR #108](https://github.com/psalms5110/2026-fall-semester-capstone/pull/108), 기존 자료의 제한 및 검토 CSV 입력.

- [Scenario B Replay Receipt](../evaluation/scenario-b-replay-receipt.md) — [PR #110](https://github.com/psalms5110/2026-fall-semester-capstone/pull/110), offline replay and private input snapshot comparison.

- [Scenario B Prediction Matching](../evaluation/scenario-b-prediction-matching.md) — [PR #111](https://github.com/psalms5110/2026-fall-semester-capstone/pull/111), independent labels and exact replayed prediction matching.

- [Scenario B Multi-Run Evaluation](../evaluation/scenario-b-multi-run-evaluation.md) — [PR #113](https://github.com/psalms5110/2026-fall-semester-capstone/pull/113), separate replay and pooled confusion matrix.
