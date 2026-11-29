# Development Log — 2026-11-23 Recon-Web 저장 계약 및 평가 기반 구축

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-23 (KST, 관련 PR 생성일 기준) |
| Work Area | Detection / Correlation · Backend |
| Author / attribution | L_kkkxn 작업 기록 기준, 팀 검토 대기 |
| Status | Draft implementation / synthetic CI passed; main merge pending |
| Related PR | [PR #75](https://github.com/psalms5110/2026-fall-semester-capstone/pull/75), [PR #77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77), [PR #78](https://github.com/psalms5110/2026-fall-semester-capstone/pull/78) |

> 2026-11-25 사후 정리. 해당 PR의 작업 내용과 확인한 CI head를 기준으로 기록한다. 이 문서 작성 자체는 신규 실험 또는 테스트 실행이 아니다. 기존 설계 문서와 상세 개발 기록은 원래 브랜치에 보존한다.

## 2. Objective

실측 원본을 새로 확보하기 전에도 기존 Detection 산출물이 Backend 저장 계약과 맞는지 검증하고 독립 레이블 기반 평가 도구를 준비한다.

## 3. Work Performed

- #75: 합성 Recon-Web의 DET-001/002 및 5 Event/2 Detection/1 Reason, HTTP 복수 관측 포함 6/3/2 후보의 기존 Backend validator 호환성을 검증하는 6개 테스트 추가. 미영속화 provenance를 Incident 필드에 넣는 잘못된 입력과 Reason 변조를 거부한다.
- #77: 평가 단위별 TP/FP/TN/FN, Precision/Recall/F1, FPR/FNR 계산 함수와 합성 반례 테스트 작성. 중복 ID 및 잘못된 자료형을 거부하고 분모 0은 미산정으로 유지한다.
- #78: 실제 Detection/Correlation 함수로 생성한 6 Event/3 Detection/2 Reason 후보를 일회용 PostgreSQL에 저장·재조회하고 FastAPI 상세·Timeline 계약 검증. 미저장 Attack Path는 404인지 확인하고 provenance는 메모리에서 별도 비교한다.

## 4. Verification & Results

다음은 2026-11-25 재조회한 각 Draft의 정확한 head에 대한 자동 CI 성공 기록이다. 성공은 표시된 Workflow 범위에 한정되며 실측 검증 또는 병합 승인이 아니다.

| PR | Head | CI result |
| --- | --- | --- |
| [PR #75](https://github.com/psalms5110/2026-fall-semester-capstone/pull/75) | `ff4b09e` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45135636171) |
| [PR #77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77) | `e42c0d7` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45371890375) |
| [PR #78](https://github.com/psalms5110/2026-fall-semester-capstone/pull/78) | `d2477fe` | [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45146702907) / [Passed](https://github.com/psalms5110/2026-fall-semester-capstone/actions/runs/45146703041) |

## 5. Deliverables

- [detection-correlation/tests/test_recon_web_backend_contract.py](https://github.com/psalms5110/2026-fall-semester-capstone/blob/ff4b09eca89a379e6b64478523d488e8af300242/detection-correlation/tests/test_recon_web_backend_contract.py)
- [docs/evaluation/detection-correlation-evaluation.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/e42c0d753f9afd4341e599b0a93a1626dcb17b22/docs/evaluation/detection-correlation-evaluation.md)
- [docs/technical/2026-11-23/recon-web-synthetic-postgres-api-roundtrip.md](https://github.com/psalms5110/2026-fall-semester-capstone/blob/d2477fef5a0ba649b5221f8916d1f2be59083410/docs/progress/2026-11-23/recon-web-synthetic-postgres-api-roundtrip.md)

## 6. Issues & Limitations

정답은 합성 레이블이며 실측 정확도는 산출하지 않았다. #75는 DB를 사용하지 않고 #78은 CI 전용 DB만 사용했다. 실제 전체 Run, Attack Path 생성, provenance 영속화 및 통합 병합은 별도다.

## 7. Next Steps & Dependencies

실제 Ground Truth 확보 후 평가 실행. #78의 저장 검증을 후속 #86/#94와 비교하여 중복 병합을 피한다.

[전체 검증 기준선](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/project-status-2026-11-25.md) · [릴리스 검토 계획](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)

## 후속 보완 (2026-11-24 작업, 2026-11-25 문서 반영)

#77 최신 head `e42c0d7`에는 검토된 JSON 판정표를 읽는 Offline Evaluation Report CLI가 포함된다. 대상은 DET-001, DET-002, CORR-RECON-WEB이며 평가 제외 사유와 대상별 집계를 분리한다. `dataset_kind=lab_reviewed` 자체는 원본 인증이 아니며 DET-003/004 및 전체 실측 성능 지표는 미완료다. [상세 입력 계약·CLI](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/evaluation/detection-correlation-evaluation.md). 이 실행법은 #77 코드 기준으로 main에는 아직 미병합이다.
