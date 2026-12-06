# Development Log — 2026-11-23

## 1. General Information

| Field | Value |
| --- | --- |
| Date | 2026-11-23 (KST) |
| Author | L_kkkxn |
| Work Area | Shared |
| Task | Recon-Web 저장·평가 기반 및 Local 결과·Evidence 보안 통합 |
| Status | Completed |
| Related Issue | N/A |
| Related PR / Commit | [#75](https://github.com/psalms5110/2026-fall-semester-capstone/pull/75) · [#76](https://github.com/psalms5110/2026-fall-semester-capstone/pull/76) · [#77](https://github.com/psalms5110/2026-fall-semester-capstone/pull/77) · [#78](https://github.com/psalms5110/2026-fall-semester-capstone/pull/78) · [#79](https://github.com/psalms5110/2026-fall-semester-capstone/pull/79) · [#80](https://github.com/psalms5110/2026-fall-semester-capstone/pull/80) · [#81](https://github.com/psalms5110/2026-fall-semester-capstone/pull/81) · [#82](https://github.com/psalms5110/2026-fall-semester-capstone/pull/82) |

> 동일 날짜의 관련 작업을 통합한 개발 기록이다. PR별 상세 구현, 실행 명령, 검증 시점 및 정확한 head는 아래 연결된 원본 기록에서 확인할 수 있다. 다른 작성자의 기록은 합치지 않는다.

## 2. Objective

Recon-Web 분석 결과를 저장·평가 계약과 연결하고 Local API 상세 조회 및 Evidence 노출 경계를 검증한다.

## 3. Work Performed

### 3.1. 저장·평가 계약

- Recon-Web 저장 계약 및 평가 기반 구축 (#75, #77, #78; [상세 기록](../../technical/2026-11-23/detection-backend-contract-and-evaluation.md))

### 3.2. Local 결과·Evidence 보안

- Local Incident·Event 상세 및 Evidence 보안 경계 (#76, #79, #80, #81, #82; [상세 기록](../../technical/2026-11-23/local-results-and-evidence-security-integration.md))

### 3.3. 저장 계약과 평가의 연결

Recon–Web 후보의 최소 합성 입력은 Event 5개, Detection 2개, Reason 1개이며 동일 HTTP 요청의 Nginx 관측을 포함할 경우 6/3/2로 확장된다. Backend validator에 canonical Reason의 미영속화 provenance를 그대로 넣지 않고, 저장 가능 필드와 별도 검토 근거를 분리했다. #78은 6/3/2 후보를 일회용 PostgreSQL에 저장한 뒤 FastAPI 상세 및 Timeline을 재조회하고, 아직 저장하지 않은 Attack Path는 404인지 검사했다. #75는 DB 연결 없이 계약만 검증했다.

평가기는 독립 레이블과 예측을 동일한 평가 기회 단위에서 비교한다. Precision = TP / (TP + FP), Recall = TP / (TP + FN), F1 = 2 × Precision × Recall / (Precision + Recall). 분모가 0이면 해당 지표는 미산정이다. 합성 레이블은 실제 탐지 정확도의 근거가 아니다. [저장·평가 설계와 정확한 CI](../../technical/2026-11-23/detection-backend-contract-and-evaluation.md).

## 4. Verification & Results

| Check | Method / Evidence | Result |
| --- | --- | --- |
| Recon-Web 저장·평가 기반 | 관련 Draft 합성 CI 기록 #75/#77/#78 | Passed |
| Local API 상세·Evidence 경계 | 관련 Draft 합성 CI 기록 #76/#79–#82 | Passed |
| 실제 전체 Scenario B 및 독립 Ground Truth | 해당 날짜의 기록 범위 | Not Tested |

개별 검증의 정확한 커밋·CI 링크·실패 및 수정 이력은 3절의 상세 기록에 남아 있다. 이번 통합 기록 작성 과정에서 테스트를 재실행하지 않았다.

## 5. Deliverables

- Recon-Web 저장·평가 계약
- Local Incident/Event 상세 및 Evidence 보안 경계

구현 파일·재현 명령과 정확한 변경 범위는 3절의 상세 기록 및 1절의 PR을 참조한다.

추가 기술 상세: [merge-review-and-demo-checklist.md](../../technical/2026-11-23/merge-review-and-demo-checklist.md) · [recon-web-synthetic-postgres-api-roundtrip.md](../../technical/2026-11-23/recon-web-synthetic-postgres-api-roundtrip.md)

## 6. Issues & Limitations

합성 CI와 개발 후보 검증 범위다. 실제 연속 Scenario B와 운영용 접근 제어는 검증하지 않았다.

## 7. Next Steps & Dependencies

- 후속 개발 및 검증 기록에서 해당 시점의 미완료 조건을 확인한다.
- 실제 원본, 독립 Witness·Ground Truth, 팀 검토와 격리 DB/UI 검증은 별도로 확인한다.

## 8. References

- [Development Log Index](../README.md) · [공통 템플릿](../TEMPLATE.md)
- [정리 전 상세 기록 스냅샷](https://github.com/psalms5110/2026-fall-semester-capstone/tree/32d3da6ab6231203775792da9bc01444164bca0d/docs/progress/2026-11-23)
- [Release Readiness](https://github.com/psalms5110/2026-fall-semester-capstone/blob/20ae3d4f0b5834bc4a53e8ecf932940e026f8b55/docs/release-readiness.md)
